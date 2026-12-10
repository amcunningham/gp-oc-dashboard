"""Extract Table 2 (daily total GP out-of-hours contacts, sentinel system) from UKHSA GP out-of-hours
syndromic surveillance weekly bulletin PDFs. Usage: python extract_ukhsa_gpooh.py OUT.csv PDF [PDF ...]"""
import re, sys
import pandas as pd
import pdfplumber

rows = []
for f in sys.argv[2:]:
    with pdfplumber.open(f) as p:
        m = re.search(r"Data reported to: (\d{1,2} \w+ 202\d)", p.pages[1].extract_text() or "")
        rep = pd.to_datetime(m.group(1), format="%d %B %Y").date() if m else None
        for pg in p.pages[3:10]:
            t = pg.extract_text() or ""
            if "Number of contacts" in t:
                for d, n in re.findall(r"(\d{1,2} \w+ 202\d) ([\d,]+)", t):
                    rows.append({"date": pd.to_datetime(d, format="%d %B %Y").date(), "ooh": int(n.replace(",", "")), "reported_to": rep})
                break
# a date in two bulletins: keep the later (revised) value
df = pd.DataFrame(rows).sort_values(["date", "reported_to"]).drop_duplicates("date", keep="last")
df.to_csv(sys.argv[1], index=False)
print(df.to_string(index=False))
