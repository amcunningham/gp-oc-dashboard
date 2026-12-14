"""Change in what people said they did after failing to get help from their practice (GPPS Q15, 2025 -> 2026)
against A&E growth by department type (Feb-Jun 2026 vs Feb-Jun 2025), across the 32 areas with the same
boundaries in both years (built in ed_icb_growth_2026.py; output data/ed_icb/area_growth_2026.csv).

GPPS rates per area use practices' 2025 ICB codes (both survey years), mapped to areas.
Rates are % of everyone who contacted their practice. Weighted least squares (weights: 2025 attendances of the
outcome type), HC1 errors; Pearson and Spearman correlations also shown.
Run from research/:  python3 scripts/gpps_q15_change_vs_ae_growth.py  (after ed_icb_growth_2026.py)
"""
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats

g = pd.read_csv("data/ed_icb/area_growth_2026.csv", index_col=0)
areas = g.index.tolist()
area_of = {}
for a in areas:
    for code in a.split("+"):
        area_of[code] = a
q = pd.read_csv("data/gpps_q15_practice.csv").dropna(subset=["icb_code_2025"])
q["area"] = q.icb_code_2025.map(area_of)
print("practices without an area:", q.area.isna().sum())


def rates(d, y):
    s = lambda c: d[f"{c}_{y}"].sum()
    contacted = sum(s(f"q12_{k}") for k in range(1, 5)) + s("q11_4") + s("q11_5")
    base, ev = s("q15_basefullw"), s("q15_baseevalw")
    return pd.Series({"asked": 100 * base / contacted,
                      "ae": 100 * s("q15_8") / ev * base / contacted,
                      "utc": 100 * s("q15_9") / ev * base / contacted,
                      "n_unweighted": d[f"q15_basefulluw_{y}"].sum()})


r = pd.concat({y: q.groupby("area").apply(lambda d: rates(d, y), include_groups=False) for y in (2025, 2026)}, axis=1)
for v in ["asked", "ae", "utc"]:
    g[f"d_{v}"] = r[(2026, v)] - r[(2025, v)]
    g[f"{v}_2025"] = r[(2025, v)]
g["q15_n_2025"] = r[(2025, "n_unweighted")]
print(g[["d_asked", "d_ae", "d_utc", "ae_t1_growth", "ae_t3_growth"]].describe()
      .loc[["mean", "min", "25%", "50%", "75%", "max"]].round(2).to_string())
print("Q15 respondents per area (unweighted, 2025): min", int(g.q15_n_2025.min()), "median", int(g.q15_n_2025.median()))
rows = []
for x in ["d_utc", "d_ae", "d_asked"]:
    for y, w in [("ae_t3_growth", "t3_2025"), ("ae_t1_growth", "t1_2025"), ("ae_all_growth", "all_2025")]:
        f = smf.wls(f"{y} ~ {x}", data=g, weights=g[w]).fit(cov_type="HC1")
        lo, hi = f.conf_int().loc[x]
        rows.append(dict(change=x, outcome=y, n=len(g), r=stats.pearsonr(g[x], g[y])[0],
                         spearman=stats.spearmanr(g[x], g[y])[0], slope=f.params[x], ci_lo=lo, ci_hi=hi,
                         p=f.pvalues[x]))
res = pd.DataFrame(rows)
pd.set_option("display.width", 200)
print(res.round(2).to_string(index=False))
res.to_csv("data/ed_icb/q15_change_vs_ae_growth.csv", index=False)
