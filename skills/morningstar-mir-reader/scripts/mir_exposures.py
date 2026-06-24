#!/usr/bin/env python3
"""Deterministic extraction of portfolio-composition sections from MIR pdftotext files. ZERO model tokens.
Usage: python3 mir_exposures.py <exdir> <project_folder>
Needs <exdir>/tickmap.json {"md5prefix":"TICKER"} and <h>.txt full-text files.
Extracts: asset allocation (Net), market cap, value&growth ratios, world regions, equity sectors,
FI duration/maturity, credit quality. Merges into cwp-mirdata.json + cwp-funddata.json under same keys.
"""
import json, re, sys, os
NUM = r"(-?\d+\.?\d*|—)"
def fv(x): return None if x in ("—",None) else float(x)
def section(txt, header, span=12000):
    i = txt.find(header); return txt[i:i+span] if i>=0 else ""

def extract(txt):
    d = {}
    sa = section(txt,"Asset Allocation",3500)
    alloc = {k2: (lambda m: fv(m.group(1)) if m else None)(re.search(re.escape(l)+r"\s+"+NUM+r"\s+"+NUM+r"\s+"+NUM, sa))
             for l,k2 in [("Fixed Income","fi"),("Preferred","pref"),("Convertible","conv"),("Equity","eq"),("Cash","cash"),("Other","other")]}
    d["alloc"] = alloc if any(v is not None for v in alloc.values()) else None
    sm = section(txt,"Market Capitalization Breakdown",3500)
    mcap = {k.lower(): (lambda m: fv(m.group(1)) if m else None)(re.search(re.escape(k)+r"\s+"+NUM+r"\s+"+NUM+r"\s+"+NUM, sm)) for k in ["Giant","Large","Mid","Small","Micro"]}
    d["mcap"] = mcap if any(v is not None for v in mcap.values()) else None
    svg = section(txt,"Value & Growth Measures",3500)
    vg = {}
    for l,k in [("P/E","pe"),("P/B","pb"),("P/Sales","ps"),("P/Cash Flow","pcf"),("Dividend Yield %","divYld")]:
        m = re.search(r"(?m)^\s*"+re.escape(l)+r"\s+"+NUM, svg); vg[k]=fv(m.group(1)) if m else None
    d["ratios"] = vg if any(v is not None for v in vg.values()) else None
    sr = section(txt,"World Regions %")
    reg = {}
    for l,k in [("North America","northAmerica"),("Latin America","latinAmerica"),("United Kingdom","uk"),("Europe-Developed","europeDev"),
                ("Europe-Emerging","europeEmrg"),("Africa/Middle East","africaME"),("Japan","japan"),("Australasia","australasia"),
                ("Asia-Developed","asiaDev"),("Asia-Emerging","asiaEmrg")]:
        m = re.search(re.escape(l)+r"\s+"+NUM+r"\s+"+NUM+r"\s+"+NUM, sr); reg[k]=fv(m.group(1)) if m else None
    d["regions"] = reg if any(v is not None for v in reg.values()) else None
    ss = section(txt,"Sector Weightings %")
    sec = {}
    for l,k in [("Basic Materials","basicMaterials"),("Consumer Cyclical","consumerCyclical"),("Financial Services","financialServices"),
                ("Real Estate","realEstate"),("Energy","energy"),("Industrials","industrials"),("Technology","technology"),
                ("Consumer Defensive","consumerDefensive"),("Healthcare","healthcare"),("Utilities","utilities")]:
        m = re.search(re.escape(l)+r"\s+"+NUM+r"\s+"+NUM+r"\s+"+NUM, ss); sec[k]=fv(m.group(1)) if m else None
    m = re.search(r"\si\s+"+NUM+r"\s+"+NUM+r"\s+"+NUM, ss)  # "Communication Srvs." label is split; number row starts with glyph i
    sec["communication"]=fv(m.group(1)) if m else None
    d["sectors"] = sec if any(v is not None for v in sec.values()) else None
    fi = {}
    m = re.search(r"Average Effective Maturity\s+"+NUM, txt); fi["maturity"]=fv(m.group(1)) if m else None
    m = re.search(r"Average Effective Duration\s+"+NUM, txt); fi["duration"]=fv(m.group(1)) if m else None
    m0 = re.search(r"(?m)^\s*AAA\s+"+NUM, txt)
    if m0:
        s2 = txt[m0.start():m0.start()+4000]
        cq = {}
        for l,k in [("AAA","aaa"),("AA","aa"),("A","a"),("BBB","bbb"),("Below B","belowB"),("Not Rated","nr")]:
            m = re.search(r"(?m)^\s*"+re.escape(l)+r"\s+"+NUM, s2); cq[k]=fv(m.group(1)) if m else None
        m = re.search(r"(?m)^\s*(?:Below Investment\s+)?BB\s+"+NUM, s2); cq["bb"]=fv(m.group(1)) if m else None
        m = re.search(r"(?m)^\s*Grade\s+B\s+"+NUM, s2); cq["b"]=fv(m.group(1)) if m else None
        if any(v is not None for v in cq.values()): fi["creditQuality"]=cq
    d["fi"] = fi if (fi.get("duration") is not None or fi.get("creditQuality")) else None
    return d

def main():
    exdir, folder = sys.argv[1], sys.argv[2]
    TICK = json.load(open(os.path.join(exdir,"tickmap.json")))
    exp = {}
    for h,t in TICK.items():
        d = extract(open(os.path.join(exdir,f"{h}.txt"), errors="ignore").read())
        exp[t]=d
        # validation
        for fld,target in [("alloc",100),("mcap",100),("sectors",100)]:
            if d.get(fld):
                s = sum(v for v in d[fld].values() if v is not None)
                if abs(s-target)>3: print(f"WARN {t}.{fld} sums to {s:.1f}")
        if d.get("fi") and d["fi"].get("creditQuality"):
            s = sum(v for v in d["fi"]["creditQuality"].values() if v is not None)
            if abs(s-100)>3: print(f"WARN {t}.creditQuality sums to {s:.1f}")
    for fn in ["cwp-mirdata.json","cwp-funddata.json"]:
        p = os.path.join(folder,fn)
        if not os.path.exists(p): continue
        d = json.load(open(p))
        for t,e in exp.items():
            d["funds"].setdefault(t,{}).update({k:v for k,v in e.items()})
        json.dump(d, open(p,"w"), indent=1)
    print(f"OK: exposures for {len(exp)} funds merged.")

if __name__=="__main__": main()
