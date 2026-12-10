"""Extract daily NHS 111 triaged calls (Table 2) and completed NHS 111 online assessments (Table 3) from UKHSA
remote health advice syndromic surveillance weekly bulletins. Where a date is in two bulletins the later is kept.
Usage: python extract_ukhsa_111.py OUT.csv PDF [PDF ...]"""
import re, sys
import pandas as pd
import pdfplumber

rows = []
for f in sys.argv[2:]:
    with pdfplumber.open(f) as p:
        m = re.search(r"Data reported to: (?:\w+day )?(\d{1,2} \w+ 202\d)", p.pages[1].extract_text() or "")
        rep = pd.to_datetime(m.group(1), format="%d %B %Y").date() if m else None
        for pg in p.pages[3:14]:
            t = pg.extract_text() or ""
            for key, col in [("Number of triaged calls", "nhs111_calls"), ("Number of completed assessments", "nhs111_online")]:
                if key in t:
                    for d, n in re.findall(r"(\d{1,2} \w+ 202\d) ([\d,]+)", t[t.find(key):]):
                        rows.append({"date": pd.to_datetime(d, format="%d %B %Y").date(), "series": col,
                                     "n": int(n.replace(",", "")), "reported_to": rep})
df = (pd.DataFrame(rows).sort_values(["series", "date", "reported_to"])
      .drop_duplicates(["series", "date"], keep="last")
      .pivot(index="date", columns="series", values="n"))
df.to_csv(sys.argv[1])
print(df.to_string())
