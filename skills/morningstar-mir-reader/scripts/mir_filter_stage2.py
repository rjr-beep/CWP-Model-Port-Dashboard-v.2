import re
H = {"DFEM":"03203c8a","PIMIX":"054b6342","GCAL":"0c3d21ba","SAMHX":"33e2624f","WIGRX":"35d56998","MACMX":"3fa00ae8","SAMBX":"7636fd33","BINSX":"7dee1bf0","VKSIX":"823ba497","TLG":"852b71bf","APHYX":"8cdfa947","GSSC":"8ce37d17","VOO":"919a7087","DHLX":"9b0a53d7","JSOSX":"be94de03","DSCO":"e4057220","DFAI":"f481959e"}
for t,h in H.items():
    lines = open(f"{h}.txt", errors="ignore").read().split("\n")
    add = ["", "=== CALENDAR TABLE B (year header; rows below labeled Investment / Category / Index or Inv (NAV)) ==="]
    n = 0
    for i,l in enumerate(lines):
        years = re.findall(r"\b20(?:1[5-9]|2[0-6])\b", l)
        if len(set(years)) >= 6 and i < 700:
            add += lines[i:i+26]; n += 1
            if n >= 2: break
    with open(f"ex_{t}.txt","a") as f: f.write("\n".join(x.rstrip() for x in add if x.strip()))
    print(t, n, end="; ")
