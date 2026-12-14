"""GP Patient Survey, England: people who said they went to A&E (or an urgent treatment centre) after not
getting an appointment / not getting help from their practice, 2018-2026, as a share of everyone who tried.

The question changed twice, so the series has three parts that are not directly comparable:

  2018-2020  "What did you do when you did not take the appointment you were offered?"
             Asked of people who were offered an appointment and did not take it.
             Denominator: everyone who tried to make an appointment (Q17 weighted base).
  2021-2023  "What did you do when you did not get an appointment?"
             Asked of people not offered an appointment or who did not take the one offered.
             Denominator: everyone who tried = Q16 weighted base (excludes 'not offered') + not offered,
             where not offered = Q18 base - Q16 'No, and I did not take an appointment'.
  2024-2026  "What did you do when you couldn't contact your GP practice or didn't know what the next step
             would be?" Asked of phone dropouts (Q11), and Q12 'No' / told to contact again / couldn't contact.
             Denominator: everyone who contacted = Q12 respondents (all answers) + Q11 dropouts.
             A&E and urgent treatment centre are separate answers from 2024.

Sources (data/gpps_national/, gp-patient.co.uk):
  2018-2020: GPPS 2020 National Results and Trends (PDF), Q17 and Q19 (values typed below; checked against the
             PDF text when pdftotext is available).
  2021-2023: GPPS 2023 National Results and Trends (xlsx), Q16 and Q18.
  2024:      GPPS 2024 National Results (xlsx), Q11, Q12 and Q15.
  2025-2026: sums of the practice-level weighted counts in data/gpps_q15_practice.csv.
Weighted counts throughout. Run from research/:  python3 scripts/gpps_ae_after_fail_series.py
"""
import os
import shutil
import subprocess

import pandas as pd

N = "data/gpps_national/"
rows = []

# ---------------------------------------------------------------- 2018-2020 (PDF)
P2020 = {  # year: (tried Q17 weighted base, Q19 weighted base, % went to A&E, % called NHS helpline)
    2018: (704845, 39034, 11.1, 7.2),
    2019: (714393, 41756, 11.8, 7.7),
    2020: (679476, 42231, 12.5, 8.0),
}
if shutil.which("pdftotext"):
    txt = subprocess.run(["pdftotext", "-layout", N + "GPPS_2020_National_Results_and_Trends_PUBLIC.pdf", "-"],
                         capture_output=True, text=True).stdout
    assert "Went to A&E                                    11.1%        11.8%       12.5%" in txt, "PDF A&E row differs"
    assert "704,845   714,393     679,476" in txt and "39,034       41,756      42,231" in txt, "PDF bases differ"
for y, (tried, base, ae, nhs111) in P2020.items():
    rows.append(dict(year=y, version="A: declined an offered appointment", asked=base, denominator=tried,
                     ae=ae / 100 * base, utc=None, nhs111=nhs111 / 100 * base))

# ---------------------------------------------------------------- 2021-2023 (xlsx)
d = pd.read_excel(N + "GPPS_2023_National_Results_and_Trends_PUBLIC.xlsx", "GPPS 2023", header=None)
col0 = d[1].astype(str) if d.shape[1] > 1 else d[0].astype(str)


def block(title):
    i = d.index[d.apply(lambda r: r.astype(str).str.startswith(title).any(), axis=1)][0]
    out = {}
    for j in range(i + 1, i + 25):
        r = [v for v in d.iloc[j].tolist() if str(v) != "nan"]
        if not r:
            continue
        if str(r[0]).startswith("Q") and j > i + 2:
            break
        out[str(r[0]).strip()] = r[1:]
    return out


q16 = block("Q16. Were you satisfied with the appointment")
q18 = block("Q18. What did you do when you did not get an appointment")
for k, y in enumerate((2021, 2022, 2023)):
    q16_base = float(q16["Weighted base"][k])
    declined = float(q16["No, and I did not take an appointment"][k]) * q16_base
    q18_base = float(q18["Weighted base"][k])
    tried = q16_base + (q18_base - declined)
    rows.append(dict(year=y, version="B: not offered or declined an appointment", asked=q18_base, denominator=tried,
                     ae=float(q18["Went to A&E"][k]) * q18_base, utc=None,
                     nhs111=float(q18["Called an NHS helpline, such as NHS 111"][k]) * q18_base))

# ---------------------------------------------------------------- 2024 (xlsx)
d4 = pd.read_excel(N + "GPPS_2024_National_Results_PUBLIC.xlsx", "GPPS 2024", header=None)


def q24(prefix):
    """Rows of one 2024 question block: label -> last value (weighted responses)."""
    i = d4.index[d4.apply(lambda r: r.astype(str).str.startswith(prefix).any(), axis=1)][0]
    out = {}
    for j in range(i + 1, i + 25):
        r = [v for v in d4.iloc[j].tolist() if str(v) != "nan"]
        if r and str(r[0]).startswith("Q") and j > i + 1:
            break
        if len(r) >= 2 and isinstance(r[-1], (int, float)):
            out[str(r[0]).strip()] = float(r[-1])
    return out


q11, q12b, q15b = q24("Q11. What happened"), q24("Q12. Once you had contacted"), q24("Q15. What did you do")
q12 = sum(q12b[t] for t in ["Yes", "No", "I was told to contact my practice again another day, as they couldn't help that day",
                           "I couldn't contact my practice"])
drop = q11["My call was held in a queue but I didn't wait for anybody to answer"] + q11["My call wasn't answered at all"]
get15 = q15b.__getitem__
rows.append(dict(year=2024, version="C: couldn't contact / didn't know next step", asked=get15("Weighted base"),
                 denominator=q12 + drop, ae=get15("I went to A&E"), utc=get15("I went to an urgent treatment centre"),
                 nhs111=get15("I phoned NHS 111")))

# ---------------------------------------------------------------- 2025-2026 (practice sums)
q = pd.read_csv("data/gpps_q15_practice.csv")
for y in (2025, 2026):
    s = lambda c: q[f"{c}_{y}"].sum()
    contacted = sum(s(f"q12_{k}") for k in range(1, 5)) + s("q11_4") + s("q11_5")
    rows.append(dict(year=y, version="C: couldn't contact / didn't know next step", asked=s("q15_basefullw"),
                     denominator=contacted, ae=s("q15_8") / s("q15_baseevalw") * s("q15_basefullw"),
                     utc=s("q15_9") / s("q15_baseevalw") * s("q15_basefullw"),
                     nhs111=s("q15_5") / s("q15_baseevalw") * s("q15_basefullw")))

t = pd.DataFrame(rows)
t["asked_pct"] = 100 * t.asked / t.denominator
for c in ["ae", "utc", "nhs111"]:
    t[f"{c}_pct_of_asked"] = 100 * t[c] / t.asked
    t[f"{c}_pct_of_all"] = 100 * t[c] / t.denominator
out = t[["year", "version", "denominator", "asked_pct", "ae_pct_of_asked", "ae_pct_of_all", "utc_pct_of_all",
         "nhs111_pct_of_all"]].round(2)
out.to_csv("data/gpps_ae_after_fail_series.csv", index=False)
pd.set_option("display.width", 200)
print(out.to_string(index=False))
