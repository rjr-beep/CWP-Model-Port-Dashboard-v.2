# SETUP — bring the project up on the work laptop

Do these once, in order. Steps 1–3 get you a working session; 4–6 restore the full toolset.

## 1. Get the files local
- Download/clone this (private) repo to the work laptop, e.g. `~/CWP/cwp-cio-dashboard-repo`.

## 2. Connect the folder in Cowork
- Open Cowork → connect/select that folder as your working folder.

## 3. Kick off the new session
- Open `docs/KICKOFF_PROMPT.md`, copy ALL of it, and paste it as your first message.
- Claude will read `docs/HANDOFF.md` + `memory/` + `data/` and confirm it's oriented.

## 4. Re-install the 6 CWP skills
The skills live in `skills/`. Install them so they trigger automatically:
- Easiest: in Cowork, go to **Settings → Capabilities → Skills** and add each skill
  folder under `skills/` (each has a `SKILL.md`). OR
- Ask Claude in the new session: *"Install the skills in ./skills as user skills"* and
  follow its guidance for this build of Cowork. (A session can't self-install skills;
  you add them via Settings, but Claude can read & run the scripts directly from the
  folder in the meantime.)
- The critical two for the open task: **cwp-model-dashboard** and **morningstar-mir-reader**.

## 5. Seed project memory
`memory/` holds three files: `MEMORY.md` (index), `cwp-model-portfolios.md`,
`model-dashboard-project.md`. To restore them into the new session's memory:
- Ask Claude: *"Read memory/MEMORY.md, memory/cwp-model-portfolios.md, and
  memory/model-dashboard-project.md and save them into your project memory."*
- (These capture every convention and the full project history so nothing is re-learned.)

## 6. Recreate the live artifact
- Ask Claude: *"Create a Cowork artifact from dashboard/index.html with id
  cwp-model-portfolio-dashboard."* It will call create_artifact with the HTML.
- Verify: `node /path/to/skills/cwp-model-dashboard/scripts/smoke_test.js dashboard/index.html`
  (run `npm i jsdom` first). Every tab should report OK.

## 7. Reconnect data tools (as needed)
- **AdvisorAssist (Morningstar)** MCP — for refreshing per-fund returns/ratings.
- For the rich exposure data you need the **MIR PDFs** + the `morningstar-mir-reader`
  skill (the full Morningstar data MCP OAuth has been unreliable — see HANDOFF §4).

## You're ready
Continue with the open task in `docs/HANDOFF.md` §5: load SAMHX & SAMBX FI breakdowns
from their MIR PDFs to reach 100% coverage.
