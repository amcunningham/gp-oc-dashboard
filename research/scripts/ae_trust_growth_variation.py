"""How much does A&E growth vary between trusts, and from month to month in the same trust?

Type 1 attendances (booked + unbooked) by provider, same month 2026 vs 2025, for providers with Type 1 activity
in both months (mergers mapped as in gp_ae_growth_icb.py). Months: February-June (data/ae_provider/*.xls,
'Provider Level Data') and September (data/mackey/ae_YYYY_09.csv).
Also: national age pattern by month, ECDS 2025/26 (data/ed_icb/ecds_national_tables_2526.xlsx).
Run from research/:  python3 scripts/ae_trust_growth_variation.py   (needs xlrd)
"""
import numpy as np
import pandas as pd

MERGERS = {"RVJ": "RA7"}


def prov_xls(f):
    d = pd.read_excel(f, "Provider Level Data", header=None)
    h = d.index[d.apply(lambda r: r.astype(str).eq("Code").any(), axis=1)][0]
    cols = d.iloc[h].tolist()
    x = d.iloc[h + 1:].copy()
    x.columns = [f"{c}_{i}" for i, c in enumerate(cols)]
    code = [c for c in x.columns if c.startswith("Code")][0]
    t1 = [c for c in x.columns if c.startswith("Type 1 Departments")][0]  # first = attendances
    x = x[x[code].astype(str).str.match(r"^[A-Z0-9]{3,5}$")]
    return x.set_index(code)[t1].astype(float).rename("t1")


def prov_csv(f):
    a = pd.read_csv(f)
    a = a[a["Org Code"] != "TOTAL"]
    v = a["A&E attendances Type 1"] + a["A&E attendances Booked Appointments Type 1"]
    return v.groupby(a["Org Code"]).sum().rename("t1")


ts = pd.read_csv("data/ae_timeseries/ae_monthly_england.csv", index_col=0, parse_dates=True)
g = {}
for m in ["02", "03", "04", "05", "06", "09"]:
    if m == "09":
        a, b = prov_csv("data/mackey/ae_2025_09.csv"), prov_csv("data/mackey/ae_2026_09.csv")
    else:
        a, b = prov_xls(f"data/ae_provider/ae_provider_2025_{m}.xls"), prov_xls(f"data/ae_provider/ae_provider_2026_{m}.xls")
    for s in (a, b):
        assert abs(s.sum() - ts.loc[f"{2025 if s is a else 2026}-{m}-01", "t1"]) < 2, (m, s.sum())
    a = a.groupby(a.index.map(lambda c: MERGERS.get(c, c))).sum()
    b = b.groupby(b.index.map(lambda c: MERGERS.get(c, c))).sum()
    keep = a.index[a > 500].intersection(b.index[b > 500])
    g[m] = 100 * (b[keep] / a[keep] - 1)
    nat = 100 * (b[keep].sum() / a[keep].sum() - 1)
    q = g[m].quantile([0.1, 0.25, 0.5, 0.75, 0.9])
    print(f"Month {m}: trusts {len(keep)}, like-for-like national {nat:+.1f}%; trust growth p10 {q[0.1]:+.1f}, "
          f"p25 {q[0.25]:+.1f}, median {q[0.5]:+.1f}, p75 {q[0.75]:+.1f}, p90 {q[0.9]:+.1f}; "
          f"share of trusts above +5%: {100 * (g[m] > 5).mean():.0f}%, below 0: {100 * (g[m] < 0).mean():.0f}%")
G = pd.DataFrame(g)
print("\nCorrelation of trust growth between months (same trusts):")
print(G.corr().round(2).to_string())
G.to_csv("data/mackey/trust_t1_growth_by_month.csv")
