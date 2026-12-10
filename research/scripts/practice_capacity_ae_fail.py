"""Practice level: GP Patient Survey 'went to A&E after failing to get help' vs appointment
capacity and same-day share (GPAD, 12 months), adjusted for deprivation, age, rurality, ethnicity.

Re-creates the 7 Jul 2026 perception-vs-supply result whose files were not committed.
Run from research/:  python scripts/practice_capacity_ae_fail.py
Output: data/ed_icb/practice_capacity_ae_fail.csv
"""
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

x = pd.read_parquet("data/xsec_master_2026.parquet")
x = x[(x.list_size > 0)]
OUT = ["ae_pop", "ae_after_fail", "contact_fail", "pt_same_day"]
CTRL = ["imd_score", "pct65plus", "rural", "nonwhite_pct"]
z = lambda s: (s - s.mean()) / s.std()
rows = []
for y in OUT:
    d = x.dropna(subset=[y, "same_day_pct_12m", "appts_percap"] + CTRL).copy()
    d["y"], d["share"], d["capacity"] = z(d[y]), z(d.same_day_pct_12m), z(d.appts_percap)
    for c in CTRL:
        d[c] = z(d[c])
    m = smf.wls("y ~ share + capacity + " + " + ".join(CTRL), data=d,
                weights=d.list_size).fit(cov_type="HC1")
    for v in ["share", "capacity"]:
        lo, hi = m.conf_int().loc[v]
        rows.append(dict(outcome=y, term=v, n=int(m.nobs), beta=m.params[v], ci_lo=lo, ci_hi=hi, p=m.pvalues[v]))
r = pd.DataFrame(rows)
r.to_csv("data/ed_icb/practice_capacity_ae_fail.csv", index=False)
print(r.round(3).to_string(index=False))
d = x.dropna(subset=["ae_pop", "ae_after_fail", "appts_percap"])
print("\nmeans: ae_pop %.2f%%, ae_after_fail %.2f%%, appts per head per year %.2f (sd %.2f)" %
      (d.ae_pop.mean(), d.ae_after_fail.mean(), d.appts_percap.mean(), d.appts_percap.std()))
