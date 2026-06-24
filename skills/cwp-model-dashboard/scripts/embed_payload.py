#!/usr/bin/env python3
"""Embed SEED (models) and/or ANALYTICS payloads into the dashboard artifact HTML. Idempotent.

Usage: python3 embed_payload.py <artifact.html> [--models cwp-models.json] [--analytics cwp-analytics.json]
"""
import json, re, sys

def main():
    path = sys.argv[1]
    html = open(path).read()
    if "--models" in sys.argv:
        seed = json.load(open(sys.argv[sys.argv.index("--models")+1]))
        js = "const SEED = " + json.dumps(seed, separators=(",",":")) + ";"
        if re.search(r"const SEED = .*?;\n", html):
            html = re.sub(r"const SEED = .*?;\n", js+"\n", html, count=1)
        elif "/*SEED_PLACEHOLDER*/" in html:
            html = html.replace("/*SEED_PLACEHOLDER*/", js)
        else:
            sys.exit("No SEED marker found")
        print("SEED embedded, version", seed["version"])
    if "--analytics" in sys.argv:
        an = json.load(open(sys.argv[sys.argv.index("--analytics")+1]))
        js = "const ANALYTICS = " + json.dumps(an, separators=(",",":")) + ";\n"
        html = re.sub(r"const ANALYTICS = .*?;\n", "", html, count=1)  # strip old
        assert "/*ANALYTICS_EMBED*/" in html, "No ANALYTICS marker found"
        html = html.replace("/*ANALYTICS_EMBED*/", js + "/*ANALYTICS_EMBED*/")
        print("ANALYTICS embedded, asof", an.get("asof"))
    open(path,"w").write(html)
    print("Wrote", path, len(html), "bytes. Now: node --check the script block, then update_artifact.")

if __name__ == "__main__":
    main()
