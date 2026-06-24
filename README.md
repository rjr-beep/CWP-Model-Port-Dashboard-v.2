# CWP CIO Model Portfolio Dashboard

Portable repository for Curated Wealth Partners' CIO Model Portfolio Dashboard — a
Cowork **live artifact** plus its canonical data, maintenance skills, scripts, and
project memory. This bundle exists to move the entire project to another machine
and let a fresh Claude/Cowork session **take over seamlessly**.

> ⚠️ **PROPRIETARY — KEEP THIS REPO PRIVATE.**
> It contains CWP's model-portfolio allocations, fund analytics, and internal
> process notes. Create the GitHub repository as **Private**. Do not publish.

## What this is
A single-file HTML dashboard for CWP's **15 model portfolios** with: allocation &
drift, holdings with Morningstar analytics, full look-through **Exposures**
(sectors / regions / market cap / ratios / fixed-income duration & credit quality),
a historical backtest, a **What-If Lab**, an efficient-frontier **Sleeve Optimizer**
(real pairwise correlations), and a **Rebalance** simulator. All math runs
client-side in the browser — using the dashboard costs zero tokens.

## Repository layout
```
dashboard/index.html      The artifact (self-contained HTML). Recreate it as a Cowork artifact.
data/                     Canonical data — the single source of truth.
  cwp-models.json           15 models, holdings, target weights, tolerance bands.
  cwp-funddata.json         Per-fund Morningstar + MIR analytics (embedded into the artifact as FUNDDATA).
  cwp-mirdata.json          Full Managed Investment Report extract (superset of funddata).
scripts/analytics_pipeline.py   Returns→stats pipeline (needs returns.csv/prices.csv).
skills/                   The 6 CWP-custom skills (SKILL.md + scripts). Re-install on the new machine.
memory/                   Project memory — paste into the new session's memory (see SETUP.md).
docs/
  HANDOFF.md              ← READ THIS FIRST. Full context + current state + next steps.
  SETUP.md                Step-by-step setup on the work laptop.
  KICKOFF_PROMPT.md       Copy/paste this into the first message of the new Cowork chat.
  PROCESS-AUDIT.md        Token-routing / process audit from the original build.
```

## Quick start on the new machine
1. Clone/download this repo into a folder.
2. Open Cowork, connect that folder.
3. Open `docs/KICKOFF_PROMPT.md`, copy its contents, paste as your first message.
4. Follow `docs/SETUP.md` to re-install the skills, seed memory, and recreate the artifact.

Dashboard last updated: see `data/*` timestamps and `memory/model-dashboard-project.md`.
