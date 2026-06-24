Haiku agent prompt template (one agent per <=6 tickers, run in parallel):

You are a data extraction worker. For each ticker in [LIST]: run shell command `cat <EXDIR>/ex_<TICKER>.txt` (mcp__workspace__bash tool), parse the Morningstar report excerpt, build JSON.
Schema per ticker (null for — / missing; floats, no % signs):
{"name":str,"medalist":str|null,"stars":int|null,"cat":str,"expRatio":f,"yld12":f|null,"inception":str|null,
 "calRet":{"2016":f..."2025":f,"ytd":f},"calRetCat":{},"calRetIdx":{}}
Notes: Medalist glyph: Œ=Gold, „=Silver, ´=Bronze, ˇ=Neutral, ¨=Negative, other→null. Stars = count of Q chars; — → null.
Calendar tables: header row with years 2016..2025+YTD; rows labeled "Investment"/"Inv (NAV)" → calRet, "Category" → calRetCat, "Index" → calRetIdx; include only years with numbers.
inception = date after "Earliest Available as of". yld12 = "12-Month Yield" in header.
Write combined JSON to <EXDIR>/out_<X>.json via bash heredoc; verify with python3 json.load; reply one line: tickers written + unfindable fields.

(Trailing returns / risk measures / capture / drawdown are NOT the agent's job — mir_merge.py parses those deterministically.)
