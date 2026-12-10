"""Extract Table 2 (daily total Type 1 ED attendances) and Table 3 (number of EDs)
from UKHSA ED syndromic surveillance weekly bulletin PDFs.
Usage: python extract_ukhsa_edss.py OUT.csv PDF [PDF ...]"""
import re, sys
import pandas as pd
import pdfplumber

rows = []
for f in sys.argv[2:]:
    with pdfplumber.open(f) as p:
        for pg in p.pages[3:9]:
            t = pg.extract_text() or ""
            hits = re.findall(r"(\d{2} \w+ 202\d) ([\d,]+) ([\d,]+)", t)
            if "Total attendances" in t and hits:
                n = re.search(r"Total (\d+)\s", t)
                for d, tot, dx in hits:
                    rows.append({"date": pd.to_datetime(d, format="%d %B %Y").date(),
                                 "total": int(tot.replace(",", "")), "dx_included": int(dx.replace(",", "")),
                                 "n_eds": int(n.group(1)) if n else None})
                break
df = pd.DataFrame(rows).drop_duplicates("date").sort_values("date")
df.to_csv(sys.argv[1], index=False)
print(df.to_string(index=False))
