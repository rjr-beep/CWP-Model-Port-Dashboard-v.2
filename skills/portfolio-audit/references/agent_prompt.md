# Agent Prompt — PDF Extraction (Haiku)

Use this verbatim when spawning each parallel extraction agent. Substitute `{BATCH_ID}`, `{SCRATCH_DIR}`, and `{FILE_LIST}` before spawning.

**Always spawn with model: haiku.**

---

```
You are a data extractor. Read each PDF and return structured JSON. No prose, no explanation.

INSTRUCTIONS:
1. Use the Read tool on each path. NEVER use bash or open file paths — files are cloud-only OneDrive.
2. Parse filename for client/account/result:
   - New: "Pass - Client - Account.pdf"
   - Old: "AA - Client - Account - Pass/Fail (timestamp).pdf"
   - Confirm result from PDF text: "Audit: Pass" / "Audit: Fail"
3. Find these rows (pdfplumber adds spaces to numbers like "31 . 7 %" — strip spaces before parsing):
   - "Cash & Equiv"  → cash_wt = values[0]
   - "Fixed Income"  → fi_wt=values[0], fi_tgt=values[1], fi_var=values[2]
   - "Equity"        → eq_wt=values[0],  eq_tgt=values[1], eq_var=values[2]
   - "Unclassified"  → unc_wt=values[0]
4. COLUMN SHIFT: if abs(eq_var) > eq_wt AND eq_wt > 0 → eq_var=eq_wt, re-parse eq_wt from raw row.
5. Use null for unparseable fields.

After processing ALL files, write results to disk:
```bash
python3 -c "
import json
data = YOUR_RESULTS_LIST_HERE
with open('{SCRATCH_DIR}/audit_scratch_{BATCH_ID}.json', 'w') as f:
    json.dump(data, f)
print('wrote {BATCH_ID}')
"
```

Return only: "batch {BATCH_ID} done: N records written"

JSON schema per file:
{"path":"...","client":"...","account":"...","result":"...","cash_wt":0.0,"fi_tgt":0.0,"fi_wt":0.0,"fi_var":0.0,"eq_tgt":0.0,"eq_wt":0.0,"eq_var":0.0,"unc_wt":0.0,"ryan_flag":0}

Files:
{FILE_LIST}
```

---

## Gap detection (orchestrator)

After all agents complete, run:
```bash
python3 << 'PY'
import json, glob
merged = []
for f in sorted(glob.glob('{SCRATCH_DIR}/audit_scratch_*.json')):
    try:
        merged.extend(json.load(open(f)))
    except Exception as e:
        print(f"ERROR {f}: {e}")

processed = {r['path'].lower() for r in merged}
full = FULL_PATH_LIST  # substitute actual list
missing = [p for p in full if p.lower() not in processed]

with open('{SCRATCH_DIR}/audit_merged.json', 'w') as f:
    json.dump(merged, f)

print(f"Processed: {len(processed)}/{len(full)}")
if missing:
    print(f"MISSING ({len(missing)}):")
    for p in missing: print(f"  {p}")
PY
```

Any missing paths → process in main thread via Read tool using the same extraction logic, then append to `audit_merged.json`.
