// Expected counts come from data/, so the weekly data updates do not break these tests.
import {test as base, expect} from '@playwright/test';
import {readFileSync} from 'node:fs';
import worker from '../src/index.js';

const load = name => JSON.parse(readFileSync(new URL(`../public/data/${name}.json`, import.meta.url), 'utf8'));
const sightings = load('sightings'), events = load('events'), camps = load('camps'), tickets = load('tickets');

// Opens the site, and fails the test on any script error or any file of ours that does not load.
const test = base.extend({
  site: async ({page, baseURL}, use) => {
    const problems = [];
    page.on('pageerror', e => problems.push(`script error: ${e.message}`));
    page.on('console', m => m.type() === 'error' && problems.push(`console: ${m.text()}`));
    page.on('response', r => r.status() >= 400 && problems.push(`${r.status()} ${r.url()}`));
    // Fonts and the visitor counter are other sites: answer for them, so the tests need no internet.
    await page.route(u => u.origin !== new URL(baseURL).origin, r =>
      r.fulfill({status: 200, contentType: r.request().resourceType() === 'stylesheet' ? 'text/css' : 'text/javascript', body: ''}));
    // Stand on the first event's day, so that past dates never empty the list.
    if (events.length) await page.clock.setFixedTime(new Date(`${events.map(e => e.date).sort()[0]}T12:00:00`));
    await page.goto('/');
    await expect(page.locator('#count')).toContainText('report');
    await use(page);
    expect(problems).toEqual([]);
  },
});

const tab = (page, id) => page.locator(`#tabs a[href="#${id}"]`).click();

test('every tab opens and fits the screen', async ({site}) => {
  for (const [id, filled] of [['sightings', '#list article'], ['events', events.length ? '#e-list article' : '#e-count'],
    ['camps', '#k-list article'], ['tickets', '#tt tbody tr']]) {
    await tab(site, id);
    await expect(site.locator(`#tabs a[href="#${id}"]`)).toHaveAttribute('aria-current', 'page');
    await expect(site.locator('main:visible')).toHaveCount(1);
    await expect(site.locator(filled).first()).toBeVisible();
    expect(await site.evaluate(() => document.documentElement.scrollWidth - innerWidth), `${id} is wider than the screen`).toBeLessThanOrEqual(0);
  }
});

test('sightings can be filtered and cleared', async ({site}) => {
  const count = site.locator('#count'), shows = n => expect(count).toContainText(new RegExp(`, ${n} reports?$`));
  await shows(sightings.length);

  const {team, player, way} = sightings[0], ofTeam = sightings.filter(s => s.team === team);
  await site.locator('#team').selectOption(team);
  await shows(ofTeam.length);
  await site.locator(`#field button[data-w="${way}"]`).click();
  await shows(ofTeam.filter(s => s.way === way).length);

  await site.locator('#clear').click();
  await shows(sightings.length);
  await site.locator('#player').fill(player);
  await expect(site.locator('#list h3').first()).toContainText(player);

  await site.locator('#player').fill('nobody has this name');
  await expect(site.locator('#none')).toBeVisible();
});

test('upcoming signings can be filtered by state', async ({site}) => {
  test.skip(!events.length, 'no upcoming signings in the data');
  await tab(site, 'events');
  await expect(site.locator('#e-list article')).toHaveCount(events.length);
  const state = events[0].place.split(', ').pop();
  await site.locator('#e-state').selectOption(state);
  await expect(site.locator('#e-list article')).toHaveCount(events.filter(e => e.place.endsWith(`, ${state}`)).length);
});

test('training camps can be filtered by team', async ({site}) => {
  await tab(site, 'camps');
  await expect(site.locator('#k-list article')).toHaveCount(camps.length);
  await site.locator('#k-team').selectOption(camps[0].team);
  await expect(site.locator('#k-list article')).toHaveCount(camps.filter(c => c.team === camps[0].team).length);
});

test('ticket dates can be sorted', async ({site}) => {
  await tab(site, 'tickets');
  const first = site.locator('#tt tbody tr').first();
  await expect(site.locator('#tt tbody tr')).toHaveCount(tickets.length);
  await site.locator('#by-team').click();
  await expect(first).toContainText('Arizona Cardinals');
  await site.locator('#by-team').click();
  await expect(first).toContainText('Washington Commanders');
});

test('calendar links lead to working feeds', async ({site, request, baseURL}) => {
  await tab(site, 'events');
  for (const state of ['all', 'MD']) {
    await site.locator('#cal-state').selectOption(state);
    const feed = `${baseURL}/data/calendars/${state}.ics`;
    await expect(site.locator('#cal-app')).toHaveAttribute('href', feed.replace('http:', 'webcal:'));
    const r = await request.get(feed);
    expect(r.status()).toBe(200);
    expect(r.headers()['content-type']).toContain('text/calendar');
    expect(await r.text()).toMatch(/^BEGIN:VCALENDAR/);
  }
});

test('www goes to the main address', async () => {
  const env = {ASSETS: {fetch: () => new Response('the page')}};
  const www = await worker.fetch(new Request('https://www.footballautotracker.com/?a=b'), env);
  expect(www.status).toBe(301);
  expect(www.headers.get('location')).toBe('https://footballautotracker.com/?a=b');
  const main = await worker.fetch(new Request('https://footballautotracker.com/'), env);
  expect(await main.text()).toBe('the page');
});
