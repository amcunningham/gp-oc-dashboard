"""Between ICBs: did A&E grow more, Sept 2025 -> Sept 2026, where GP appointments grew more?

Tests the claim (Sir Jim Mackey, PAC, autumn 2026) that the ~6% rise in A&E attendances
in Sept 2026 is related to better access to primary care.

Inputs (research/data/):
  mackey/ae_2025_09.csv, mackey/ae_2026_09.csv   NHS England Monthly A&E, provider CSV
  ed_icb/gpad_daily_subicb.parquet                GPAD daily appointments by sub-ICB
  ed_icb/fingertips_icb_to_acute_trust.json (+ MANUAL in ed_icb_access.py)  trust -> ICB
Only providers reporting Type 1 attendances in both years are kept, so a trust merger or a
new reporting organisation does not count as growth. Outcome is assigned to the ICB the
trust sits in, not the patients' ICB.
Run from research/:  python scripts/gp_ae_growth_icb.py
"""
import json
import os
import sys

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

sys.path.insert(0, "scripts")
from ed_icb_access import MANUAL, T1, D  # noqa: E402

m = json.load(open(f"{D}/fingertips_icb_to_acute_trust.json"))
for k, v in MANUAL.items():
    m[k] = sorted(set(m.get(k, [])) | set(v))
t2i = {t: i for i, ts in m.items() for t in ts}

ae = {}
for y in (2025, 2026):
    f = f"data/mackey/ae_{y}_09.csv"
    if not os.path.exists(f):
        sys.exit(f"missing {f}")
    a = pd.read_csv(f)
    a = a[a["Org Code"] != "TOTAL"].groupby("Org Code")[T1].sum()
    ae[y] = a[a > 0]
both = ae[2025].index.intersection(ae[2026].index)
print(f"Type 1 providers: 2025 {len(ae[2025])}, 2026 {len(ae[2026])}, both {len(both)}")
print("Only in one year:", sorted(set(ae[2025].index) ^ set(ae[2026].index)))
t = pd.DataFrame({"t1_2025": ae[2025][both], "t1_2026": ae[2026][both]})
print(f"Like-for-like national Type 1 growth: {(t.t1_2026.sum() / t.t1_2025.sum() - 1) * 100:.1f}%")
t["icb"] = t.index.map(t2i)
print("Unmapped Type 1 providers:", list(t.index[t.icb.isna()]))
icb = t.dropna(subset=["icb"]).groupby("icb")[["t1_2025", "t1_2026"]].sum()
icb["ae_growth"] = (icb.t1_2026 / icb.t1_2025 - 1) * 100

# GPAD carries April 2026 ICB codes; map sub-ICBs to the 42 pre-2026 ICBs used for A&E
# (as in ed_icb_dow.py). U2G6B (2026 code) is the former Frimley sub-ICB D4U1Y.
import re  # noqa: E402
sm = json.load(open(f"{D}/fingertips_icb_to_subicb.json"))
sn = {a["Code"]: a["Name"].strip() for a in json.load(open(f"{D}/fingertips_subicb_names.json"))}
ods2ons = {re.search(r"- (\w+)$", v).group(1): k for k, v in sn.items() if re.search(r"- (\w+)$", v)}
s2i = {s: i for i, ss in sm.items() for s in ss}
g = pd.read_parquet(f"{D}/gpad_daily_subicb.parquet")
g = g[g.date.dt.month == 9]
g["year"] = g.date.dt.year
g["icb"] = g.SUB_ICB_LOCATION_CODE.replace({"U2G6B": "D4U1Y"}).map(ods2ons).map(s2i)
print("GP sub-ICBs unmapped:", sorted(g[g.icb.isna()].SUB_ICB_LOCATION_CODE.unique()))
gp = g.groupby(["icb", "year"])[["all", "sameday", "gp_sameday"]].sum().unstack("year")
for c in ["all", "sameday", "gp_sameday"]:
    icb[f"gp_{c}_growth"] = (gp[(c, 2026)] / gp[(c, 2025)] - 1) * 100
icb["gp_all_2025"] = gp[("all", 2025)]
icb = icb.dropna()

rows = []
for x in ["gp_all_growth", "gp_sameday_growth", "gp_gp_sameday_growth"]:
    r = icb[["ae_growth", x]].corr().iloc[0, 1]
    fit = smf.wls(f"ae_growth ~ {x}", data=icb, weights=icb.t1_2025).fit(cov_type="HC1")
    lo, hi = fit.conf_int().loc[x]
    rows.append({"measure": x, "n": len(icb), "r": round(r, 2),
                 "slope_pp_per_pp": round(fit.params[x], 2), "ci_lo": round(lo, 2),
                 "ci_hi": round(hi, 2), "p": round(fit.pvalues[x], 3)})
res = pd.DataFrame(rows)
print(icb[["ae_growth", "gp_all_growth", "gp_sameday_growth"]].describe().round(1).to_string())
print(res.to_string(index=False))
icb.to_csv("data/mackey/icb_gp_ae_growth.csv")
res.to_csv("data/mackey/icb_gp_ae_growth_results.csv", index=False)
