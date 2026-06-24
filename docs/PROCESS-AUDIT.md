# CWP Model Dashboard — Process & Model-Routing Audit
*As of 2026-06-11. Token figures are rough orders of magnitude per run.*

## Architecture principle
All recurring math (frontier, optimizers, drift, projections, quality scores) runs **client-side in the dashboard's JavaScript — zero tokens, zero model calls**. Claude is only involved when data or code changes. That is the single biggest efficiency decision in this build: the original spec routed metric calculation through Claude models daily (~5,000 tokens/day); the shipped design spends ~0 on a normal day.

## Process inventory

| # | Process | Frequency | Steps | Model used (this build) | Optimal routing | Token cost now → with skill |
|---|---------|-----------|-------|------------------------|-----------------|------------------------------|
| 1 | View dashboard, run what-ifs, optimizers, rebalance sims | Daily | Open artifact; all math in JS | None | None | 0 → 0 |
| 2 | Fund data refresh (ratings, expenses, trailing returns, SD, yields) | Daily/weekly | 4-6 AdvisorAssist queries → parse tables → validate → cwp-funddata.json → embed → smoke test → update_artifact | Fable (everything) | **Haiku subagent** for query+parse+JSON emit; deterministic scripts for validate/embed/test; Fable only orchestrates and ships | ~15-20k → ~4-6k |
| 3 | Model workbook re-seed (new Model Revision xlsx) | Monthly/quarterly | parse_models.py → verify 100% totals → bump SEED version → embed → smoke → update_artifact | Fable | Scripts are deterministic; Fable/Sonnet orchestrates (judgment needed on layout changes) | ~20k first time → ~5k |
| 4 | Historical analytics (when returns.csv lands) | Quarterly | analytics_pipeline.py → cwp-analytics.json → embed → smoke → ship | Fable | Pure scripts; any model orchestrates | ~10k → ~4k |
| 5 | Dashboard feature changes (new tabs, math, UI) | Ad hoc | Edit HTML/JS, jsdom smoke test, ship | Fable | **Keep on Fable/Sonnet** — code design and financial-math correctness is where the strong model earns its cost | n/a |
| 6 | CMA/assumption updates | Ad hoc | Edit in Assumptions tab | None | None (user does it in UI) | 0 |
| 7 | One-off fund lookups ("what's the yield on SAMBX?") | Ad hoc | 1 AdvisorAssist query | Fable | **Haiku subagent** or direct query — no reasoning needed | ~2k → ~1k |

## Model-routing rules (now encoded in the skill)
- **Haiku**: AdvisorAssist data extraction, table parsing, JSON emission, any "fetch and reformat" work. High volume, zero judgment.
- **Sonnet**: routine orchestration of script pipelines, workbook re-seeds where layout matches expectations.
- **Fable/Opus**: artifact code changes, new financial-math features, anything where a silent error corrupts CIO decisions, debugging layout changes in new workbooks.
- **No model**: everything the scripts and the dashboard JS already do deterministically. Never route arithmetic through a model — it's slower, costlier, and less accurate than the JS/Python that already exists.

## Validation gates (unchanged regardless of model)
1. parse_models.py asserts every model totals 100% ± 0.5.
2. build_funddata.py range-checks every metric (returns −60..+80%, SD 0..40%, yield 0..12%, expense 0..2.5%) and refuses to ship out-of-range values without explicit override.
3. `node --check` on the artifact script block.
4. jsdom smoke test renders every tab before update_artifact.
5. Fund data always carries `asof`; the dashboard displays it so stale data is visible.

## Known inefficiencies / future fixes
- AdvisorAssist returns prose tables → parsing burns tokens. When the Morningstar **data MCP** OAuth completes, switch to its structured tools (likely JSON out) and re-measure; expect refresh cost to halve again.
- 0-byte stray file `cwp-model-dashboard.skill` in session outputs can be ignored.
- If refresh becomes truly daily, move it to a **scheduled task** (runs without Ryan opening a session) — ask Claude to "schedule the fund refresh every weekday at 6am".
