# Report Format — Portfolio Audit

## Full template

```
================================================================
  CURATED WEALTH PARTNERS — DAILY PORTFOLIO AUDIT
  Batch:      2026.06.11 08.07
  Date:       Thursday, June 11, 2026
  Portfolios: 155 total (12 Ryan Clients)  |  7 flagged
================================================================

🚨  ACTION REQUIRED (7 portfolios)

  FAIL   Glickman — Trust [Ryan]
           ❌ AUDIT FAIL
           💰 High cash/MMF: 4.2% (target 0.0%)

  FAIL   Smith — Retirement
           ❌ AUDIT FAIL
           📊 Equity drift: +18.3%

  pass   Perse — Brandi Sep [Ryan]
           💰 High cash/MMF: 3.1%

  pass   Aggarwal — Rev Trust
           📉 Fixed Income drift: -16.2%

──────────────────────────────────────────────────────────────
  👤 RYAN CLIENTS (12 portfolios, 2 flagged)
──────────────────────────────────────────────────────────────
  Status  Client                  Account                   Cash   Equity      FI
  ────────────────────────────────────────────────────────────────────────────
  FAIL    Glickman                Trust                    4.2%   68.0%   27.8%  ⚠
  pass    Perse                   Brandi Sep               3.1%   65.0%   31.9%  ⚠
  pass    Jones                   IRA                      0.1%   70.2%   29.7%
  ...

──────────────────────────────────────────────────────────────
  ALL OTHER PORTFOLIOS (143)
──────────────────────────────────────────────────────────────
  Status  Client                  Account                   Cash   Equity      FI
  ────────────────────────────────────────────────────────────────────────────
  FAIL    Smith                   Retirement               1.1%   58.3%    0.0%  ⚠
  pass    Aggarwal                Rev Trust                0.1%   51.8%   47.9%  ⚠
  pass    Anderson                Joint                    0.2%   68.1%   31.7%
  ...
================================================================
```

## Rules

- **ACTION REQUIRED**: Show only flagged portfolios. Sort: Fail first, then pass alphabetically by client. Add `[Ryan]` tag for Ryan portfolios.
- **If nothing flagged**: Replace ACTION REQUIRED block with `✅  All portfolios pass — no issues found.`
- **Ryan Clients section**: Only present when "Ryan to monitor" subfolder exists. Sort same as above.
- **All Other Portfolios**: When Ryan section present, use "ALL OTHER PORTFOLIOS". When absent, use "ALL PORTFOLIOS".
- **⚠ marker**: Add to any row that has flags (even if result = Pass).
- **Column widths**: client 22 chars, account 26 chars, cash/equity/FI right-aligned in 5/7/7 chars.
- **0%-target accounts**: Do NOT flag for drift (suppressed). These show normal-looking weights in the table.

## CSV output format

```csv
client,account,result,cash_wt,fi_wt,fi_var,eq_wt,eq_var,unc_wt,flags,ryan_flag
Glickman,Trust,Fail,4.2,27.8,-2.2,68.0,0.0,0.0,"AUDIT FAIL|High cash/MMF",1
Smith,Retirement,Fail,1.1,0.0,0.0,58.3,18.3,0.0,"AUDIT FAIL|Equity drift",0
```

`flags` column: pipe-delimited list of flag names (no emoji), empty string if none.
