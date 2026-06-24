---
name: model-transition-analysis
description: >
  Run a CWP portfolio tolerance band and tax lot transition analysis. Always use this skill whenever
  a user uploads Schwab CSV files (holdings or cost basis), asks to compare a portfolio to a model,
  identifies band breaches, computes rebalance trades, or analyzes tax scenarios. Also triggers on:
  "run the analysis", "compare to the model", "what's out of band", "tax scenarios",
  "model transition", "upload holdings CSV", "upload cost basis", "reconcile holdings",
  or any upload of a Schwab CSV alongside a question about rebalancing or model alignment.
  Always use this skill — do not attempt ad hoc without it.
---

# Model Transition Analysis

A step-by-step recipe for CWP portfolio transition analysis. Follow the steps in order.

---

## PREFERRED WORKFLOW — Dual CSV Upload (Recommended, Zero Manual Entry)

The tool at `cwp_transition_tool_v2.html` supports a two-CSV workflow that eliminates manual data
entry and adds a share-count reconciliation check before running analysis.

### Step A — Upload the Schwab Holdings CSV (Positions File)

The Holdings CSV contains: Symbol, Description, Quantity, Price, Market Value.

In the tool, use the "Upload Schwab CSV" tab in the Holdings panel.
Claude AI (Haiku) parses the file and extracts ticker, description, shares, price, marketValue
for each position. Private alternatives are excluded automatically.

If parsing directly (outside the HTML tool):

  import pandas as pd, re

  def is_private(sym, desc=''):
      PRIVATE_SYMS = {'04020E404'}
      PRIVATE_KW = ['ares', 'bain', 'private credit', 'private equity', 'alternative investment']
      MM_TICKERS = {'SNSXX', 'SNVXX', 'SWVXX'}
      if not sym or sym == 'nan': return True
      s = str(sym).upper()
      if s in PRIVATE_SYMS or s in MM_TICKERS: return True
      if re.match(r'^[0-9][0-9A-Z]{8}$', s): return True
      d = str(desc or '').lower()
      return any(kw in d for kw in PRIVATE_KW)

  lines = open(path).read().splitlines()
  start = next(i for i, l in enumerate(lines) if 'Symbol' in l and 'Market Value' in l)
  df = pd.read_csv(path, skiprows=start)
  df.columns = df.columns.str.strip()
  holdings = []
  for _, row in df.iterrows():
      sym = str(row.get('Symbol','')).strip()
      if not sym or sym in ('Symbol','Total',''): continue
      desc = str(row.get('Description','')).strip()
      if is_private(sym, desc): continue
      mv = float(str(row.get('Market Value',0)).replace('$','').replace(',','') or 0)
      qty = float(str(row.get('Quantity',0)).replace(',','') or 0)
      price = float(str(row.get('Price',0)).replace('$','').replace(',','') or 0)
      if mv > 0:
          holdings.append({'ticker':sym,'description':desc,'shares':qty,'price':price,'marketValue':mv})


### Step B — Upload the Schwab Cost Basis CSV (Lots File, Tax Accounts Only)

The Cost Basis CSV is SEPARATE from the Holdings CSV. It contains individual lot rows
with acquisition dates, quantities, and cost per share. Market values come from Holdings CSV.

In the tool: enable Tax Lot Analysis, use the "Upload Cost Basis CSV" tab.

Skip rows where Acquired/Opened is blank, 'Hide Lots', 'Various', or contains ' - '
(these are position summary rows, not individual lots).

Column meanings:
- Acquired/Opened: lot purchase date
- Quantity: shares in this lot
- Cost per Share: cost basis per share (note: may have leading space in column name)
- Holding Period: "Long Term" or "NNN days" (>=366 = LT)

Key parsing rule for term classification:
  term = 'LT' if 'Long Term' in hp else 'ST'
  if re.search(r'(\d+)', hp):
      term = 'LT' if int(re.search(r'(\d+)', hp).group(1)) >= 366 else 'ST'


### Step C — Reconciliation Check (Required Before Analysis)

Before band analysis, verify share counts match between the two files.
Mismatches indicate different export dates, different accounts, or missing lots.

  hdg_shares = {r['ticker']: r['shares'] for r in holdings}
  lot_shares = {}
  for l in lots:
      lot_shares[l['ticker']] = lot_shares.get(l['ticker'], 0) + l['qty']

  for ticker in sorted(set(hdg_shares) | set(lot_shares)):
      hs = hdg_shares.get(ticker)
      ls = lot_shares.get(ticker)
      if hs and ls:
          delta = abs(hs - ls)
          pct = delta / hs if hs else 1
          if delta >= 2 and pct >= 0.005:
              print(f'{ticker}: MISMATCH {hs:.4f} vs {ls:.4f} — do not proceed')

