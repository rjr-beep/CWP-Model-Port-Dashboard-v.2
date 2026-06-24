---
name: portfolio-audit
description: "Run a daily asset allocation audit across all portfolio PDFs for Curated Wealth Partners. Uses 25 parallel Haiku agents for extraction with incremental disk persistence, automatic gap detection, spend-limit fallback, and HTML report output for all portfolios. Flags Audit Fails, high cash/MMF (more than 2%), unclassified (more than 5%), and allocation drift (more than 15%) with column-shift correction and 0%-target suppression. Ryan to monitor subfolder gets a dedicated section. Use when asked to run the portfolio audit, audit portfolios, check the latest batch, any fails today, check allocation drift, or portfolio audit."
---

# Portfolio Audit — Curated Wealth Partners

## Architecture

```
25 Haiku agents → extract PDFs → write to audit_scratch_NN.json
Sonnet main thread → read disk → gap check → fallback → flags → report
```

**No PDF content enters the main context.** All extraction happens in sub-agents. Main thread only reads small JSON results files.

## Folder structure

Batch folders: `C:\Users\rr\...\Portfolios\Output\YYYY.MM.DD HH.MM`
Always use the lexicographically latest batch.

Subfolders:
- `Ryan to monitor/` (case-insensitive "ryan" match) → Ryan Clients section
- Other subfolders (`reviewed/`, `rebalancing/`, `townsquare/`) → include in main audit

## Scratch directory

Determine at runtime:
```bash
python3 -c "import glob; p=glob.glob('/sessions/*/mnt/Output'); print(p[0] if p else '/tmp')"
```

Clear prior files: `rm -f {SCRATCH_DIR}/audit_scratch_*.json`

## Agent strategy

- **Model:** Haiku (not Sonnet — extraction requires no reasoning, ~20× cheaper)
- **Count:** 25 parallel agents, ~6 PDFs each for a 155-portfolio batch
- **Output:** Each agent writes `audit_scratch_{BATCH_ID}.json` to disk, returns only a one-line confirmation
- **Prompt:** Minimal — see `references/agent_prompt.md` for verbatim text

## PDF reading (critical)

**Always use the Read tool. Never bash or direct file paths.** OneDrive files are cloud-only — bash/pdfplumber fails with OSError.

pdfplumber inserts spaces in numbers (`31 . 7 %`) — strip before parsing:
```python
pcts = re.findall(r'-?\s*\d+\.\d+\s*%', line)
values = [float(p.replace(' ', '').replace('%', '')) for p in pcts]
```

Row prefixes → `[weight, target, var%]`:
- `Cash & Equiv` → `[cash_wt]`
- `Fixed Income` → `[fi_wt, fi_tgt, fi_var]`
- `Equity` → `[eq_wt, eq_tgt, eq_var]`
- `Unclassified` → `[unc_wt]`

## Column shift detection

When a row has 0% target, pdfplumber's column layout shifts — `eq_var` parses as `eq_wt`.

**Fix:** if `abs(eq_var) > eq_wt` AND `eq_wt > 0` → re-parse: `eq_var = eq_wt`, `eq_wt` = first numeric in raw row.

## Gap check + fallback

After all agents complete:
1. Read all `audit_scratch_*.json` → merge into `audit_merged.json`
2. Diff processed paths against full PDF list
3. Any missing → process in main thread via Read tool
4. Log: `⚠ Fallback: N files recovered`

This handles spend-limit failures and unspawned batches silently.

## Flagging thresholds

| Flag | Condition |
|---|---|
| ❌ AUDIT FAIL | result == "Fail" |
| 💰 High cash/MMF | cash_wt > 2.0% |
| ⚠️ Unclassified | abs(unc_wt) > 5.0% |
| 📉 Fixed Income drift | abs(fi_var) > 15.0% |
| 📊 Equity drift | abs(eq_var) > 15.0% |

**Suppression:** if `eq_tgt == 0 AND fi_tgt == 0` → skip drift flags (all-cash/specialty account).

## Outputs


- `Daily Audit Reports\audit_YYYY-MM-DD.html` — self-contained HTML report with CWP branding, all portfolios, responsive and print-friendly



Cleanup scratch files after saving (scratch stays in Output root, reports go to Daily Audit Reports subfolder): `rm -f {SCRATCH_DIR}/audit_scratch_*.json {SCRATCH_DIR}/audit_merged.json`

## Delivery

Teams webhook **does not work** from the Cowork bash sandbox (outbound to office.com returns 403). Primary delivery = chat session output + saved files.

## Report format

See `references/report_format.md`. Sort: Fail first, then Pass alphabetically. ⚠ on flagged rows. `[Ryan]` tag in ACTION REQUIRED. Note fallback count in header if used.

## Python script (Windows only)

`scripts/portfolio_audit.py` — runs on Windows with locally synced OneDrive files.
Requires: `pip install pdfplumber`
Teams delivery configured via webhook URL in script (works outside sandbox).
