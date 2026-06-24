#!/usr/bin/env python3
"""Parse a CWP Model Revision workbook into cwp-models.json (public positions only).

Usage: python3 parse_models.py <workbook.xlsx> <out.json> [--version YYYY-MM-DD-N]
Sheet layout: header row with 'Symbol'; col D asset/sub-asset labels, E symbol,
F description, G target weight, H low bound, I high bound. ARES/BAIN rows excluded.
"""
import openpyxl, json, re, sys

TOP = {"cash + cash equivalents":("Cash","US"), "fixed income":("Fixed Income","US"),
       "alternative credit":("Alternatives","US"), "equity":("Equity",None), "real assets":("Real Assets","US")}
SUB_GEO = {"international developed":"Intl Developed","emerging markets":"Emerging"}

def fixname(n):
    n = n.title()
    for a,b in [("Etf","ETF"),(" Us "," US "),("Jpmorgan","JPMorgan"),("Pimco","PIMCO"),("Kar ","KAR "),
                ("Activebeta","ActiveBeta"),("Blackrock","BlackRock"),("Doubleline","DoubleLine"),
                ("Ca Municipal","CA Municipal"),("Intern ","Intl "),("Eqt Mkt","Equity Mkt")]:
        n = n.replace(a,b)
    return n

def bench(sheet):
    m = re.match(r"(\d+)EQ\s*(\d+)?FI?", sheet)
    if m and m.group(2): return f"{m.group(1)}% Equity / {m.group(2)}% Fixed Income"
    if sheet.startswith("100EQ"): return "100% Equity"
    return ""

def parse(path):
    wb = openpyxl.load_workbook(path, data_only=True)
    models = []
    for sn in wb.sheetnames:
        if sn.strip().lower() == "info": continue
        ws = wb[sn]
        hdr = None
        for row in ws.iter_rows():
            for c in row:
                if isinstance(c.value,str) and "Symbol" in c.value: hdr = c.row
        if not hdr: continue
        holdings, cur_top, cur_sub, cur_geo = [], None, None, None
        for r in ws.iter_rows(min_row=hdr+1):
            d = {c.column_letter: c.value for c in r}
            label, sym, desc = d.get("D"), d.get("E"), d.get("F")
            g,h,i = d.get("G"), d.get("H"), d.get("I")
            if isinstance(label,str) and label.strip():
                ls = label.strip().lower()
                if ls in TOP:
                    cur_top, cur_geo = TOP[ls]
                    cur_sub = "Alternative Credit" if ls=="alternative credit" else None
                elif label.startswith(" ") or ls in ("cash","money market","tax exempt","taxable") or ls in SUB_GEO or "cap" in ls:
                    cur_sub = label.strip()
            sym_s = str(sym).strip() if sym else ""
            desc_s = str(desc).strip() if desc else ""
            if desc_s and ("ARES" in desc_s.upper() or "BAIN" in desc_s.upper()): continue
            is_cash = sym_s=="-" or (isinstance(label,str) and label.strip().lower()=="cash" and g is not None)
            if (sym_s and sym_s!="-") or is_cash:
                if g is None: continue
                band = round((float(i)-float(h))/2*100,4) if (h is not None and i is not None) else 0.0
                geo = SUB_GEO.get((cur_sub or "").strip().lower(), cur_geo or "US")
                ticker = sym_s.upper() if sym_s and sym_s!="-" else "CASH"
                holdings.append({"ticker":ticker, "name":fixname(desc_s.title()) if desc_s and desc_s!="-" else ("Cash" if ticker=="CASH" else ""),
                    "assetClass":cur_top, "subClass":cur_sub or "", "geography":geo,
                    "targetPct":round(float(g)*100,2), "bandPct":round(band,2)})
        total = round(sum(x["targetPct"] for x in holdings),2)
        assert abs(total-100) < 0.51, f"{sn}: targets total {total}%, expected 100%"
        models.append({"name":re.sub(r"\s+"," ",sn).strip(), "benchmark":bench(sn.strip()), "holdings":holdings})
    return models

if __name__ == "__main__":
    src, out = sys.argv[1], sys.argv[2]
    ver = sys.argv[sys.argv.index("--version")+1] if "--version" in sys.argv else None
    import datetime
    seed = {"version": ver or datetime.date.today().isoformat()+"-1", "models": parse(src)}
    json.dump(seed, open(out,"w"), indent=1)
    print(f"Wrote {out}: {len(seed['models'])} models, version {seed['version']}")
