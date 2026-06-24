---
name: cwp-model-dashboard
description: Maintain the CWP Model Portfolio Dashboard artifact (id cwp-model-portfolio-dashboard). Use when asked to refresh fund data (ratings/returns/yields), update models from a new workbook, refresh analytics/returns data, re-seed the dashboard, or anything about the model dashboard, efficient frontier, what-if lab, sleeve optimizer, or rebalance simulator. Triggers: "refresh the fund data", "update the models", "new model workbook", "refresh analytics", "refresh the dashboard", "add returns data", "historical returns for the models", "daily refresh".
---

# CWP Model Portfolio Dashboard — Maintenance Skill

The dashboard is a Cowork **live artifact** (`cwp-model-portfolio-dashboard`). All state lives in the artifact's localStorage (`cwp_models_v1`); models and analytics are embedded into the HTML as `const SEED` and `const ANALYTICS` constants. Canonical files live in the project folder (Model Portfolio Dashboard Project): `cwp-models.json`, `cwp-analytics.json`, `analytics_pipeline.py`.

## Architecture facts (do not rediscover)
- Artifact HTML has markers: `const SEED = {...};` (one line, minified JSON) and `/*ANALYTICS_EMBED*/`. `scripts/embed_payload.py` rewrites both idempotently.
- SEED has a `version` field; the artifact merges seeds into localStorage **only when version changes**, preserving user-entered `currentPct` by ticker. Always bump version when re-seeding.
- Sleeves (8): Cash, Muni FI, Taxable FI, Alt Credit, US Large, US SMID, Intl Dev, EM. Mapping logic `sleeveOf()` lives in the artifact JS; keep parse + artifact consistent.
- Performance/What-If/frontier run client-side from editable CMAs (Assumptions tab). Historical stats render automatically when `const ANALYTICS` is embedded.
- Sandbox cannot reach Yahoo/Stooq (403) and web_fetch returns empty for them. Get history from: Morningstar MCP (if enabled in session), or a user-provided `returns.csv` / `prices.csv` (wide monthly, Date + ticker columns) in the project folder.
- `prompt()/confirm()` don't work in the artifact sandbox — use two-step confirm buttons.
- Only Chart.js/Grid.js/Mermaid CDN tags allowed in artifact HTML (exact tags in create_artifact tool description).

## Model routing (token efficiency — follow strictly)
- **Haiku subagent** (Agent tool, model:"haiku"): all AdvisorAssist querying, table parsing, JSON emission. Zero judgment work.
- **Sonnet or main model**: routine pipeline orchestration, re-seeds where workbook layout is unchanged.
- **Strong model only for**: artifact code changes, new financial math, workbook layout changes. Never route arithmetic through any model — scripts and dashboard JS do all math deterministically.
- Dashboard usage itself (what-ifs, optimizers, rebalance) costs zero tokens — never re-derive in chat what the artifact computes client-side.

## Workflows

### 0. Daily/weekly fund data refresh (most common)
Distinct tickers live in `cwp-models.json` (currently 18). Morningstar's AdvisorAssist MCP tool (natural-language; server id in MEMORY) returns per-fund point-in-time data only — no time series.
1. Spawn a **Haiku subagent** with: the ticker list + fund names (from cwp-models.json), instructions to query AdvisorAssist in batches of ~5 with fund names as hints (bare tickers in big batches fail ID resolution and return blank rows; money markets like SNSXX have no metrics — skip), asking for: category, star rating, net expense ratio, trailing 1/3/5-yr returns, 3-yr std dev, 12-mo yield. Subagent emits strict JSON: `{"asof":"YYYY-MM-DD","funds":{"VOO":{"cat":..,"stars":..,"exp":..,"r1":..,"r3":..,"r5":..,"sd3":..,"yld":..},...}}` with nulls for unavailable.
2. `python3 scripts/build_funddata.py <subagent_output.json> "<project folder>" <artifact.html>` — validates ranges (refuses out-of-range without --force), merges (nulls don't clobber), embeds.
3. `node --check` extracted script block; jsdom smoke test (scripts/smoke_test.js); `update_artifact`.
4. If a value fails validation, re-query that one ticker before considering --force.

### 1. New/updated model workbook (xlsx)
1. `python3 scripts/parse_models.py "<workbook.xlsx>" "<project folder>/cwp-models.json" --version YYYY-MM-DD-N`
   - Excludes ARES/BAIN (private) rows. Bands: bandPct = (HighBound − LowBound)/2 × 100. Verify every model totals 100%.
2. Re-embed: `python3 scripts/embed_payload.py <artifact.html> --models cwp-models.json [--analytics cwp-analytics.json]`
3. Syntax check (`node --check` on extracted script), then `update_artifact`.

### 2. Refresh analytics (returns data available)
1. Ensure `returns.csv` (monthly returns, % or decimal autodetected) or `prices.csv` (adjusted month-end) is in the project folder. From Morningstar MCP: fetch monthly returns per distinct ticker in cwp-models.json, assemble the wide CSV first.
2. `python3 analytics_pipeline.py "<project folder>" --rf 3.0` → writes `cwp-analytics.json` (per-ticker stats + per-model realized stats, trailing returns, growth of $10k; weights renormalized over available tickers, requires >60% coverage).
3. Embed + update artifact as above.
4. NEVER fabricate return data. If no source, leave ANALYTICS absent — the artifact shows the correct empty state.

### 3. Smoke test before update_artifact (recommended)
`npm i jsdom` then run the artifact script in JSDOM with Chart mocked and localStorage stubbed; render every tab of model[0] plus overview/assum views; check no exceptions. (See scripts/smoke_test.js.)

## Conventions
- Tolerance bands: ±20% relative to target (VOO ±5%) — from workbook Info sheet, given to Town Square.
- Small cap sleeve: GSSC 75 / WIGRX 15 / VKSIX 10.
- 0% targets are deliberate exit positions; keep them.
- Default CMAs in the artifact are generic placeholders — CWP edits them in the Assumptions tab; user edits persist in localStorage and survive seed bumps.
