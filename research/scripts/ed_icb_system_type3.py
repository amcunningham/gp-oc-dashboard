"""ICB A&E attendance rates by department type from NHS England's own system (ICB) totals, Feb-Jun 2025,
against GP Patient Survey 2025 access measures. Replaces the partly mapped Type 3 rates (74% of Type 3
assignable from provider codes) used in ed_icb_access.py and gpps_q15.py.

Inputs:
  data/ae_provider/ae_provider_2025_0[2-6].xls   NHS England monthly A&E by provider, 'System Level Data' sheet
      (booked + unbooked; totals match the Monthly A&E Time Series exactly; all Type 3 assigned to an ICB)
  data/ed_icb/icb_ed_access.csv                  ICB list size, GPPS and covariates (from ed_icb_access.py)
  data/gpps_q15_practice.csv                     GPPS Q15 weighted counts by practice
Rates: attendances per 1,000 registered patients per month. Adjusted models: IMD, % 65+, rural (standardised
outcome and measure, HC1 errors), as in ed_icb_access.py.
Run from research/:  python3 scripts/ed_icb_system_type3.py   (needs xlrd)
"""
import glob

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats

A = "A&E attendances|"
T = {"t1": A + "Type 1 Departments - Major A&E", "t2": A + "Type 2 Departments - Single Specialty",
     "t3": A + "Type 3 Departments - Other A&E/Minor Injury Unit", "all": A + "Total attendances"}


def sysdata(f):
    d = pd.read_excel(f, "System Level Data", header=None)
    h = d.index[d.apply(lambda r: r.astype(str).eq("Code").any(), axis=1)][0]
    top = d.iloc[h - 1].ffill().tolist()
    x = d.iloc[h + 1:].copy()
    x.columns = [f"{t}|{c}" if str(c) != "nan" else str(c) for t, c in zip(top, d.iloc[h].tolist())]
    code = [c for c in x.columns if c.endswith("|Code")][0]
    x = x[x[code].astype(str).str.strip().str.match(r"^(Q[A-Z0-9]{2}|[A-Z][0-9][A-Z][0-9][A-Z])$")]  # 2026 merged ICBs have 5-char codes
    return x.set_index(code)[list(T.values())].astype(float).rename(columns={v: k for k, v in T.items()})


files = sorted(glob.glob("data/ae_provider/ae_provider_2025_0[2-6].xls"))
sysm = sum(sysdata(f) for f in files) / len(files)
print(f"Months: {len(files)}; ICBs: {len(sysm)}")

icb = pd.read_csv("data/ed_icb/icb_ed_access.csv").set_index("icb_code")
d = icb.join(sysm, how="inner")
for k in T:
    d[f"{k}_sys_per1k"] = d[k] / d.list_size * 1000
d["t3_share"] = 100 * d.t3 / d["all"]
print("Old partly mapped Type 3 vs system Type 3, r =", round(stats.pearsonr(d.t3_per1k, d.t3_sys_per1k)[0], 2),
      "| Type 1 old vs system r =", round(stats.pearsonr(d.t1_per1k, d.t1_sys_per1k)[0], 2))
print(d[["t1_sys_per1k", "t3_sys_per1k", "all_sys_per1k", "t3_share"]].describe()
      .loc[["mean", "min", "25%", "50%", "75%", "max"]].round(1).to_string())

# GPPS 2025 Q15 rates by ICB
q = pd.read_csv("data/gpps_q15_practice.csv")
def q15(g):
    s = lambda c: g[f"{c}_2025"].sum()
    contacted = sum(s(f"q12_{k}") for k in range(1, 5)) + s("q11_4") + s("q11_5")
    base, ev = s("q15_basefullw"), s("q15_baseevalw")
    return pd.Series({"asked_q15": 100 * base / contacted,
                      "ae_after_fail_c": 100 * s("q15_8") / ev * base / contacted,
                      "utc_after_fail_c": 100 * s("q15_9") / ev * base / contacted,
                      "utc_after_fail_grp": 100 * s("q15_9") / ev})
d = d.join(q.groupby("icb_code_2025").apply(q15, include_groups=False))

M = {"access_satisfaction": "good experience contacting practice (Q16)", "contact_fail": "told to contact again / couldn't contact",
     "asked_q15": "asked Q15 (any failed contact)", "ae_after_fail_c": "went to A&E after failed contact (% of contacted)",
     "utc_after_fail_c": "went to UTC after failed contact (% of contacted)",
     "utc_after_fail_grp": "went to UTC (% of Q15 group)", "appts_percap": "GP appointments per head",
     "sd_share": "same-day share of appointments", "continuity": "continuity",
     "phone_easy": "easy to get through by phone", "ae_pop": "went to A&E after failing (% of respondents, Test 2 measure)",
     "gp_per10k": "GP FTE per 10,000", "partners_per10k": "GP partner FTE per 10,000",
     "oc_rate_12m": "online consultations per 1,000", "calls_per1k": "calls to practices per 1,000",
     "abandon_pct": "calls abandoned in queue (%)"}
rows = []
for y in ["t1_sys_per1k", "t3_sys_per1k", "all_sys_per1k", "t3_share"]:
    for v, lab in M.items():
        z = d.dropna(subset=[v, y])
        z = z.assign(yy=(z[y] - z[y].mean()) / z[y].std(), xz=(z[v] - z[v].mean()) / z[v].std())
        f = smf.ols("yy ~ xz + imd_score + pct65plus + rural", data=z).fit(cov_type="HC1")
        ci = f.conf_int().loc["xz"]
        rows.append(dict(outcome=y, measure=lab, n=len(z), r=stats.pearsonr(z[v], z[y])[0],
                         beta_adj=f.params["xz"], ci_lo=ci[0], ci_hi=ci[1], p_adj=f.pvalues["xz"]))
res = pd.DataFrame(rows)
res.to_csv("data/ed_icb/results_system_type3.csv", index=False)
pd.set_option("display.width", 200)
print(res.round(2).to_string(index=False))
d.to_csv("data/ed_icb/icb_system_type3.csv")
