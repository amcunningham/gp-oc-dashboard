"""A&E growth by area against GP appointment growth, Feb-Jun 2026 vs the same months of 2025, using
NHS England's ICB ('System Level Data') totals for all department types.

ICBs were reorganised in April 2026 (42 -> 36, including splits). Areas that stay comparable are built as
connected groups of 2025 and 2026 ICBs, using each practice's ICB in GPPS 2025 and 2026
(data/gpps_q15_practice.csv): 30 unchanged ICBs plus 3 merged areas = 33 areas.
A&E: data/ae_provider/ae_provider_{2025,2026}_MM.xls (booked + unbooked, by provider location).
GP appointments: data/ed_icb/gpad_daily_subicb.parquet, sub-ICB mapped to 2025 ICBs as in gp_ae_growth_icb.py.
Weighted least squares (weights: 2025 attendances), HC1 errors. Same-day share and per-head rates use 2025 list.
Run from research/:  python3 scripts/ed_icb_growth_2026.py   (needs xlrd)
"""
import json
import re

import pandas as pd
import statsmodels.formula.api as smf

MONTHS = ["02", "03", "04", "05", "06"]
D = "data/ed_icb"
src = open("scripts/ed_icb_system_type3.py").read()
ns = {}
exec(src[:src.index("files = sorted")], ns)
sysdata = ns["sysdata"]

# ---- comparable areas from practice ICB codes in 2025 and 2026
q = pd.read_csv("data/gpps_q15_practice.csv").dropna(subset=["icb_code_2025", "icb_code_2026"])
parent = {}
def find(a):
    parent.setdefault(a, a)
    while parent[a] != a:
        parent[a] = parent[parent[a]]
        a = parent[a]
    return a
for a, b in zip(q.icb_code_2025, "N:" + q.icb_code_2026):
    parent[find(a)] = find(b)
unit = {k: find(k) for k in list(parent)}
groups = {}
for k, u in unit.items():
    groups.setdefault(u, []).append(k)
area = {}
for members in groups.values():
    old = sorted(m for m in members if not m.startswith("N:"))
    new = sorted(m[2:] for m in members if m.startswith("N:"))
    name = old[0] if len(old) == 1 and new == old else "+".join(old)
    for m in old:
        area[("old", m)] = name
    for m in new:
        area[("new", m)] = name
merged = sorted({v for v in area.values() if "+" in v})
print(f"Areas: {len(set(area.values()))} (merged: {merged})")

def ae_area(y, m):
    x = sysdata(f"data/ae_provider/ae_provider_{y}_{m}.xls")
    era = "old" if (y == 2025 or m in ("01", "02", "03")) else "new"
    a = x.index.map(lambda c: area.get((era, c)))
    assert a.notna().all(), (y, m, list(x.index[a.isna()]))
    return x.groupby(a).sum()

ae = {y: sum(ae_area(y, m) for m in MONTHS) for y in (2025, 2026)}
ts = pd.read_csv("data/ae_timeseries/ae_monthly_england.csv", index_col=0, parse_dates=True)
for y in ae:
    chk = ts.loc[[f"{y}-{m}-01" for m in MONTHS], ["t1", "t3"]].sum()
    assert abs(ae[y].t1.sum() - chk.t1) < 1 and abs(ae[y].t3.sum() - chk.t3) < 1, (y, ae[y].sum(), chk)
t = pd.concat([ae[2025].add_suffix("_2025"), ae[2026].add_suffix("_2026")], axis=1)
for k in ["t1", "t3", "all"]:
    t[f"ae_{k}_growth"] = 100 * (t[f"{k}_2026"] / t[f"{k}_2025"] - 1)
    print(f"National growth {k} (these months): {100 * (t[f"{k}_2026"].sum() / t[f"{k}_2025"].sum() - 1):.1f}%")

# ---- GP appointments by area, same months
icbmap = pd.read_csv(f"{D}/icb_ed_access.csv")[["icb_code", "icb_ons", "list_size"]]
ons2q = dict(zip(icbmap.icb_ons, icbmap.icb_code))
sm = json.load(open(f"{D}/fingertips_icb_to_subicb.json"))
sn = {a["Code"]: a["Name"].strip() for a in json.load(open(f"{D}/fingertips_subicb_names.json"))}
ods2ons = {re.search(r"- (\w+)$", v).group(1): k for k, v in sn.items() if re.search(r"- (\w+)$", v)}
s2i = {s: i for i, ss in sm.items() for s in ss}
g = pd.read_parquet(f"{D}/gpad_daily_subicb.parquet")
g = g[g.date.dt.strftime("%m").isin(MONTHS) & g.date.dt.year.isin([2025, 2026])]
g["icbq"] = g.SUB_ICB_LOCATION_CODE.replace({"U2G6B": "D4U1Y"}).map(ods2ons).map(s2i).map(ons2q)
print("GP sub-ICBs unmapped:", sorted(g[g.icbq.isna()].SUB_ICB_LOCATION_CODE.unique()))
g["area"] = g.icbq.map(lambda c: area.get(("old", c)))
gp = g.groupby(["area", g.date.dt.year])[["all", "sameday"]].sum().unstack()
t["gp_all_growth"] = 100 * (gp[("all", 2026)] / gp[("all", 2025)] - 1)
t["gp_sameday_growth"] = 100 * (gp[("sameday", 2026)] / gp[("sameday", 2025)] - 1)
print(f"National GP growth (these months): all {100 * (gp[('all', 2026)].sum() / gp[('all', 2025)].sum() - 1):.1f}%, "
      f"same-day {100 * (gp[('sameday', 2026)].sum() / gp[('sameday', 2025)].sum() - 1):.1f}%")

t = t.dropna()
cols = ["ae_t1_growth", "ae_t3_growth", "ae_all_growth", "gp_all_growth", "gp_sameday_growth"]
print(t[cols].describe().loc[["mean", "min", "25%", "50%", "75%", "max"]].round(1).to_string())
rows = []
for k in ["t1", "t3", "all"]:
    yv = f"ae_{k}_growth"
    for x in ["gp_all_growth", "gp_sameday_growth"]:
        r = t[[yv, x]].corr().iloc[0, 1]
        f = smf.wls(f"{yv} ~ {x}", data=t, weights=t[f"{k}_2025"]).fit(cov_type="HC1")
        lo, hi = f.conf_int().loc[x]
        rows.append(dict(outcome=yv, measure=x, n=len(t), r=round(r, 2), slope=round(f.params[x], 2),
                         ci_lo=round(lo, 2), ci_hi=round(hi, 2), p=round(f.pvalues[x], 3)))
res = pd.DataFrame(rows)
print(res.to_string(index=False))
t.to_csv(f"{D}/area_growth_2026.csv")
res.to_csv(f"{D}/area_growth_2026_results.csv", index=False)
