import re, sys, os
TICK = {"03203c8a":"DFEM","054b6342":"PIMIX","0c3d21ba":"GCAL","33e2624f":"SAMHX","35d56998":"WIGRX",
"3fa00ae8":"MACMX","7636fd33":"SAMBX","7dee1bf0":"BINSX","823ba497":"VKSIX","852b71bf":"TLG",
"8cdfa947":"APHYX","8ce37d17":"GSSC","919a7087":"VOO","9b0a53d7":"DHLX","be94de03":"JSOSX",
"e4057220":"DSCO","f481959e":"DFAI"}
def grab(lines, anchor, before, after):
    out = []
    for i,l in enumerate(lines):
        if anchor in l:
            out += lines[max(0,i-before):i+after]
            break
    return out
for h,t in TICK.items():
    lines = open(f"{h}.txt", errors="ignore").read().split("\n")
    ex = ["=== HEADER ==="] + lines[:14]
    # expense/yield header block
    ex += grab(lines, "Expense Ratio", 1, 4)
    ex += ["=== CALENDAR YEAR RETURNS (rows: Inv (NAV)/Category/Index; header row has years) ==="]
    ex += grab(lines, "Inv (NAV)", 9, 10)
    ex += ["=== 3Y MARKET VOLATILITY ==="] + grab(lines, "Upside Capture", 2, 8)
    ex += ["=== TRAILING RETURNS ==="] + grab(lines, "Trailing Returns (Annualized)", 0, 12)
    ex += ["=== RISK & RETURN MEASURES (cols per period: Investment, Cat Avg, Cat Index for 3Y then 5Y then 10Y) ==="]
    ex += grab(lines, "Risk & Return Measures", 0, 20)
    txt = "\n".join(x.rstrip() for x in ex if x.strip())
    open(f"ex_{t}.txt","w").write(txt)
    print(t, len(txt))
