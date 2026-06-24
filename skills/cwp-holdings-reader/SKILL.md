---
name: cwp-holdings-reader
description: >
  Parse Schwab Holdings CSV files for CWP portfolio analysis. Extracts all public equity/fund
  positions, consolidates all Schwab money market funds (SWVXX, SNAXX, SNVXX, SGUXX, SNOXX,
  SCOXX, SNSXX, SUTXX, SWTXX, SWOXX, SWKXX, SCAXX, SWYXX, SNYXX, SWWXX, SCTXX, SGVT) to a
  single SNSXX cash row, excludes private alternatives (CUSIP-format symbols, Ares, Bain),
  and performs four-way validation: Shares×Price=MV per position, portfolio sum vs CSV total,
  duplicate ticker check, and cross-file share reconciliation with the Cost Basis CSV.
---

# CWP Holdings Reader — Schwab CSV Parsing

## Purpose
Parse Schwab Holdings CSV files for use in the CWP Portfolio Transition Tool. Extracts all public equity/fund positions, consolidates Schwab money market funds to SNSXX, excludes private alternatives, and performs a four-way validation check.

---

## Schwab Holdings CSV Format

Schwab holdings exports typically follow this structure:

```
"Positions for account XXXXXXXX as of MM/DD/YYYY HH:MM:SS AM/ET"

"Symbol","Description","Qty","Price","Price Change %","Price Change $","Market Value","Day Change %","Day Change $","Cost Basis","Gain/Loss %","Gain/Loss $","Ratings","Reinvest Dividends?","Capital Gains?","% Of Account","Security Type"
"VOO","VANGUARD S&P 500 ETF","229.3180","$378.47",...,"$86,789.24",...
```

Key columns: Symbol, Description, Qty (shares), Price, Market Value  
Footer row: `"Account Total","",...,"$1,234,567.89",...` — used for validation

---

## Step A — Parse Holdings with AI (Haiku)

**What to send:** First 8,000 characters of the CSV text  
**Prompt:**

```
This is a Schwab holdings export CSV. Extract ALL positions including money market funds 
(SNAXX, SNSXX, SNVXX, SWVXX, SUTXX, SGUXX, SNOXX, SCOXX, SWTXX, SWOXX, SWKXX, SCAXX, 
SWYXX, SNYXX, SWWXX, SCTXX, SGVT). Skip blank rows, Total/summary rows, and private 
alternative investments (CUSIP-format symbols, Ares, Bain). 
For each position return JSON: ticker, description, shares, price, marketValue. 
Return ONLY a raw JSON array. No markdown, no code fences.
```

**Expected output:** JSON array of position objects.

---

## Money Market Fund Consolidation

### Complete Schwab MM Family (as of 2026 — source: schwab.com/money-market-funds)

| Ticker | Fund Name | Category |
|--------|-----------|----------|
| SWVXX  | Schwab Prime Advantage Money Fund – Investor Shares | Prime (Taxable) |
| SNAXX  | Schwab Prime Advantage Money Fund – Ultra Shares | Prime (Taxable) |
| SNVXX  | Schwab Government Money Fund – Investor Shares | Gov't/Treasury (Taxable) |
| SGUXX  | Schwab Government Money Fund – Ultra Shares | Gov't/Treasury (Taxable) |
| SNOXX  | Schwab Treasury Obligations Money Fund – Investor Shares | Gov't/Treasury (Taxable) |
| SCOXX  | Schwab Treasury Obligations Money Fund – Ultra Shares | Gov't/Treasury (Taxable) |
| SNSXX  | Schwab U.S. Treasury Money Fund – Investor Shares | Gov't/Treasury (Taxable) |
| SUTXX  | Schwab U.S. Treasury Money Fund – Ultra Shares | Gov't/Treasury (Taxable) |
| SWTXX  | Schwab Municipal Money Fund – Investor Shares | Municipal (Tax-Exempt) |
| SWOXX  | Schwab Municipal Money Fund – Ultra Shares | Municipal (Tax-Exempt) |
| SWKXX  | Schwab California Municipal Money Fund – Investor Shares | Municipal (Tax-Exempt) |
| SCAXX  | Schwab California Municipal Money Fund – Ultra Shares | Municipal (Tax-Exempt) |
| SWYXX  | Schwab New York Municipal Money Fund – Investor Shares | Municipal (Tax-Exempt) |
| SNYXX  | Schwab New York Municipal Money Fund – Ultra Shares | Municipal (Tax-Exempt) |
| SWWXX  | Schwab AMT Tax-Free Money Fund – Investor Shares | Municipal (Tax-Exempt) |
| SCTXX  | Schwab AMT Tax-Free Money Fund – Ultra Shares | Municipal (Tax-Exempt) |
| SGVT   | Schwab Government Money Market ETF | MM ETF (Taxable) |

