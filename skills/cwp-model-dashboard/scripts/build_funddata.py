#!/usr/bin/env python3
"""Validate + merge fund data and embed into the dashboard artifact.

Usage:
  python3 build_funddata.py <new_funds.json> <project_folder> [<artifact.html>] [--force]

<new_funds.json>: {"asof":"YYYY-MM-DD","funds":{"VOO":{"cat":...,"stars":4,"exp":0.03,"r1":..,"r3":..,"r5":..,"sd3":..,"yld":..}, ...}}
(produced by a Haiku subagent from AdvisorAssist queries — see SKILL.md)

Validates ranges, merges into <project_folder>/cwp-funddata.json (nulls don't
overwrite existing values unless --force), and re-embeds const FUNDDATA into
the artifact HTML if a path is given. Exits nonzero on validation failure.
"""
import json, re, sys, os

RANGES = {"exp":(0,2.5), "r1":(-60,80), "r3":(-60,80), "r5":(-60,80), "sd3":(0,40), "yld":(0,12), "stars":(1,5)}

def validate(funds):
    errs = []
    for t, f in funds.items():
        for k,(lo,hi) in RANGES.items():
            v = f.get(k)
            if v is None: continue
            if not (lo <= v <= hi): errs.append(f"{t}.{k}={v} outside [{lo},{hi}]")
    return errs

def main():
    new_path, folder = sys.argv[1], sys.argv[2]
    html_path = next((a for a in sys.argv[3:] if not a.startswith("--")), None)
    force = "--force" in sys.argv
    new = json.load(open(new_path))
    errs = validate(new["funds"])
    if errs and not force:
        print("VALIDATION FAILED (use --force to override):"); [print(" -", e) for e in errs]; sys.exit(1)
    canon_path = os.path.join(folder, "cwp-funddata.json")
    canon = json.load(open(canon_path)) if os.path.exists(canon_path) else {"funds":{}}
    canon["asof"] = new.get("asof", canon.get("asof"))
    canon.setdefault("source","Morningstar (AdvisorAssist MCP)")
    for t, f in new["funds"].items():
        cur = canon["funds"].setdefault(t, {})
        for k, v in f.items():
            if v is not None or force or k not in cur: cur[k] = v
    json.dump(canon, open(canon_path,"w"), indent=1)
    print(f"Merged {len(new['funds'])} funds into {canon_path} (asof {canon['asof']})")
    if html_path:
        html = open(html_path).read()
        js = "const FUNDDATA = " + json.dumps(canon, separators=(",",":")) + ";\n"
        html = re.sub(r"const FUNDDATA = .*?;\n", "", html, count=1)
        assert "/*ANALYTICS_EMBED*/" in html, "No embed marker in artifact"
        html = html.replace("/*ANALYTICS_EMBED*/", js + "/*ANALYTICS_EMBED*/")
        open(html_path,"w").write(html)
        print(f"Embedded FUNDDATA into {html_path}. Next: node --check script block, jsdom smoke test, update_artifact.")

if __name__ == "__main__":
    main()
