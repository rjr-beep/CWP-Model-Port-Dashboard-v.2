---
name: cwp-model-portfolios
description: "CWP's 15 model portfolios — lineup, tolerance band conventions, and where the canonical allocation data lives"
metadata: 
  node_type: memory
  type: project
  originSessionId: 0cb6c14b-2bae-450b-a625-f5c21a52490c
---

CWP (Curated Wealth Partners) runs 15 model portfolios, sourced from "Model Portfolios - Curated Wealth Partners- Model Revision RJR (IN PROCESS).xlsx" (uploaded 2026-06-11):

- 60EQ 40FI, 75EQ 25FI, 85EQ 15FI — each in Taxable/Tax Exempt × MF/Alts variants (12 models)
- 90EQ 10FI Taxable, 90EQ 10FI Tax Exempt, 100EQ (3 models)

Conventions (from workbook Info sheet):
- Tolerance bands: ±20% relative to target for all positions, except VOO ±5% (because it's large). Bands given to Town Square.
- Small cap sleeve weights: GSSC 75% / WIGRX 15% / VKSIX 10%.
- "Alts" model variants carve out 10% to ARES Strategic Income + Bain Capital Private Credit (5% each) — **excluded from the dashboard for now**; only public positions tracked, which sum to 100%.
- 0% target holdings (e.g. DSCO, PIMIX in several models) are deliberate exit positions, kept in the model spec.

Canonical parsed data: `cwp-models.json` in the project folder (Model Portfolio Dashboard Project). Asset classes used: Cash, Fixed Income (Tax Exempt/Taxable), Alternatives (Alternative Credit: SAMHX/SAMBX), Equity (US Large Cap, US Mid/Small, Intl Developed, Emerging).

Related: [[model-dashboard-project]]
