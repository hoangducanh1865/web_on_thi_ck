#!/usr/bin/env python3
"""Open every URL in content/assets.json and report which need a Google login.

With --write, records the result in the "public" field of each entry.
"""

import json
import pathlib
import sys
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
ASSETS = ROOT / "content" / "assets.json"


def is_public(url):
    request = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return "accounts.google.com" not in response.geturl()
    except urllib.error.HTTPError as error:
        if error.code in (401, 403):  # Drive answers a private file this way
            return False
        raise


def main():
    assets = json.loads(ASSETS.read_text(encoding="utf-8"))
    public = 0
    for name, asset in assets.items():
        asset["public"] = is_public(asset["url"])
        public += asset["public"]
        print(("public " if asset["public"] else "LOGIN  ") + name)
    print(f"{public}/{len(assets)} public without login")
    if "--write" in sys.argv:
        ASSETS.write_text(json.dumps(assets, ensure_ascii=False, indent=1) + "\n")
    return 0 if public == len(assets) else 1


if __name__ == "__main__":
    sys.exit(main())
