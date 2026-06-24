# HANDOFF — CWP CIO Model Portfolio Dashboard

**Read this first.** It is the complete context needed to continue building this
project in a new Cowork session on another machine. Owner: Ryan (CIO office, CWP),
rr@curatedwealthpartners.com.

---

## 1. What the project is
A **Cowork live artifact** (artifact id `cwp-model-portfolio-dashboard`) that is CWP's
"one-stop shop" for model-portfolio management. It is a single self-contained HTML
file (`dashboard/index.html`). All analytics run client-side in the browser, so
**using the dashboard costs zero tokens**. It was previously built in Cowork (not an
Electron app — that idea was dropped because Electron can't call MCP/Claude at runtime).

### Tabs / features
- **Allocation** — target vs current, allocation donuts, drift chart.
- **Holdings** — per-fund Morningstar analytics (stars, medalist, expense, 1/3/5Y
  returns, 3Y SD, 3Y Sharpe, Max DD); click any ticker → **fund detail card**.
- **Exposures** — full look-through at position AND portfolio level: net asset
  allocation, equity sector weights, world regions, market-cap bands, weighted
  valuation ratios, FI effective duration & credit-quality breakdown. Auto-compares
  **Target vs the What-If Lab scenario**.
- **Performance** — calendar-year backtest (today's target weights × each fund's
  actual annual returns), growth-of-$10k, plus a forward projection from CMAs.
- **What-If Lab** — reweight sleeves (vehicle mix held constant), efficient-frontier
  scatter, max-Sharpe / min-vol search, save-as-new-model.
- **Sleeve Optimizer** — optimize vehicle weights within a sleeve (Sharpe / return /
  min-var / income / expense) using **real pairwise correlations** from calendar-year
  returns 2016–2025 (fallback rho only for pairs with <4yr overlap).
- **Rebalance** — trades to target or to band edge.
- **Assumptions** — globally editable CMAs (generic placeholders; CWP to review).
- **Data Health** — completeness/quality flags + score.

## 2. The 15 models (see `data/cwp-models.json`)
- 60EQ/40FI, 75EQ/25FI, 85EQ/15FI — each in Taxable/Tax-Exempt × MF/Alts (12 models)
- 90EQ/10FI Taxable, 90EQ/10FI Tax-Exempt, 100EQ (3 models)

Conventions (from the source workbook "Model Portfolios … Model Revision RJR"):
- **Tolerance bands**: ±20% relative to target for all positions, EXCEPT VOO ±5%.
  Stored as `bandPct` (absolute %). Bands were given to Town Square.
- **Small-cap sleeve**: GSSC 75% / WIGRX 15% / VKSIX 10%.
- **"Alts" variants** carve out 10% to ARES Strategic Income + Bain Capital Private
  Credit (5% each). These private alts are **excluded from the dashboard** — only
  public positions are tracked, and they sum to 100%.
- **0%-target holdings** (e.g. DSCO/PIMIX/DBLIX in some models) are deliberate exit
  positions; keep them in the spec.

## 3. Architecture facts (do not rediscover)
- `dashboard/index.html` embeds two payloads as constants:
  - `const SEED = {...};` — the models (from cwp-models.json), one minified line.
    SEED has a `version` field; the artifact merges SEED into localStorage
    (`cwp_models_v1`) **only when version changes**, preserving any user-entered
    `currentPct` by ticker. **Always bump the version when re-seeding.**
  - `const FUNDDATA = {...};` — per-fund analytics, inserted right before the
    `/*ANALYTICS_EMBED*/` marker.
- 8 sleeves: Cash, Muni FI, Taxable FI, Alt Credit, US Large, US SMID, Intl Dev, EM.
  `sleeveOf()` in the artifact JS maps holdings → sleeves; keep it consistent with data.
- Only Chart.js / Grid.js / Mermaid CDN tags are allowed in the artifact (exact tags
  are in the create_artifact / update_artifact tool description). `prompt()`/`confirm()`
  do NOT work in the artifact sandbox — use two-step confirm buttons.

## 4. Data sources & hard constraints
- **AdvisorAssist MCP** (Morningstar; a single natural-language tool) returns per-fund
  point-in-time data: category, stars, expense ratio, trailing 1/3/5Y returns, 3Y SD,
  12-mo yield. Batch ~5 tickers, pass fund NAMES as hints or ID resolution fails.
  Money markets (SNSXX) have no metrics. **It CANNOT return**: monthly time series,
  or the detailed FI credit-quality/duration breakdown (confirmed "data not available"
  for SAMHX/SAMBX).
- **Rich exposure data** (sectors, regions, market cap, ratios, FI duration & credit
  quality) comes ONLY from **Morningstar Managed Investment Report (MIR) PDFs**,
  parsed deterministically (zero model tokens) by the `morningstar-mir-reader` skill.
- The **full Morningstar data MCP** (mcp.morningstar.com) is installed but its OAuth
  has historically **failed to complete** (the complete-authentication step returns
  "No OAuth flow in progress" even with matching state). Do not depend on it.
- Sandbox cannot reach Yahoo/Stooq (403). For realized/monthly analytics, provide a
  `returns.csv` or `prices.csv` (wide, monthly, Date + ticker columns) in the folder.
- **NEVER fabricate fund return histories or analytics.** Leave nulls; the UI handles them.

## 5. Current state (as of 2026-06-23)
Data coverage is complete for **18 of 20** model line-items — each is either real
data or correctly N/A-by-design. Recent work this session:
- Wired all MIR exposure data into the dashboard (Exposures tab, fund-detail cards).
- Added **DBLIX** (was missing entirely). It is the Class I mutual-fund share class of
  the same DoubleLine Securitized Credit strategy as the **DSCO** ETF, and only a
  0%-target exit placeholder in the 100EQ model. Portfolio characteristics (asset mix,
  regions, FI duration/maturity/credit quality) are share-class-invariant and were
  copied from DSCO; equity sectors/mcap/ratios = N/A (bond fund); share-class-specific
  performance/expense/rating left null (not fabricated). A `note` field explains this.
- Fund-detail cards now show explicit **"N/A — fixed-income/cash"** for equity-only
  fields on bond/MMF funds (instead of blank panels), and a "fixed-income breakdown
  pending MIR" note when an FI fund lacks the breakdown.

### THE ONE OPEN GAP → first task on the new machine
**SAMHX** (High Yield Bond / "Virtus Seix High Yield I") and **SAMBX** (Bank Loan /
"Virtus Seix Floating Rate High Inc I") still have `fi: null` in BOTH
`cwp-mirdata.json` and `cwp-funddata.json` — their MIR fixed-income section
(duration / maturity / credit quality) was never parsed, and the source PDFs were
lost when the prior session ended. **To close it:**
1. Get the SAMHX and SAMBX Morningstar MIR PDFs (Ryan to provide).
2. Run the `morningstar-mir-reader` skill (`scripts/mir_exposures.py`) to extract the
   FI section.
3. Merge via `skills/cwp-model-dashboard/scripts/build_funddata.py` (nulls don't clobber).
4. `node --check` the script block + run `scripts/smoke_test.js` (jsdom).
5. `update_artifact` (or recreate). Then all 20 lines = 100% real-or-N/A coverage.

## 6. How to make ANY change (the maintenance loop)
Always use the **`cwp-model-dashboard`** skill. In short:
1. Edit the canonical file in `data/` (or the artifact JS for code changes).
2. Re-embed with the skill scripts: `build_funddata.py` (FUNDDATA) or
   `embed_payload.py` (SEED/ANALYTICS). Bump SEED `version` when re-seeding models.
3. Extract the `<script>` block → `node --check`.
4. jsdom smoke test (`scripts/smoke_test.js <html>`): renders every tab of model[0]
   plus overview/assumptions; must report no FAIL.
5. `update_artifact` with the updated HTML.
- Token routing: use **Haiku subagents** for AdvisorAssist querying/parsing/JSON;
  **scripts** for all math/validation; a **strong model only** for artifact code
  changes and new financial math. Never route arithmetic through a model.

## 7. Related skills in this repo
- `cwp-model-dashboard` — maintain the dashboard (THE main skill; has all scripts).
- `morningstar-mir-reader` — extract MIR PDFs → exposure data (needed for the open gap).
- `cwp-holdings-reader` — parse Schwab Holdings CSVs for analysis.
- `model-transition-analysis` — tolerance-band + tax-lot transition analysis from Schwab CSVs.
- `cwp-model-portfolio-edits` — bulk edits to the model workbook.
- `portfolio-audit` — daily allocation audit across portfolio PDFs.
