"""Between ICBs: did the under-25 share of A&E attendances rise more where GP same-day capacity
grew less than GP activity overall?

Tests a displacement explanation for the 2026 rise: practices doing more routine or proactive work,
leaving fewer same-day appointments for young people, who then attend A&E. Same-day growth is a
proxy: GPAD has no patient age, so this cannot show who got the appointments.

Data
  data/mackey/ecds_supplementary_2025_09.xlsx  ECDS Type 1 & 2 age shares by provider, Sept 2025
  data/mackey/ecds_activity_2026_09.xlsx       ECDS Type 1 & 2 age shares by provider, Sept 2026
  data/mackey/icb_gp_ae_growth.csv             ICB GP growth and MSitAE Type 1 growth
                                               (scripts/gp_ae_growth_icb.py)
ECDS files cover providers meeting completeness thresholds; only providers in both files are kept,
and shares (not counts) are compared within the same providers. Provider -> ICB mapping and trust
mergers as in gp_ae_growth_icb.py. ICB = the ICB the trust sits in.

Outcomes (ICB level, weighted by Type 1 attendances in Sept 2025, HC1 standard errors)
  u25_share_change   change in under-25 share of ECDS Type 1&2 attendances, percentage points
  u25_growth         implied growth in under-25 attendances = share ratio x MSitAE Type 1
                     (incl. booked) growth for the ICB's providers
Exposures
  gp_all_growth, gp_sameday_growth (per cent), displacement = gp_all_growth - gp_sameday_growth
Run from research/:  python scripts/ecds_age_icb.py
"""
import json
import sys

import pandas as pd
import statsmodels.formula.api as smf

sys.path.insert(0, "scripts")
from ed_icb_access import MANUAL, D  # noqa: E402

U25 = ["0 - 4 years", "5 - 14 years", "15 - 24 years"]
MERGERS = {"RVJ": "RA7"}

m = json.load(open(f"{D}/fingertips_icb_to_acute_trust.json"))
for k, v in MANUAL.items():
    m[k] = sorted(set(m.get(k, [])) | set(v))
t2i = {t: i for i, ts in m.items() for t in ts}


def provider_u25(f, sheet, hdr, code_col, keep_row):
    d = pd.read_excel(f, sheet, header=None)
    cols = d.iloc[hdr].tolist()
    d = d.iloc[hdr + 1:].copy()
    d.columns = range(d.shape[1])
    first = cols.index(U25[0])
    tot = first + 7  # total attendances column follows the 7 age bands (+ unknown in 2025)
    while cols[tot] not in ("Total attendances", "Total"):
        tot += 1
    d = d[d.apply(keep_row, axis=1)]
    out = pd.DataFrame({
        "org": d[code_col].astype(str).str.strip().replace(MERGERS),
        "total": pd.to_numeric(d[tot], errors="coerce"),
        "u25_share": d[[first, first + 1, first + 2]].apply(pd.to_numeric, errors="coerce").sum(axis=1),
    }).dropna()
    out["u25"] = out.u25_share * out.total
    return out.groupby("org")[["u25", "total"]].sum()


# 2025: rows are regions' ICBs (Q..) then providers; keep 3-character trust codes starting R
p25 = provider_u25("data/mackey/ecds_supplementary_2025_09.xlsx", "Age - T1", 15, 2,
                   lambda r: isinstance(r[2], str) and len(r[2].strip()) == 3 and r[2].startswith("R"))
# 2026: provider totals are the rows whose Organisation is "Total"
p26 = provider_u25("data/mackey/ecds_activity_2026_09.xlsx", "Age T1", 14, 3,
                   lambda r: str(r[2]).strip() == "Total")
both = p25.index.intersection(p26.index)
print(f"ECDS providers: 2025 {len(p25)}, 2026 {len(p26)}, both {len(both)}")
nat25 = p25.loc[both].u25.sum() / p25.loc[both].total.sum() * 100
nat26 = p26.loc[both].u25.sum() / p26.loc[both].total.sum() * 100
print(f"Under-25 share, same providers: Sept 2025 {nat25:.1f}%, Sept 2026 {nat26:.1f}%")

t = pd.concat({2025: p25.loc[both], 2026: p26.loc[both]}, axis=1)
t.columns = [f"{k}_{y}" for y, k in t.columns]
t["icb"] = t.index.map(t2i)
print("Unmapped providers:", list(t.index[t.icb.isna()]))
g = t.dropna(subset=["icb"]).groupby("icb").sum(numeric_only=True)
icb = pd.DataFrame({
    "u25_share_2025": g.u25_2025 / g.total_2025 * 100,
    "u25_share_2026": g.u25_2026 / g.total_2026 * 100,
})
icb["u25_share_change"] = icb.u25_share_2026 - icb.u25_share_2025

gr = pd.read_csv("data/mackey/icb_gp_ae_growth.csv", index_col="icb")
icb = icb.join(gr[["t1_2025", "ae_t1b_growth", "gp_all_growth", "gp_sameday_growth"]], how="inner")
icb["u25_growth"] = (icb.u25_share_2026 / icb.u25_share_2025 * (1 + icb.ae_t1b_growth / 100) - 1) * 100
icb["displacement"] = icb.gp_all_growth - icb.gp_sameday_growth
print(f"ICBs: {len(icb)}")
print(icb[["u25_share_change", "u25_growth", "gp_all_growth", "gp_sameday_growth", "displacement"]]
      .describe().round(2).to_string())

rows = []
for y in ("u25_share_change", "u25_growth"):
    for x in ("displacement", "gp_sameday_growth", "gp_all_growth"):
        r = icb[[y, x]].corr().iloc[0, 1]
        fit = smf.wls(f"{y} ~ {x}", data=icb, weights=icb.t1_2025).fit(cov_type="HC1")
        lo, hi = fit.conf_int().loc[x]
        rows.append({"outcome": y, "measure": x, "n": len(icb), "r": round(r, 2),
                     "slope": round(fit.params[x], 3), "ci_low": round(lo, 3), "ci_high": round(hi, 3),
                     "p": round(fit.pvalues[x], 3)})
res = pd.DataFrame(rows)
print(res.to_string(index=False))
icb.round(3).to_csv("data/mackey/ecds_age_icb.csv")
res.to_csv("data/mackey/ecds_age_icb_results.csv", index=False)
