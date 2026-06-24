---
name: morningstar-mir-reader
description: Extract structured data from Morningstar Managed Investment Report (MIR) PDFs — ratings, trailing returns, risk stats (alpha/beta/Sharpe/SD), capture ratios, max drawdown, calendar-year returns — and merge it into the CWP dashboard data files. Use whenever Morningstar MIR PDFs, fund report PDFs, or "Managed Investment Report" files are uploaded, or when asked to "read the Morningstar reports", "update fund data from the PDFs", "extract the fund reports".
---

# Morningstar MIR PDF Reader

Extracts ~40 fields per fund from Morningstar Managed Investment Report PDFs at minimum token cost. Proven on 17 CWP fund reports (2026-06).

## Architecture (3 stages — do not skip the pre-filter)
1. **Deterministic pre-filter** (`scripts/mir_filter.py`, zero tokens): `pdftotext -layout` each PDF, then cut to ~10-15KB excerpts containing only the data blocks. Raw text is ~375KB/report — never feed it to a model.
2. **Haiku subagents** (Agent tool, model:"haiku", batches of 5-6 funds, run in parallel): parse excerpts → strict JSON. Use ONLY for irregular content: medalist glyph, star count, fund name/category/yield header, calendar-year return tables. See prompt template in `references/agent_prompt.md`.
3. **Deterministic re-parse** (`scripts/mir_merge.py`, zero tokens): regex-parses the regular numeric blocks (Risk & Return Measures, Trailing Returns, Market Volatility) directly from full text — MORE RELIABLE than the model for these — validates ranges, merges with agent output (deterministic wins on overlap), computes pairwise correlations from calendar-year returns, writes `cwp-mirdata.json` and merges key fields into `cwp-funddata.json`.

Then embed into the dashboard artifact per the cwp-model-dashboard skill (FUNDDATA + corr) and update_artifact.

## Hard-won parsing facts
- Medalist rating is a font glyph: Œ=Gold, „=Silver, ´=Bronze, ˇ=Neutral, ¨=Negative; ‰ and others → null. Stars = count of "Q" chars next to "Morningstar Rating"; "—" = unrated.
- "Risk & Return Measures" table: rows Alpha/Beta/R-Squared/Sharpe Ratio/Standard Deviation %, each with 9 numbers = (Investment, Cat Avg, Cat Index) × (3Y, 5Y, 10Y). Take cols 1, 4, 7.
- "Trailing Returns (Annualized)": rows "1 Year/3 Years/5 Years/10 Years" with 5 cols: Total Ret, Investor Ret, % Rank in Cat, Category Ret, Index Ret. "—" is common (newer funds, ETFs lack Investor Ret).
- Strip "Risk & Return Measures 31 May 2026" header from the trailing section before regex — date tokens otherwise pollute numbers (the 31.0 bug).
- Calendar-year returns: header row with years 2016..2025+YTD; data rows labeled "Inv (NAV)"/"Investment", "Category", "Index". Equity-fund layout puts rows ~4-6 lines below header; bond-fund layout up to ~20 lines (style box in between) — window 26 lines. Italic years = extended (pre-inception) performance; keep but know it's backfilled.
- Values like APHYX 2020 = 81.64% are REAL (EM growth in 2020). Validation range for calendar returns: −60..+100.
- Money market funds (SNSXX) have no MIR/metrics.
- Annual-return correlations are small-sample (≤10 obs) — use intra-sleeve only, fallback 0.85 for pairs with <4 common years.

## Exposures extraction (stage 4 — fully deterministic, zero tokens)
`scripts/mir_exposures.py <exdir> <project_folder>` parses portfolio-composition sections directly from full text: asset allocation (Net col), market cap (Giant..Micro), P/E-P/B-P/S-P/CF-div yield, world regions, equity sectors (11; "Communication Srvs." label is split across lines — its number row starts with glyph `i`), FI duration/maturity, credit quality (BB/B rows are prefixed "Below Investment"/"Grade"). Sector/region tables sit mid-line in a 3-column layout — do NOT line-anchor those regexes. Validates that alloc/mcap/sectors/creditQuality sum to ~100. Equity funds have no FI section and vice versa — nulls are correct.

## Steps
1. `pdftotext -layout` all PDFs to a temp dir; identify ticker per file from lines 3-8.
2. Edit TICK map in `scripts/mir_filter.py`; run → `ex_<TICKER>.txt` excerpts.
3. Run `scripts/mir_exposures.py` (deterministic, before any agents).
4. Spawn parallel Haiku agents (≤6 funds each) with `references/agent_prompt.md`, each writing `out_<X>.json` via bash heredoc.
5. Run `scripts/mir_merge.py` — it re-parses numeric blocks deterministically, validates, cross-checks against existing cwp-funddata.json values (flag divergence >0.5), computes correlations, writes outputs.
6. Embed + smoke test + update_artifact per cwp-model-dashboard skill.