Do NOT proceed if there are large share mismatches (>2 shares or >0.5%).
Get both CSVs from the same account and the same export date.

---

## STEP 1 — Establish Denominator

1. Note exclusions from the user (ARES, Bain, BRK/B, KO, private alternatives, CUSIPs)
2. Note equivalences (FXAIX/IVV/FSKAX/FCNTX -> VOO; KG -> VKSIX)
3. Note account type: taxable vs IRA/SEP IRA (IRA = skip Steps 4-6)
4. Denominator = sum of all public position MVs after exclusions
5. Weight = position MV / denominator x 100

State in output: ($X,XXX,XXX denominator, [exclusions])

---

## STEP 2 — Tolerance Table

Sort: breaches by gap magnitude -> in-tolerance -> exits -> off-model -> cash.

| Ticker | Current $ | Current % | Target % | Low | High | Status |

Status rules (in order):
1. Exit: model target 0%, position has balance
2. Off-model: no model target
3. +X.XX% ABOVE: current > High
4. -X.XX% BELOW: current < Low
5. In Band: within tolerance
6. No Band: cash/MM

---

## STEP 3 — Rebalance Trades

| Action | Ticker | $ Amount | Note |

SELL if current MV > target MV (= target% x denominator)
BUY if current MV < target MV
De minimis (<$500): include, flag optional
Verify: sum(sells) + deployable cash ~= sum(buys)

---

## STEP 4 — Timing Flags (taxable only)

Scan sell positions for lots 340-365 days old:
- Gain lot: wait to sell (saves ST/LT rate differential)
- Loss lot: consider selling now (ST losses worth more)

---

## STEP 5 — Tax Lot Scenarios (taxable only)

For each sell position, compute under three methods.
Skip if: one lot, all lots same term/cost, MV sold < $500.

A — FIFO: Oldest lots first.
B — Highest Cost Basis: All lots, highest cost first. Minimizes gain/dollar.
C — LT High Cost: LT lots only, highest cost first. Preserves LT treatment.

---

## STEP 6 — Combined Tax Impact

| Scenario | LT Net | ST Net | Net Taxable | Est. Tax |

Cross-net LT and ST. If net LT is a loss, apply against net ST first.
Tax = (net LT x 20%) + (net ST x 37%).
Name the winning scenario and explain why.

---

## STEP 7 — IRA / Retirement Accounts

Replace Steps 4-6 with:
[Account type] — zero capital gains tax on rebalancing. All trades execute freely.

---

## Private Alternative Exclusion Rules

Exclude from band analysis denominator:
- CUSIP-format symbols: regex /^[0-9][0-9A-Z]{8}$/
- Explicit: 04020E404 (Ares Capital)
- Keywords in description: ares, bain, private credit, private equity, alternative investment
- Money market sweep: SNSXX, SNVXX, SWVXX

---

## CWP Model Bands Quick Reference

Position | Model 1          | Model 2 (CA Muni)  | Model 3 (JSOSX)
---------|------------------|--------------------|----------------
Cash/MM  | 1%               | 1%                 | 1%
VOO      | 41% [39-43.1]    | 44% [41.8-46.2]    | 32% [30.4-33.6]
DHLX     | 10% [8-12]       | 7% [5.6-8.4]       | 12% [9.6-14.4]
TLG      | 10% [8-12]       | 7% [5.6-8.4]       | 12% [9.6-14.4]
VKSIX    | 7% [5.6-8.4]     | 5% [4-6]           | 5% [4-6]
WIGRX    | 5% [4-6]         | 4% [3.2-4.8]       | 5% [4-6]
BINSX    | 8% [6.4-9.6]     | 7% [5.6-8.4]       | 8% [6.4-9.6]
DFAI     | 6% [4.8-7.2]     | 5% [4-6]           | 6% [4.8-7.2]
APHYX    | 6% [4.8-7.2]     | 5% [4-6]           | 6% [4.8-7.2]
DFEM     | 6% [4.8-7.2]     | 5% [4-6]           | 4% [3.2-4.8]
GCAL     | —                | 7% [5.6-8.4]       | —
MACMX    | —                | 3% [2.4-3.6]       | —
JSOSX    | —                | —                  | 9% [7.2-10.8]
DSCO     | —                | —                  | 0% EXIT
PIMIX    | —                | —                  | 0% EXIT
SAMBX    | —                | —                  | OFF-MODEL
SAMHX    | —                | —                  | OFF-MODEL

Common equivalences:
- FXAIX, IVV, FSKAX (Morningstar Large Blend), FCNTX (Large Growth) -> VOO
- KG (Kestrel Group Ltd) -> VKSIX if instructed
- SNVXX, SWVXX, SNSXX -> money market / cash equivalent
