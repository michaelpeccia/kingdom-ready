#!/usr/bin/env python3
"""Tell the IndexNow search engines (Bing and others) which pages changed.

Google does not take part; it reads sitemap.xml through Search Console.

    python indexnow.py <site folder> <changed files list> [--all]

The list holds paths inside the site folder, one per line. With --all, or the
first time the key file is published, every page in the sitemap is sent. It waits
for the site to go live first. A failure prints why and never fails the build.
"""
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import quote, urlsplit


def get(url):
    req = urllib.request.Request(url, headers={"Cache-Control": "no-cache", "User-Agent": "kingdom-life-build"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def main():
    root = Path(sys.argv[1])
    changed = [l.strip() for l in Path(sys.argv[2]).read_text().splitlines() if l.strip()]
    sitemap = (root / "sitemap.xml").read_text(encoding="utf-8")
    urls = re.findall(r"<loc>(.*?)</loc>", sitemap)
    host = urlsplit(urls[0]).netloc
    keyfile = next(f for f in root.glob("*.txt") if re.fullmatch(r"[0-9a-f]{32}", f.stem))
    if "--all" not in sys.argv and keyfile.name not in changed:
        want = {f"https://{host}/{quote(re.sub(r'(^|/)index\.html$', r'\1', p))}" for p in changed}
        urls = [u for u in urls if u in want]
    if not urls:
        print("No listed page changed, nothing to send.")
        return
    # Wait until the new version is the one being served.
    for _ in range(40):
        try:
            if (get(f"https://{host}/sitemap.xml").decode() == sitemap
                    and get(f"https://{host}/{keyfile.name}").decode().strip() == keyfile.stem):
                break
        except (OSError, ValueError):
            pass
        time.sleep(15)
    else:
        print("The new version was not live after 10 minutes, so nothing was sent.")
        return
    body = json.dumps({"host": host, "key": keyfile.stem, "urlList": urls}).encode()
    req = urllib.request.Request("https://api.indexnow.org/indexnow", data=body,
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                print(f"Sent {len(urls)} pages for {host}: HTTP {r.status}")
            return
        except urllib.error.HTTPError as e:
            said = e.read()[:300]
            print(f"IndexNow said no: HTTP {e.code} {said!r}")
            # A brand new key takes them a few minutes to check.
            if b"SiteVerificationNotCompleted" not in said:
                return
        except OSError as e:
            print(f"Could not reach IndexNow: {e}")
        if attempt < 4:
            time.sleep(90)


if __name__ == "__main__":
    main()
