---
name: cwp-model-portfolio-edits
description: Make bulk edits to the CWP Model Portfolio workbook — ticker/fund name replacements, reallocation between positions, row hiding/unhiding, and 100% total verification across all 15 model sheets.
---

## When to use
Use this skill whenever asked to make changes to the CWP Model Portfolio workbook (Model Portfolios - Curated Wealth Partners). Triggers include:
- "Replace [TICKER] with [TICKER]" across all sheets
- "Replace [fund name] with [fund name]"
- "Move [X%] from [TICKER] to [TICKER]" or "set [TICKER] to 0%, add to [TICKER]"
- "Hide/unhide rows for [TICKER]"
- "Check that all sheets still sum to 100%"

---

## Workbook Structure (MEMORIZE THIS)

**16 sheets total:**
- `Info` — stores tolerance band percentages in B3 (±band for most positions) and B4 (±band for VOO/large positions)
- 15 model portfolio sheets (exact names including trailing spaces):
  - `60EQ 40FI Taxable - MF`
  - `60EQ 40FI Taxable - Alts`
  - `60EQ 40FI Tax Exempt - MF`
  - `60EQ 40FI Tax Exempt - Alts`
  - `75EQ 25FI Taxable - MF`
  - `75EQ 25FI Taxable - Alts`
  - `75EQ 25FI Tax Exempt - MF`
  - `75EQ 25FI Tax Exempt - Alts`
  - `85EQ 15FI Taxable - MF ` ← trailing space
  - `85EQ 15FI Taxable - Alts`
  - `85EQ 15FI Tax Exempt - MF`
  - `85EQ 15FI Tax Exempt - Alts`
  - `90EQ 10FI Taxable  ` ← two trailing spaces
  - `90EQ 10FI Tax Exempt ` ← trailing space
  - `100EQ`

**Column layout (each portfolio sheet):**
| Col | Content |
|-----|---------|
| D | Spacer (empty) |
| E | Ticker symbol (ALL CAPS) |
| F | Fund name (ALL CAPS) |
| G | Target allocation % — **HARDCODED value, the only cell you need to edit** |
| H | Lower tolerance band — formula `=G*(1-Info!$B$X)` — auto-updates when G changes |
| I | Upper tolerance band — formula `=G*(1+Info!$B$X)` — auto-updates when G changes |

**Key insight:** Only column G needs to be changed for reallocation. H and I are formulas and recalculate automatically.

**Allocation hierarchy:**
- Each sheet has intermediate SUM subtotal rows that aggregate positions below them
- A grand total row (usually the last used row) contains `=G6+G9+G{equity_block_row}` and should always equal 1.00 (100%)
- Subtotals include hidden/zeroed rows in their SUM ranges — this is by design; setting a position's G to 0 automatically flows through the hierarchy

---

## Operation Playbooks

### 1. Find & Replace — Ticker Symbol

**Use case:** Rename a ticker across all 15 sheets (e.g., BINSX → BGIA)

```javascript
// Scan all sheets, replace old ticker with new in column E values
const sheets = context.workbook.worksheets;
sheets.load("items/name");
await context.sync();

const oldTicker = "BINSX";  // exact, all caps
const newTicker = "BGIA";   // exact, all caps
let totalReplaced = 0;

for (const sheet of sheets.items) {
  try {
    const usedRange = sheet.getUsedRange();
    usedRange.load(["values", "rowIndex", "columnIndex"]);
    await context.sync();
    const values = usedRange.values;
    for (let r = 0; r < values.length; r++) {
      for (let c = 0; c < values[r].length; c++) {
        const v = values[r][c];
        if (typeof v === "string" && v.includes(oldTicker)) {
          const absRow = usedRange.rowIndex + r + 1;
          const absCol = usedRange.columnIndex + c;
          const col = String.fromCharCode(65 + absCol);
          sheet.getRange(`${col}${absRow}`).values = [[v.split(oldTicker).join(newTicker)]];
          totalReplaced++;
        }
      }
    }
  } catch (e) {}
}
await context.sync();
return { totalReplaced };
```

**After writing:** Re-read the cells to confirm display matches expected value.

---

### 2. Find & Replace — Fund Name

**Use case:** Update a full fund name across all 15 sheets (e.g., "BAILLIE GIFFORD INTERNATIONAL ALPHA I" → "BAILLIE GIFFORD INTERNATIONAL ALPHA ETF")

