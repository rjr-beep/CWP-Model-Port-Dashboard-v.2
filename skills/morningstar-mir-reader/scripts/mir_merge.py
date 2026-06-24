#!/usr/bin/env python3
"""Deterministic numeric parse + merge for Morningstar MIR extraction.
Usage: python3 mir_merge.py <exdir_with_fulltext_and_outjson> <project_folder>
Expects: <h>.txt full pdftotext files, TICK map below edited, out_*.json from agents.
Writes: cwp-mirdata.json; merges key fields into cwp-funddata.json (incl. corr pairs).
"""
import json, re, sys, math, glob, os

NUM = r"(-?\d+\.?\d*|—)"
def fv(x): return None if x=="—" else float(x)

def parse_det(txt):
    out = {"risk":{}, "vol3":{}, "trailing":{}}
    sec = txt.split("Risk & Return Measures")[1][:2500] if "Risk & Return Measures" in txt else ""
    for row,keys in [("Alpha",("a3","a5","a10")),("Beta",("b3","b5","b10")),("R-Squared",("r2_3","r2_5","r2_10")),
                     ("Sharpe Ratio",("sh3","sh5","sh10")),("Standard Deviation %",("sd3","sd5","sd10"))]:
        m = re.search(re.escape(row)+r"\s+"+r"\s+".join([NUM]*9), sec)
        if m:
            v=[fv(m.group(i)) for i in range(1,10)]
            out["risk"][keys[0]],out["risk"][keys[1]],out["risk"][keys[2]]=v[0],v[3],v[6]
    for row,key in [("Upside Capture Ratio %","upCap"),("Downside Capture Ratio %","downCap"),("Maximum Drawdown %","maxDD")]:
        m = re.search(re.escape(row)+r"\s+"+NUM, txt)
        if m: out["vol3"][key]=fv(m.group(1))
    sec2 = txt.split("Trailing Returns (Annualized)")[1][:1500] if "Trailing Returns (Annualized)" in txt else ""
    sec2 = re.sub(r"Risk & Return Measures.{0,30}", "", sec2)
    for row,suf in [("1 Year","1"),("3 Years","3"),("5 Years","5"),("10 Years","10")]:
        m = re.search(re.escape(row)+r"\s+"+r"\s+".join([NUM]*5), sec2)
        if m:
            v=[fv(m.group(i)) for i in range(1,6)]
            out["trailing"]["r"+suf],out["trailing"]["rank"+suf],out["trailing"]["cat"+suf],out["trailing"]["idx"+suf]=v[0],v[2],v[3],v[4]
    return out

RISK_RANGES = {"a":(-30,30),"b":(-1,3),"r":(0,100),"s":(-2,45)}
CAL_RANGE = (-60,100)

def main():
    exdir, folder = sys.argv[1], sys.argv[2]
    TICK = json.load(open(os.path.join(exdir,"tickmap.json")))  # {"md5prefix":"TICKER"}
    agent = {}
    for p in sorted(glob.glob(os.path.join(exdir,"out_*.json"))):
        for t,v in json.load(open(p)).items():
            agent.setdefault(t,{}).update({k:x for k,x in v.items() if x is not None})
    mir = {}
    for h,t in TICK.items():
        txt = open(os.path.join(exdir,f"{h}.txt"), errors="ignore").read()
        det = parse_det(txt)
        a = agent.get(t,{})
        rec = {"name":a.get("name"),"medalist":a.get("medalist"),"stars":a.get("stars"),"cat":a.get("cat"),
               "expRatio":a.get("expRatio"),"yld12":a.get("yld12"),"inception":a.get("inception"),
               "trailing":det["trailing"],"risk":det["risk"],"vol3":det["vol3"],
               "calRet":a.get("calRet") or {},"calRetCat":a.get("calRetCat") or {},"calRetIdx":a.get("calRetIdx") or {}}
        for k,v in list(rec["risk"].items()):
            lo,hi = RISK_RANGES.get(k[0],(-1e9,1e9))
            if v is not None and not (lo<=v<=hi): rec["risk"][k]=None
        for tbl in ("calRet","calRetCat","calRetIdx"):
            for y,v in list(rec[tbl].items()):
                if v is not None and not (CAL_RANGE[0]<=v<=CAL_RANGE[1]):
                    print(f"WARN {t} {tbl} {y}={v} out of range -> kept null; verify manually"); rec[tbl][y]=None
        mir[t]=rec
    ts = sorted(mir)
    def series(t): return {y:v for y,v in mir[t]["calRet"].items() if y!="ytd" and v is not None}
    corr={}
    for i,t1 in enumerate(ts):
        for t2 in ts[i+1:]:
            s1,s2=series(t1),series(t2); ys=sorted(set(s1)&set(s2))
            if len(ys)<4: continue
            a1=[s1[y] for y in ys]; b1=[s2[y] for y in ys]
            ma=sum(a1)/len(a1); mb=sum(b1)/len(b1)
            cov=sum((x-ma)*(y-mb) for x,y in zip(a1,b1))
            va=sum((x-ma)**2 for x in a1); vb=sum((y-mb)**2 for y in b1)
            if va>0 and vb>0: corr[t1+"|"+t2]=round(cov/math.sqrt(va*vb),3)
    json.dump({"asof":None,"source":"Morningstar MIR PDFs","funds":mir,"corr":corr},
              open(os.path.join(folder,"cwp-mirdata.json"),"w"), indent=1)
    fdp = os.path.join(folder,"cwp-funddata.json")
    fd = json.load(open(fdp)) if os.path.exists(fdp) else {"funds":{}}
    div = []
    for t,r in mir.items():
        f = fd["funds"].setdefault(t,{})
        for src,dst in [("r1","r1"),("r3","r3"),("r5","r5")]:
            old, new = f.get(dst), r["trailing"].get(src)
            if old is not None and new is not None and abs(old-new)>0.5: div.append(f"{t}.{dst}: {old} vs {new}")
        f.update({"medalist":r.get("medalist"),"a3":r["risk"].get("a3"),"b3":r["risk"].get("b3"),
                  "sh3m":r["risk"].get("sh3"),"sd5":r["risk"].get("sd5"),"r10":r["trailing"].get("r10"),
                  "maxDD":r["vol3"].get("maxDD"),"upCap":r["vol3"].get("upCap"),"downCap":r["vol3"].get("downCap"),
                  "rank3":r["trailing"].get("rank3"),
                  "calRet":{y:v for y,v in r["calRet"].items() if v is not None}})
        if f.get("stars") is None: f["stars"]=r.get("stars")
        if f.get("yld") is None: f["yld"]=r.get("yld12")
    fd["corr"]=corr
    json.dump(fd, open(fdp,"w"), indent=1)
    print(f"OK: {len(mir)} funds, {len(corr)} corr pairs. Divergences vs existing: {div or 'none'}")

if __name__=="__main__": main()
