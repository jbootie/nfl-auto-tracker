// Browser tests of the built site (public/), served the way Cloudflare serves it.
// Run: npm run build && npm test
import {defineConfig, devices} from '@playwright/test';

const PORT = 8787;

export default defineConfig({
  testDir: 'e2e',
  workers: 2,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? [['list'], ['github']] : 'list',
  use: {
    baseURL: `http://127.0.0.1:${PORT}`,
    trace: 'retain-on-failure',
    // A Chromium that is already installed, if any. Otherwise: npx playwright install chromium
    launchOptions: process.env.PW_CHROMIUM_PATH ? {executablePath: process.env.PW_CHROMIUM_PATH} : {},
  },
  projects: [
    {name: 'phone', use: {...devices['Pixel 7']}},
    {name: 'desktop', use: {...devices['Desktop Chrome'], viewport: {width: 1400, height: 900}}},
  ],
  webServer: {
    command: `npx wrangler dev --env="" --port ${PORT} --ip 127.0.0.1`,
    url: `http://127.0.0.1:${PORT}/version.json`,
    env: {WRANGLER_SEND_METRICS: 'false'},
    timeout: 120_000,
    reuseExistingServer: !process.env.CI,
  },
});