- Always match the existing case convention — fund names are ALL CAPS in this workbook
- Use the same pattern as ticker replacement above, but with the full fund name string
- The search is case-sensitive — use the exact ALL CAPS form

---

### 3. Reallocate Between Positions

**Use case:** Zero out TLG and DHLX, add their allocations to VOO

**Step 1 — Scan to find row numbers:**
```javascript
// Find row numbers for each ticker on each sheet
for (const sheet of sheets.items) {
  const usedRange = sheet.getUsedRange();
  usedRange.load(["values", "rowIndex", "columnIndex"]);
  await context.sync();
  // Look for ticker in column E (values[r][1] when usedRange starts at col D)
  // Record: { sheetName, tickerRowNum, vooRowNum }
}
```

**Step 2 — Compute and write new G values:**
```javascript
// For each sheet:
const vooG  = sheet.getRange(`G${vooRow}`);
const fromG = sheet.getRange(`G${fromRow}`);
vooG.load("values"); fromG.load("values");
await context.sync();

const fromVal = fromG.values[0][0];  // save before zeroing
const vooNew = Math.round((vooG.values[0][0] + fromVal) * 10000) / 10000;

vooG.values  = [[vooNew]];
fromG.values = [[0]];
await context.sync();
```

**Key rule:** Use `Math.round(...* 10000) / 10000` to avoid floating-point drift (e.g., 0.28 + 0.06 + 0.06 = 0.3999999... without rounding).

**H and I columns:** Do NOT touch them. They auto-recalculate.

---

### 4. Hide / Unhide Rows

**User explicitly said "hide"** → use `rowHidden = true` (this workbook's rows are expected to be hidden, not grouped):
```javascript
sheet.getRange(`${rowNum}:${rowNum}`).rowHidden = true;  // hide
sheet.getRange(`${rowNum}:${rowNum}`).rowHidden = false; // unhide
```

---

### 5. Verify All Sheets Sum to 100%

**Always run this after any allocation change:**

```javascript
// For each sheet, find the grand total row (last row with a formula =G6+G9+G...)
// Read its value and confirm it equals 1
const checks = [
  // { name, totalRow } — totalRow is the last used row on each sheet
  { name: "60EQ 40FI Taxable - MF",      totalRow: 35 },
  { name: "60EQ 40FI Taxable - Alts",    totalRow: 32 },
  { name: "60EQ 40FI Tax Exempt - MF",   totalRow: 34 },
  { name: "60EQ 40FI Tax Exempt - Alts", totalRow: 31 },
  { name: "75EQ 25FI Taxable - MF",      totalRow: 35 },
  { name: "75EQ 25FI Taxable - Alts",    totalRow: 32 },
  { name: "75EQ 25FI Tax Exempt - MF",   totalRow: 34 },
  { name: "75EQ 25FI Tax Exempt - Alts", totalRow: 31 },
  { name: "85EQ 15FI Taxable - MF ",     totalRow: 35 },
  { name: "85EQ 15FI Taxable - Alts",    totalRow: 32 },
  { name: "85EQ 15FI Tax Exempt - MF",   totalRow: 34 },
  { name: "85EQ 15FI Tax Exempt - Alts", totalRow: 31 },
  { name: "90EQ 10FI Taxable  ",         totalRow: 32 },
  { name: "90EQ 10FI Tax Exempt ",       totalRow: 31 },
  { name: "100EQ",                        totalRow: 36 },
];

const failures = [];
for (const c of checks) {
  const cell = context.workbook.worksheets.getItem(c.name).getRange(`G${c.totalRow}`);
  cell.load("values");
  await context.sync();
  const total = Math.round(cell.values[0][0] * 10000) / 10000;
  if (total !== 1) failures.push({ sheet: c.name, total });
}
return failures.length === 0 ? "All 15 sheets = 100% ✓" : failures;
```

---

## Workflow for Any Edit Request

1. **Read first** — if you don't know the exact row numbers, scan with `getUsedRange().load("values")` first
2. **Apply changes** — use the relevant playbook above
3. **Verify totals** — always run the 100% check after any allocation change
4. **Verify display** — re-read changed cells to confirm the displayed text matches intent (tickers/names are ALL CAPS)
5. **Report back** — list each sheet changed, old → new values, and confirm totals

## Done When
- Every relevant sheet updated (usually all 15)
- Grand total = 1.00 on every sheet
- Changed cell values confirmed via re-read
- Hidden rows confirmed via `rowHidden` property check