### Consolidation Rule
After AI parsing, group ALL MM tickers into a single `SNSXX` row:

```javascript
var MM_TICKERS = [
  // Prime (taxable)
  'SWVXX','SNAXX',
  // Government & Treasury (taxable)
  'SNVXX','SGUXX','SNOXX','SCOXX','SNSXX','SUTXX',
  // Municipal (tax-exempt)
  'SWTXX','SWOXX','SWKXX','SCAXX','SWYXX','SNYXX','SWWXX','SCTXX',
  // Money Market ETF
  'SGVT'
];

function isMM(sym) {
  return MM_TICKERS.indexOf((sym||'').toUpperCase()) !== -1;
}

// Consolidate all MM to single SNSXX row
if (mmRows.length > 0) {
  var totalMMMV = mmRows.reduce((s, r) => s + r.marketValue, 0);
  cleanRows.push({
    ticker: 'SNSXX',
    description: 'Cash / Money Market (consolidated)',
    shares: null, price: 1.00, marketValue: totalMMMV, isMM: true
  });
}
```

### Why SNSXX?
All 30 CWP models include SNSXX at `{target: 0.5%, low: null, high: null, status: 'no_band'}`. Cash shows as "⚪ No Band" and generates a "Deploy excess cash" SELL trade when balance > 0.5% of denominator.

---

## Private Alternative Exclusion

```javascript
var PRIVATE_KW = ['ares','bain','private credit','private equity','alternative investment'];
var PRIVATE_SYMS = ['04020E404']; // Ares Capital CUSIP

function isPrivate(sym, desc) {
  if (!sym || sym === 'nan') return true;
  var s = sym.toUpperCase();
  if (isMM(s)) return false;  // MM is never private
  if (PRIVATE_SYMS.indexOf(s) !== -1) return true;
  if (/^[0-9][0-9A-Z]{8}$/.test(s)) return true;  // CUSIP pattern
  var d = (desc || '').toLowerCase();
  for (var i = 0; i < PRIVATE_KW.length; i++) {
    if (d.indexOf(PRIVATE_KW[i]) !== -1) return true;
  }
  return false;
}
```

Common patterns: CUSIP symbols like `04020E404` (Ares), symbol `"NO NUMBER"` with "Bain Capital" in description.

---

## Step B — Validation Checks (Four-Way)

**Check 1 — Shares × Price = MV** (per position, tolerance < 1% or < $1)  
**Check 2 — Sum vs CSV Total** (scan last 20 lines for "Account Total" row)  
**Check 3 — Duplicate tickers** (flag any ticker appearing more than once)  
**Check 4 — Cross-file share recon** (when Cost Basis CSV also loaded, match share counts per ticker, tolerance < 0.01 shares)

---

## Denominator Rule

```
Denominator = ALL parsed positions including SNSXX (MM/cash)
Denominator EXCLUDES private alts (filtered before this step)
```

---

## Integration with CWP Transition Tool

Implemented in `cwp_transition_tool_v2.html`:
- `parseHoldingsWithHaiku()` — AI parse + MM consolidation
- `applyHoldingsPreview()` — load into analysis
- `tryRenderValidation()` — four-way check + gate panel

File: `Model Portfolio Transition Tool/cwp_transition_tool_v2.html`
