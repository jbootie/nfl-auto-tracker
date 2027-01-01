// Sends www.footballautotracker.com to the main address. Everything else is a file from public/.
// It runs only for the front page (run_worker_first in wrangler.toml).
export default {
  fetch(request, env) {
    const url = new URL(request.url);
    if (url.hostname === 'www.footballautotracker.com') {
      url.hostname = 'footballautotracker.com';
      return Response.redirect(url.href, 301);
    }
    return env.ASSETS.fetch(request);
  },
};
