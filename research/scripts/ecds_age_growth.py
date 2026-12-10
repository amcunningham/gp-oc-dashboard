"""Which age groups account for the Sept 2026 rise in Type 1/2 attendances?

ECDS supplementary (Sept 2025) and ECDS Activity (Sept 2026), England, Type 1 & 2, age shares.
Both files are based on providers meeting ECDS completeness thresholds, and the cohort differs
between months, so counts are not compared directly. Age shares are applied to the like-for-like
MSitAE Type 1 growth (incl. booked, +6.0%: scripts/gp_ae_growth_icb.py) to give implied growth by age.
Admitted counts are not used: the 2026 file reports 17% fewer admitted Type 1&2 attendances than
2025 while MSitAE emergency admissions via Type 1 were flat, so the definition or cohort differs.
Chief complaint groups were redefined in 2026 (Injury and Musculoskeletal split, Drug and Alcohol
added; 23-26% unknown), so they are not compared.
"""
import pandas as pd

BANDS = ["0 - 4 years", "5 - 14 years", "15 - 24 years", "25 - 44 years", "45 - 64 years",
         "65 - 79 years", "80+ years"]
TOTAL_GROWTH = 6.0

def shares(f, sheet, hdr, eng):
    d = pd.read_excel(f, sheet, header=None)
    cols = d.iloc[hdr + 1]
    first = cols.tolist().index(BANDS[0])
    v = d.iloc[eng, first:first + len(BANDS)].astype(float)
    v.index = BANDS
    return v

s25 = shares("data/mackey/ecds_supplementary_2025_09.xlsx", "Age - T1", 14, 16)
s26 = shares("data/mackey/ecds_activity_2026_09.xlsx", "Age T1", 13, 15)
out = pd.DataFrame({"share_2025_pct": s25 * 100, "share_2026_pct": s26 * 100})
out["implied_growth_pct"] = (s26 / s25 * (1 + TOTAL_GROWTH / 100) - 1) * 100
out["share_of_rise_pct"] = (s26 * (1 + TOTAL_GROWTH / 100) - s25) / (TOTAL_GROWTH / 100) * 100
print(out.round(1).to_string())
out.round(2).to_csv("data/mackey/ecds_age_growth.csv")
