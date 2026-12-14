"""GP Patient Survey Q15: what people did when they could not contact their practice or did not know the
next step, 2025 and 2026.

Q15 "What did you do when you couldn't contact your GP practice or didn't know what the next step would be?"
(multi-code) is asked of: Q11 held in queue but didn't wait / call not answered; Q12 No (didn't know next
step) / told to contact again another day / couldn't contact. Its weighted base matches those groups to
within 2% in both years. Answers: 1 tried again, 2 self-treated, 3 friend or family, 4 pharmacy,
5 phoned 111, 6 111 online, 7 looked online, 8 A&E, 9 urgent treatment centre, 10 different NHS service,
11 advice elsewhere, 12 nothing.

"Contacted" = weighted Q12 respondents (all four answers) + Q11 dropouts (who skip Q12).
Rates "per contacted" = Q15 share x Q15 base / contacted.

Parts:
  1. National: who is asked Q15, and what they did, 2025 vs 2026.
  2. ICB levels (GPPS 2025) against Type 1 and Type 3 attendance rates (data/ed_icb/icb_ed_access.csv,
     monthly A&E Jan-May 2025; Type 3 only partly mapped to ICBs), adjusted for IMD, % 65+, rural.
  3. ICB change: change 2025->2026 in going to A&E/UTC after failed contact against Type 1 growth
     Sept 2025 -> Sept 2026 (data/mackey/icb_gp_ae_growth.csv). Practices kept in their 2025 ICB.
  4. Practice level (GPPS 2025): practice characteristics associated with going to A&E / UTC after
     failed contact (per contacted), WLS weighted by contacted, standardised coefficients.

Input: data/gpps_q15_practice.csv, extracted from the GPPS 2025 and 2026 practice files
(gp-patient.co.uk, "Practice data (weighted) (csv)"): weighted counts, negative sentinels -> missing.
Run from research/:  python3 scripts/gpps_q15.py
"""
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats

pd.set_option("display.width", 200)
LAB = ["tried again", "self-treated", "friend/family", "pharmacy", "phoned 111", "111 online", "looked online",
       "A&E", "UTC", "different NHS service", "advice elsewhere", "nothing"]
q = pd.read_csv("data/gpps_q15_practice.csv")


def rates(d, y):
    """Aggregate weighted counts in d (practices) to rates for year y."""
    s = lambda c: d[f"{c}_{y}"].sum()
    drop = s("q11_4") + s("q11_5")
    q12 = sum(s(f"q12_{k}") for k in range(1, 5))
    contacted = q12 + drop
    base, ev = s("q15_basefullw"), s("q15_baseevalw")
    out = dict(contacted=contacted, asked_q15=100 * base / contacted,
               grp_phone=100 * drop / (drop + s("q12_2") + s("q12_3") + s("q12_4")),
               grp_no=100 * s("q12_2") / (drop + s("q12_2") + s("q12_3") + s("q12_4")),
               grp_again=100 * s("q12_3") / (drop + s("q12_2") + s("q12_3") + s("q12_4")),
               grp_couldnt=100 * s("q12_4") / (drop + s("q12_2") + s("q12_3") + s("q12_4")),
               base_check=base / (drop + s("q12_2") + s("q12_3") + s("q12_4")))
    for k, n in enumerate(LAB, 1):
        share = s(f"q15_{k}") / ev if ev else np.nan
        out[f"pct_{n}"] = 100 * share                      # % of the Q15 group
        out[f"per_contacted_{n}"] = 100 * share * base / contacted  # % of everyone who contacted
    return pd.Series(out)


# ---------------------------------------------------------------- 1. national
print("1. NATIONAL")
nat = pd.DataFrame({y: rates(q, y) for y in (2025, 2026)})
print(nat.loc[["contacted", "asked_q15", "base_check", "grp_phone", "grp_no", "grp_again", "grp_couldnt"]]
      .round(3).to_string())
print("\n% of the Q15 group / % of everyone who contacted:")
t = pd.DataFrame({f"{y} % of Q15 group": nat.loc[[f"pct_{n}" for n in LAB], y].values for y in (2025, 2026)}, index=LAB)
for y in (2025, 2026):
    t[f"{y} % of contacted"] = nat.loc[[f"per_contacted_{n}" for n in LAB], y].values
print(t.round(2).to_string())


def adj(d, y, v, extra=""):
    z = d.assign(yy=(d[y] - d[y].mean()) / d[y].std(), xz=(d[v] - d[v].mean()) / d[v].std())
    f = smf.ols(f"yy ~ xz + imd_score + pct65plus + rural{extra}", data=z).fit(cov_type="HC1")
    return stats.pearsonr(d[v], d[y])[0], f.params["xz"], f.conf_int().loc["xz"].values, f.pvalues["xz"]


