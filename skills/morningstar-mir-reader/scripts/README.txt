mir_filter_stage1.py — header/risk/trailing/volatility excerpts (edit TICK map: md5-prefix -> ticker)
mir_filter_stage2.py — appends calendar-year table blocks (>=6 distinct year tokens, 26-line window)
mir_merge.py — deterministic numeric re-parse + validation + correlation computation + merge into cwp-funddata.json
Run stage1 then stage2 then agents then merge.
