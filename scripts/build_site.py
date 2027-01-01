"""Builds public/, the folder that Cloudflare serves: index.html, data/ and a version stamp.

python3 scripts/build_site.py                        a build to try on your computer
python3 scripts/build_site.py --staging --version X  what GitHub Actions runs for staging

Only index.html and data/ are copied, so nothing else in the repository is published.
"""
import argparse, json, pathlib, re, shutil

root = pathlib.Path(__file__).resolve().parent.parent
out = root / "public"
ANALYTICS = re.compile(r"<!-- Cloudflare Web Analytics -->.*?<!-- End Cloudflare Web Analytics -->\n?", re.S)
# Keep the workers.dev copies out of search engines, so that they do not compete with the real address.
HEADERS = """/*
  X-Content-Type-Options: nosniff
https://:name.:account.workers.dev/*
  X-Robots-Tag: noindex
"""
STAGING_HEADERS = """/*
  X-Content-Type-Options: nosniff
  X-Robots-Tag: noindex
"""


def build(staging, version):
    page = (root / "index.html").read_text(encoding="utf-8")
    if staging:
        page, found = ANALYTICS.subn("", page)
        if found != 1:
            raise SystemExit(f"Expected one visitor counter in index.html, found {found}.")
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir()
    (out / "index.html").write_text(page, encoding="utf-8")
    shutil.copytree(root / "data", out / "data")
    (out / "version.json").write_text(json.dumps({"version": version}) + "\n", encoding="utf-8")
    (out / "_headers").write_text(STAGING_HEADERS if staging else HEADERS, encoding="utf-8")
    print(f"Built public/ for {'staging' if staging else 'the live site'}, version {version}.")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--staging", action="store_true")
    p.add_argument("--version", default="local")
    a = p.parse_args()
    build(a.staging, a.version)
