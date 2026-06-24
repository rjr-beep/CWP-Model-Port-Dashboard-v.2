# KICKOFF PROMPT — paste this as your first message in the new Cowork chat

---

You are taking over an in-progress project. The working folder you're connected to is a
repository that contains everything: the dashboard code, data, maintenance skills, and
project memory.

Before doing anything else:
1. Read `docs/HANDOFF.md` in full — it is the complete project context, current state,
   architecture, conventions, and the next task.
2. Read the three files in `memory/` and save them into your project memory.
3. Skim `data/cwp-models.json` and `data/cwp-funddata.json` so you know the 15 models
   and the per-fund analytics, and `skills/cwp-model-dashboard/SKILL.md` for the
   maintenance workflow.

Then confirm back to me, in a few sentences:
- the 15 models and the dashboard's main features,
- the current data-coverage state (what's complete and the one open gap),
- and the exact next step you'd take.

Do NOT change any files or recreate the artifact until I confirm. Once I do, the first
job is to close the open data gap: load the fixed-income breakdown (duration, maturity,
credit quality) for SAMHX and SAMBX from their Morningstar MIR PDFs — I will provide the
PDFs — using the `morningstar-mir-reader` skill, then merge with
`skills/cwp-model-dashboard/scripts/build_funddata.py`, smoke-test, and update the artifact.

Key guardrails (details in HANDOFF): never fabricate fund data; all math goes through
scripts/dashboard JS, not the model; use Haiku subagents for data querying/parsing;
bump the SEED `version` whenever you re-seed models; always run the jsdom smoke test
before updating the artifact.
