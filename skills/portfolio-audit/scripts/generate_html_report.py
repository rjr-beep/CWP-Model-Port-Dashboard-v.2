"""
generate_html_report.py — CWP Portfolio Audit HTML Report Generator
Usage: python3 generate_html_report.py <audit_merged.json> <output_dir> <date_str>
  audit_merged.json : path to merged JSON results from audit agents
  output_dir        : bash path to "Daily Audit Reports" folder
  date_str          : YYYY-MM-DD
"""

import json, sys, os

def generate(records, date_str, output_dir):
    def fmtw(v): return f"{float(v):.1f}%" if v is not None and v != 'null' else "—"
    def fmtv(v):
        try: v = float(v)
        except: return "—"
        return f"{v:+.1f}%"
    def warn(v, threshold):
        try: return abs(float(v)) > threshold
        except: return False

    rows = []
    for r in records:
        flags = r.get('flags','') or ''
        rows.append({**r, 'flags': flags,
            'cash_wt': r.get('cash_wt') or 0,
            'fi_wt':   r.get('fi_wt')   or 0, 'fi_var': r.get('fi_var') or 0,
            'eq_wt':   r.get('eq_wt')   or 0, 'eq_var': r.get('eq_var') or 0,
            'unc_wt':  r.get('unc_wt')  or 0,
            'ryan_flag': int(r.get('ryan_flag') or 0),
        })

    total     = len(rows)
    fails     = sum(1 for r in rows if r.get('result') == 'Fail')
    flagged   = [r for r in rows if r['flags'].strip()]
    clean_n   = total - len(flagged)
    ryan_rows = [r for r in rows if r['ryan_flag'] == 1]

    high_cash = [r for r in rows if 'cash' in r['flags'].lower() or 'High cash' in r['flags']]
    eq_drift  = [r for r in rows if 'Equity drift' in r['flags']]
    fi_drift  = [r for r in rows if 'FI drift' in r['flags']]
    unclass   = [r for r in rows if 'Unclassified' in r['flags']]

    def badge(flags):
        b = []
        if 'cash' in flags.lower(): b.append('<span class="b cash">💰 High Cash</span>')
        if 'Equity drift' in flags:  b.append('<span class="b eq">📊 Equity Drift</span>')
        if 'FI drift' in flags:      b.append('<span class="b fi">📉 FI Drift</span>')
        if 'Unclassified' in flags:  b.append('<span class="b unc">⚠️ Unclassified</span>')
        if 'FAIL' in flags:          b.append('<span class="b fail">❌ Fail</span>')
        return ' '.join(b) if b else '<span class="ok">✓</span>'

    def severity(r):
        s = 0
        if r.get('result') == 'Fail': s += 100
        if 'FI drift'     in r['flags']: s += 20
        if 'Equity drift' in r['flags']: s += 20
        if 'Unclassified' in r['flags']: s += 10
        if 'cash' in r['flags'].lower(): s += 1
        return -s

    def trow(r, show_ryan=False):
        rc = 'rf' if r.get('result') == 'Fail' else ('rw' if r['flags'].strip() else '')
        ryan = ' <span class="rt">Ryan</span>' if show_ryan and r['ryan_flag'] else ''
        cw = float(r['cash_wt'] or 0); ev = float(r['eq_var'] or 0); fv = float(r['fi_var'] or 0)
        return (f'<tr class="{rc}"><td><b>{r.get("client","")}</b>{ryan}</td>'
                f'<td>{r.get("account","")}</td>'
                f'<td class="n {"pt" if r.get("result")=="Pass" else "ft"}">{r.get("result","")}</td>'
                f'<td class="n {"w" if cw>2 else ""}">{fmtw(r["cash_wt"])}</td>'
                f'<td class="n">{fmtw(r["eq_wt"])}</td>'
                f'<td class="n {"dw" if abs(ev)>15 else ""}">{fmtv(r["eq_var"])}</td>'
                f'<td class="n">{fmtw(r["fi_wt"])}</td>'
                f'<td class="n {"dw" if abs(fv)>15 else ""}">{fmtv(r["fi_var"])}</td>'
                f'<td>{badge(r["flags"])}</td></tr>')

    drift   = sorted([r for r in flagged if 'Equity drift' in r['flags'] or 'FI drift' in r['flags'] or 'Unclassified' in r['flags']], key=lambda r:(severity(r),r.get('client','')))
    cash_only = sorted([r for r in flagged if r not in drift], key=lambda r:(severity(r),r.get('client','')))
    all_s   = sorted(rows, key=lambda r:(r.get('client',''),r.get('account','')))

    def section(title, count, rows_html, note='', count_cls=''):
        return f"""<section><div class="sh"><h2>{title}</h2><span class="ct {count_cls}">{count}</span></div>
{f'<div class="sn">{note}</div>' if note else ''}
<table><thead><tr><th>Client</th><th>Account</th><th>Status</th>
<th class="n">Cash</th><th class="n">Equity</th><th class="n">EQ Var</th>
<th class="n">Fixed Inc</th><th class="n">FI Var</th><th>Flags</th></tr></thead>
<tbody>{rows_html}</tbody></table></section>"""

    # Format date nicely
    from datetime import datetime
    try: d = datetime.strptime(date_str, '%Y-%m-%d'); pretty = d.strftime('%B %-d, %Y')
    except: pretty = date_str

    html = f"""<!DOCTYPE html><html lang="en"><head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>CWP Portfolio Audit — {pretty}</title>
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Arial,sans-serif;font-size:13px;color:#1a1a2e;background:#f0f2f5;-webkit-print-color-adjust:exact;print-color-adjust:exact}}
.page{{max-width:1200px;margin:0 auto;padding:24px}}
.hdr{{background:#0f2044;color:#fff;border-radius:10px;padding:26px 32px;margin-bottom:20px;display:flex;justify-content:space-between;align-items:center}}
.hdr .firm{{font-size:21px;font-weight:700;letter-spacing:.4px}}
.hdr .sub{{font-size:12px;color:#b0c0d8;margin-top:4px}}
.hdr .dt{{font-size:19px;font-weight:700;color:#c9a84c;text-align:right}}
.hdr .bat{{font-size:11px;color:#7a90ac;margin-top:4px;text-align:right}}
.stats{{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-bottom:18px}}
.sc{{background:#fff;border-radius:8px;padding:16px 18px;border-top:3px solid #ddd;box-shadow:0 1px 3px rgba(0,0,0,.07)}}
.sc.t{{border-top-color:#0f2044}}.sc.p{{border-top-color:#2e7d32}}.sc.f{{border-top-color:#e65100}}.sc.c{{border-top-color:#1565c0}}
.sc .v{{font-size:30px;font-weight:700;line-height:1}}.sc.t .v{{color:#0f2044}}.sc.p .v{{color:#2e7d32}}.sc.f .v{{color:#e65100}}.sc.c .v{{color:#1565c0}}
.sc .l{{font-size:11px;color:#777;margin-top:5px;text-transform:uppercase;letter-spacing:.5px}}
.fb{{background:#fff;border-radius:8px;padding:13px 18px;margin-bottom:18px;box-shadow:0 1px 3px rgba(0,0,0,.07);display:flex;gap:24px;align-items:center;flex-wrap:wrap}}
.fb .lbl{{font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.5px;color:#999}}
.fi{{display:flex;align-items:center;gap:6px;font-size:13px}}
.fd{{width:9px;height:9px;border-radius:50%}}
.fd.cash{{background:#e65100}}.fd.eq{{background:#6a1b9a}}.fd.fi{{background:#0277bd}}.fd.unc{{background:#795548}}
section{{background:#fff;border-radius:8px;margin-bottom:18px;box-shadow:0 1px 3px rgba(0,0,0,.07);overflow:hidden}}
.sh{{padding:13px 18px;border-bottom:1px solid #eee;display:flex;align-items:center;gap:10px}}
.sh h2{{font-size:13px;font-weight:700;text-transform:uppercase;letter-spacing:.4px;color:#0f2044}}
.ct{{background:#0f2044;color:#fff;border-radius:20px;padding:2px 10px;font-size:11px;font-weight:600}}
.ct.or{{background:#e65100}}.ct.gr{{background:#2e7d32}}.ct.pu{{background:#6a1b9a}}
.sn{{padding:7px 18px;background:#fff8e1;font-size:11px;color:#5d4037;border-bottom:1px solid #ffe082}}
table{{width:100%;border-collapse:collapse}}
th{{background:#f7f8fa;font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.4px;color:#555;padding:9px 11px;text-align:left;border-bottom:2px solid #e5e7ea}}
th.n,td.n{{text-align:right}}
td{{padding:8px 11px;border-bottom:1px solid #f0f0f0;vertical-align:middle}}
tr:last-child td{{border-bottom:none}}
tr.rf{{background:#fff5f5}}tr.rw:hover,tr:hover{{background:#fafbfc}}
.b{{display:inline-block;font-size:11px;font-weight:600;padding:2px 7px;border-radius:3px;margin:1px;white-space:nowrap}}
.b.cash{{background:#fff3e0;color:#e65100}}.b.eq{{background:#f3e5f5;color:#6a1b9a}}
.b.fi{{background:#e3f2fd;color:#0277bd}}.b.unc{{background:#efebe9;color:#4e342e}}
.b.fail{{background:#ffebee;color:#c62828}}.ok{{color:#2e7d32;font-size:12px}}
.w{{color:#e65100;font-weight:600}}.dw{{color:#6a1b9a;font-weight:600}}
.pt{{color:#2e7d32;font-weight:600}}.ft{{color:#c62828;font-weight:700}}
.rt{{background:#0f2044;color:#c9a84c;font-size:10px;font-weight:700;padding:1px 5px;border-radius:3px;margin-left:4px}}
.foot{{text-align:center;color:#bbb;font-size:11px;margin-top:20px;padding-bottom:8px}}
@media(max-width:700px){{.stats{{grid-template-columns:repeat(2,1fr)}}.hdr{{flex-direction:column;gap:10px}}.hdr .dt{{text-align:left}}}}
@media print{{body{{background:#fff}}.page{{padding:12px}}section{{box-shadow:none;border:1px solid #ddd}}}}
</style></head><body><div class="page">
<div class="hdr">
  <div><div class="firm">Curated Wealth Partners</div><div class="sub">Daily Portfolio Audit — Internal Use Only</div></div>
  <div><div class="dt">{pretty}</div><div class="bat">Batch: {date_str} &nbsp;·&nbsp; Generated by Claude</div></div>
</div>
<div class="stats">
  <div class="sc t"><div class="v">{total}</div><div class="l">Total Accounts</div></div>
  <div class="sc p"><div class="v">{"All Pass" if fails==0 else str(fails)+" Fail"}</div><div class="l">Audit Status</div></div>
  <div class="sc f"><div class="v">{len(flagged)}</div><div class="l">Flagged Accounts</div></div>
  <div class="sc c"><div class="v">{clean_n}</div><div class="l">Clean Accounts</div></div>
</div>
<div class="fb">
  <span class="lbl">Flags</span>
  <div class="fi"><div class="fd cash"></div><span><b>{len(high_cash)}</b> High Cash/MMF</span></div>
  <div class="fi"><div class="fd eq"></div><span><b>{len(eq_drift)}</b> Equity Drift</span></div>
  <div class="fi"><div class="fd fi"></div><span><b>{len(fi_drift)}</b> FI Drift</span></div>
  <div class="fi"><div class="fd unc"></div><span><b>{len(unclass)}</b> Unclassified</span></div>
</div>
{section("⚠ Drift &amp; Structural Flags", len(drift), ''.join(trow(r,True) for r in drift),
  "Equity drift, FI drift, or unclassified positions exceeding thresholds — review for rebalancing.", "or")}
{section("💰 High Cash / MMF", len(cash_only), ''.join(trow(r,True) for r in cash_only),
  "Cash &amp; equivalents above 2% threshold, no drift flags.", "or")}
{section("👤 Ryan Clients", len(ryan_rows), ''.join(trow(r) for r in sorted(ryan_rows,key=lambda r:(severity(r),r.get('client','')))) or '<tr><td colspan="9" style="text-align:center;color:#999;padding:16px">No Ryan clients in this batch</td></tr>')}
{section("All Portfolios", total, ''.join(trow(r,True) for r in all_s), count_cls="gr")}
<div class="foot">Curated Wealth Partners &nbsp;·&nbsp; Confidential — Internal Use Only &nbsp;·&nbsp; {pretty}</div>
</div></body></html>"""

    os.makedirs(output_dir, exist_ok=True)
    out = os.path.join(output_dir, f"audit_{date_str}.html")
    with open(out, 'w') as f:
        f.write(html)
    print(f"HTML: {out}")
    return out

if __name__ == '__main__':
    merged_path, output_dir, date_str = sys.argv[1], sys.argv[2], sys.argv[3]
    records = json.load(open(merged_path))
    generate(records, date_str, output_dir)
