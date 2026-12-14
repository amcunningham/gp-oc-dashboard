"""NHS England Monthly A&E Time Series (England, provider basis, booked + unbooked): attendances by department
type and emergency admissions, year-on-year change by month, 2025-2026, and calendar/financial-year totals.

Input: data/ae_timeseries/Monthly-AE-Time-Series-November-2026.xls ('Activity' sheet), published 10 Dec 2026.
Type 3 here = "Type 3 Departments - Other A&E/Minor Injury Unit" (includes UTCs, MIUs, walk-in centres).
Run from research/:  python3 scripts/ae_timeseries_by_type.py   (needs xlrd)
"""
import pandas as pd

d = pd.read_excel("data/ae_timeseries/Monthly-AE-Time-Series-November-2026.xls", "Activity", header=None)
d = d.iloc[14:, 1:12]
d.columns = ["month", "t1", "t2", "t3", "all", "adm_t1", "adm_t2", "adm_t34", "adm_ae", "adm_other", "adm_all"]
d = d.dropna(subset=["month"]).set_index(pd.to_datetime(d.month)).drop(columns="month").astype(float)
d.to_csv("data/ae_timeseries/ae_monthly_england.csv")

cols = ["t1", "t3", "all", "adm_all"]
yoy = (100 * (d[cols] / d[cols].shift(12) - 1)).round(1)
share = (100 * d.t3 / d["all"]).round(1).rename("t3_share")
t = pd.concat([yoy.add_suffix("_yoy%"), share, (d.t1 - d.t1.shift(12)).rename("t1_abs"),
               (d.t3 - d.t3.shift(12)).rename("t3_abs")], axis=1).loc["2025-01":]
pd.set_option("display.width", 200)
print("Year-on-year change by month (%), Type 3 share of all attendances, absolute change:")
print(t.to_string(float_format=lambda v: f"{v:,.1f}"))

print("\nTwelve-month and period totals (change on the same period a year earlier):")
def per(a, b):
    s = d.loc[a:b, cols].sum()
    p = d.loc[pd.Timestamp(a) - pd.DateOffset(years=1):pd.Timestamp(b) - pd.DateOffset(years=1), cols].sum()
    return (100 * (s / p - 1)).round(1)
for a, b, lab in [("2024-04", "2025-03", "FY 2024/25"), ("2025-04", "2026-03", "FY 2025/26"),
                  ("2026-01", "2026-11", "Jan-Nov 2026"), ("2026-04", "2026-11", "Apr-Nov 2026"),
                  ("2025-12", "2026-11", "12 months to Nov 2026")]:
    print(f"{lab:22s}", per(a, b).to_dict())
