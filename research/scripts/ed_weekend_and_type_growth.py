"""Two checks raised in discussion of the A&E analysis (Dec 2026).

1. Bank holiday weekends: Type 1 A&E (UKHSA EDSS sentinel, attendances per reporting ED) on the Friday,
   Saturday and Sunday before each Monday bank holiday, against expected (same method as ed_bank_holidays.py),
   compared with ordinary Fridays/Saturdays/Sundays (not within 4 days of a bank holiday or in Christmas weeks).
   Daily data are available only for some weeks, so few weekends are covered.
2. Growth by department type, September 2025 -> September 2026 (NHS England monthly A&E, provider CSV),
   and the department-type mix in ECDS 2025-26 (the source of the weekday/weekend figures).
Run from research/:  PYTHONPATH=scripts python scripts/ed_weekend_and_type_growth.py
"""
import numpy as np, pandas as pd
import ed_bank_holidays as B

ed = pd.read_csv(B.D + "ukhsa_edss_daily.csv", parse_dates=["date"]).set_index("date")
ed["rate"] = ed.total / ed.n_eds
e = pd.read_csv(B.D + "ed_hour_dow_2526.csv").groupby("day").total.sum().reindex(B.DOW)
idx = pd.Series((e / e.iloc[1:5].mean()).values, index=range(7))
s = ed.rate.loc["2025-04-01":"2026-06-30"]
clean = pd.Series(True, index=s.index)
clean[s.index.dayofweek >= 5] = False
clean[s.index.isin(B.BH) | s.index.isin(B.POST) | s.index.isin(B.XMAS)] = False
r = s / B.expected(s, idx, clean, ["2025-12-15", "2026-01-05"])

print("1. Type 1 A&E as % of expected, days around Monday bank holidays")
rows = []
for m in [d for d in B.BH if d.dayofweek == 0 and d.month != 12]:
    rows.append([m.date()] + [round(100 * r.get(m + pd.Timedelta(days=k), np.nan), 1) for k in (-3, -2, -1, 0, 1)])
print(pd.DataFrame(rows, columns=["BH Monday", "Fri", "Sat", "Sun", "Mon", "Tue"]).to_string(index=False))
bad = set(B.XMAS)
for m in B.BH:
    bad |= set(pd.date_range(m - pd.Timedelta(days=4), m + pd.Timedelta(days=4)))
for dow, name in [(4, "Fri"), (5, "Sat"), (6, "Sun")]:
    o = r[(r.index.dayofweek == dow) & (~r.index.isin(list(bad)))].dropna()
    print(f"ordinary {name}: median {100*o.median():.1f}, range {100*o.min():.1f}-{100*o.max():.1f}, n={len(o)}")

print("\n2. Monthly A&E by type, September 2025 vs 2026 (all providers)")
res = {}
for y in ("2025", "2026"):
    d = pd.read_csv(f"data/mackey/ae_{y}_09.csv")
    d = d[~d["Org Code"].astype(str).str.upper().str.contains("TOTAL")]
    c = lambda k: d[k].sum()
    res[y] = {"Type 1": c("A&E attendances Type 1"),
              "Type 1 incl booked": c("A&E attendances Type 1") + c("A&E attendances Booked Appointments Type 1"),
              "Type 2": c("A&E attendances Type 2"),
              "Type 3 (other)": c("A&E attendances Other A&E Department"),
              "All unbooked": c("A&E attendances Type 1") + c("A&E attendances Type 2") + c("A&E attendances Other A&E Department"),
              "All incl booked": sum(c(k) for k in d.columns if k.startswith("A&E attendances"))}
t = pd.DataFrame(res); t["change %"] = (100 * (t["2026"] / t["2025"] - 1)).round(1); t["abs"] = t["2026"] - t["2025"]
print(t.to_string())

print("\n3. ECDS 2025-26 department types (national report tables)")
x = pd.read_excel(B.D + "ecds_national_tables_2526.xlsx", "Attendance cat and dep type", header=None).dropna(how="all")
print(x[x[1].astype(str).eq("Department Type")].iloc[:5, 2:5].to_string(index=False))
