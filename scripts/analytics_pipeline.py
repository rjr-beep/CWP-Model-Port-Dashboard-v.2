#!/usr/bin/env python3
"""CWP model analytics pipeline.

Reads cwp-models.json plus fund return history and produces cwp-analytics.json,
which gets embedded into the dashboard artifact (const ANALYTICS = ...).

Accepted data inputs (first found wins), in the same folder:
  returns.csv  - wide monthly returns: Date,TICKER1,TICKER2,...  (percent or decimal, autodetected)
  prices.csv   - wide month-end prices/NAVs (dividends-adjusted): Date,TICKER1,...

Usage: python3 analytics_pipeline.py [folder] [--rf 3.0]
Output schema (cwp-analytics.json):
{
  "asof": "...", "rf": 0.03,
  "tickers": { "VOO": {"n":120,"start":"2016-06","end":"2026-05","annRet":..,"annVol":..,"sharpe":..,"maxDD":..}, ... },
  "models":  { "<model name>": {"start":..,"end":..,"coverage":..,"annVol":..,"sharpe":..,"maxDD":..,
               "trailing":{"1Y":..,"3Y":..,"5Y":..,"Incept":..},
               "dates":[...], "growth10k":[...]}, ... }
}
Model series = target-weighted monthly returns; weights renormalized each month
over tickers with data (coverage = avg share of target weight covered).
"""
import json, sys, math, os
import pandas as pd
import numpy as np

def load_returns(folder):
    rp, pp = os.path.join(folder,"returns.csv"), os.path.join(folder,"prices.csv")
    if os.path.exists(rp):
        df = pd.read_csv(rp, parse_dates=[0], index_col=0)
        if df.abs().median().median() > 1: df = df/100.0
    elif os.path.exists(pp):
        px = pd.read_csv(pp, parse_dates=[0], index_col=0).sort_index()
        df = px.pct_change().iloc[1:]
    else:
        return None
    df.index = df.index.to_period("M")
    df = df.groupby(df.index).last().sort_index()
    df.columns = [c.strip().upper() for c in df.columns]
    return df

def stats(series, rf):
    r = series.dropna()
    if len(r) < 6: return None
    ann = (1+r).prod()**(12/len(r)) - 1
    vol = r.std(ddof=1)*math.sqrt(12)
    wealth = (1+r).cumprod()
    dd = (wealth/wealth.cummax() - 1).min()
    return {"n":int(len(r)), "start":str(r.index[0]), "end":str(r.index[-1]),
            "annRet":round(float(ann),6), "annVol":round(float(vol),6),
            "sharpe":round(float((ann-rf)/vol),4) if vol>0 else None,
            "maxDD":round(float(dd),6)}

def trailing(r, months, geom=True):
    if len(r) < months: return None
    x = r.iloc[-months:]
    return round(float((1+x).prod()**(12/months) - 1), 6)

def main():
    folder = sys.argv[1] if len(sys.argv)>1 and not sys.argv[1].startswith("--") else "."
    rf = 0.03
    if "--rf" in sys.argv: rf = float(sys.argv[sys.argv.index("--rf")+1])/100
    models = json.load(open(os.path.join(folder,"cwp-models.json")))["models"]
    R = load_returns(folder)
    if R is None:
        print("No returns.csv or prices.csv found - nothing to compute."); sys.exit(1)

    out = {"asof": pd.Timestamp.now().strftime("%Y-%m-%d"), "rf": rf, "tickers": {}, "models": {}}
    for t in R.columns:
        s = stats(R[t], rf)
        if s: out["tickers"][t] = s

    for m in models:
        hs = [(h["ticker"].upper(), h["targetPct"]) for h in m["holdings"] if h["targetPct"]>0]
        cash_w = sum(w for t,w in hs if t in ("CASH",)) # cash earns rf/12 if no series
        avail = [(t,w) for t,w in hs if t in R.columns]
        if not avail: continue
        W = pd.DataFrame({t: R[t] for t,_ in avail})
        wvec = pd.Series({t: w for t,w in avail})
        mask = W.notna()
        covered = mask.mul(wvec, axis=1).sum(axis=1)
        tot_w = sum(w for _,w in hs)
        port = (W.fillna(0).mul(wvec, axis=1).sum(axis=1) / covered.replace(0,np.nan))
        # blend cash at rf if CASH has no series
        if cash_w and "CASH" not in R.columns:
            port = port*(1-cash_w/tot_w) + (rf/12)*(cash_w/tot_w)
        port = port.dropna()
        keep = covered[port.index]/tot_w
        port = port[keep > 0.6]  # require 60% of target weight covered
        if len(port) < 12: continue
        s = stats(port, rf)
        wealth = (1+port).cumprod()*10000
        out["models"][m["name"]] = { **{k:s[k] for k in ("start","end","annVol","sharpe","maxDD")},
            "coverage": round(float(keep[port.index].mean()),4),
            "trailing": {"1Y":trailing(port,12), "3Y":trailing(port,36), "5Y":trailing(port,60), "Incept":s["annRet"]},
            "dates": [str(d) for d in port.index], "growth10k": [round(float(x),2) for x in wealth] }

    json.dump(out, open(os.path.join(folder,"cwp-analytics.json"),"w"), indent=1)
    print(f"Wrote cwp-analytics.json: {len(out['tickers'])} tickers, {len(out['models'])} models")

if __name__ == "__main__":
    main()