# ---------------------------------------------------------------- 2. ICB levels
print("\n2. ICB LEVELS (GPPS 2025) vs A&E attendance rates (Jan-May 2025)")
icb = q.groupby("icb_code_2025").apply(lambda d: rates(d, 2025), include_groups=False)
ed = pd.read_csv("data/ed_icb/icb_ed_access.csv")
d2 = ed.merge(icb, left_on="icb_code", right_index=True)
print("ICBs matched:", len(d2))
M = {"asked_q15": "asked Q15 (% of contacted)", "per_contacted_A&E": "went to A&E (% of contacted)",
     "per_contacted_UTC": "went to UTC (% of contacted)", "pct_A&E": "went to A&E (% of Q15 group)",
     "pct_UTC": "went to UTC (% of Q15 group)", "per_contacted_phoned 111": "phoned 111 (% of contacted)"}
print(d2[list(M)].describe().loc[["mean", "min", "25%", "50%", "75%", "max"]].round(2).to_string())
rows = []
for y, d in [("t1_per1k", d2), ("t3_per1k", d2[d2.t3_per1k > 0])]:
    for v, lab in M.items():
        r, b, ci, p = adj(d, y, v)
        rows.append(dict(outcome=y, measure=lab, n=len(d), r=r, beta_adj=b, ci_lo=ci[0], ci_hi=ci[1], p_adj=p))
print(pd.DataFrame(rows).round(2).to_string(index=False))

# ---------------------------------------------------------------- 3. ICB change
print("\n3. ICB CHANGE: GPPS 2025 -> 2026 against Type 1 growth Sept 2025 -> Sept 2026")
both = q.dropna(subset=["icb_ons_2025"])
ch = both.groupby("icb_ons_2025").apply(
    lambda d: pd.concat([rates(d, 2025).add_suffix("_25"), rates(d, 2026).add_suffix("_26")]), include_groups=False)
for v in ["asked_q15", "per_contacted_A&E", "per_contacted_UTC"]:
    ch[f"d_{v}"] = ch[f"{v}_26"] - ch[f"{v}_25"]
gr = pd.read_csv("data/mackey/icb_gp_ae_growth.csv")
d3 = gr.merge(ch, left_on="icb", right_index=True)
print("ICBs matched:", len(d3), "of", len(gr), "growth rows and", len(ch), "GPPS ICBs")
print(d3[["d_asked_q15", "d_per_contacted_A&E", "d_per_contacted_UTC", "ae_t1b_growth"]]
      .describe().loc[["mean", "min", "25%", "50%", "75%", "max"]].round(2).to_string())
for v in ["d_asked_q15", "d_per_contacted_A&E", "d_per_contacted_UTC"]:
    for y in ["ae_t1b_growth", "ae_t1_growth"]:
        r, p = stats.pearsonr(d3[v], d3[y])
        rho, prho = stats.spearmanr(d3[v], d3[y])
        print(f"{v:22s} vs {y:14s} n={len(d3)} r={r:+.2f} (p={p:.2f}) spearman={rho:+.2f} (p={prho:.2f})")

# ---------------------------------------------------------------- 4. practice level
print("\n4. PRACTICE LEVEL (GPPS 2025): going to A&E / UTC after failed contact, per 100 who contacted")
x = pd.read_csv("data/xsec_master_2026.csv")
p = q[["gp_code"]].copy()
s = lambda c: q[f"{c}_2025"]
p["contacted"] = sum(s(f"q12_{k}") for k in range(1, 5)) + s("q11_4") + s("q11_5")
for k, n in [(8, "ae"), (9, "utc")]:
    p[f"{n}_c"] = 100 * (s(f"q15_{k}") / s("q15_baseevalw")).fillna(0) * s("q15_basefullw") / p.contacted
p["asked_c"] = 100 * s("q15_basefullw") / p.contacted
d4 = x.merge(p, on="gp_code")
d4["log_list"] = np.log(d4.list_size)
X = ["imd_score", "pct65plus", "rural", "log_list", "sd_share", "appts_percap", "oc_rate_12m", "continuity"]
d4 = d4.dropna(subset=X + ["ae_c", "utc_c", "contacted"])
d4 = d4[d4.contacted >= 50]
print("practices:", len(d4), "| mean per 100 contacted: A&E", round(np.average(d4.ae_c, weights=d4.contacted), 2),
      "UTC", round(np.average(d4.utc_c, weights=d4.contacted), 2))
z = d4.copy()
for c in X:
    z[c] = (z[c] - z[c].mean()) / z[c].std()
for y in ["asked_c", "ae_c", "utc_c"]:
    f = smf.wls(f"{y} ~ " + " + ".join(X), data=z, weights=z.contacted).fit(cov_type="HC1")
    print(f"\n{y}: R2={f.rsquared:.3f}; coefficient = change in outcome (per 100 contacted) per 1 SD")
    print(pd.DataFrame({"coef": f.params[X], "lo": f.conf_int().loc[X, 0], "hi": f.conf_int().loc[X, 1],
                        "p": f.pvalues[X]}).round(3).to_string())
