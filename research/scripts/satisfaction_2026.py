#!/usr/bin/env python3
"""
satisfaction_2026.py -- numbers behind satisfaction.html (GPPS 2026 rebuild, Dec 2026).

Patient experience (GP Patient Survey 2026, fieldwork Jan-Apr 2026) by OC tertile
(Feb 2026 OC submissions per 1,000 registered patients per working day).

USAGE (from repo root)
  python research/scripts/satisfaction_2026.py \
      --gpps "data/GPPS_2026_Practice_data_(weighted)_(csv)_PUBLIC.csv"

  --gpps is the raw GPPS 2026 practice-level weighted CSV (~96MB, not committed; from
  gp-patient.co.uk). If omitted, the committed extract
  research/data/satisfaction_2026/gpps2026_practice_metrics.csv is reused.

Other inputs (all in the repo):
  research/data/panel/oc_daytime_2026-02.parquet   OC submissions, Feb 2026 (20 working days)
  research/data/oc_daytime_jan25.zip               OC submissions, Jan 2025 (22 working days)
  research/data/xsec_master_2026.parquet           list size, IMD 2025, % 65+, region, GPPS 2025 Q32

Outputs: research/data/satisfaction_2026/{gpps2026_practice_metrics.csv, practice_level.csv, results.json}

Survey measures are practice-level percentages (each practice counts once), as on the
previous version of the page. "Don't know", "haven't tried" and "can't remember" answers are
removed from the denominator, matching the official GPPS positive-score definitions.
GPPS percentage fields: -98 = a very small share (set to 0); other negative codes = suppressed (missing).
"""
import argparse, io, json, os, zipfile
import numpy as np, pandas as pd
import statsmodels.api as sm

p = argparse.ArgumentParser()
p.add_argument("--gpps", default=None)
p.add_argument("--out", default="research/data/satisfaction_2026")
a = p.parse_args()
os.makedirs(a.out, exist_ok=True)
EXTRACT = os.path.join(a.out, "gpps2026_practice_metrics.csv")

# ---------------------------------------------------------------- GPPS 2026 measures
# stem -> (n categories, categories in numerator groups, categories excluded from denominator)
def shares(d, stem, n, drop=()):
    cols = [f"{stem}_{i}.pct" for i in range(1, n + 1)]
    x = d[cols].apply(pd.to_numeric, errors="coerce")
    x = x.mask(x == -98, 0).mask(x < 0)
    x.columns = range(1, n + 1)
    x = x.drop(columns=list(drop))
    tot = x.sum(axis=1, min_count=len(x.columns))
    return x.div(tot.replace(0, np.nan), axis=0) * 100

if a.gpps:
    hdr = pd.read_csv(a.gpps, nrows=0).columns
    stems = ["overallexp", "gpcontacthow", "localgpservicesphone", "localgpserviceswebsite",
             "localgpservicesreception", "gpcontactnextsteptiming", "gpcontactoverall"]
    use = ["ad_practicecode", "received"] + [c for c in hdr if c.split("_")[0].split(".")[0] in stems and c.endswith(".pct")]
    g = pd.read_csv(a.gpps, usecols=use, low_memory=False)
    m = pd.DataFrame({"gp_code": g.ad_practicecode, "gpps_received": pd.to_numeric(g.received, errors="coerce")})
    s = shares(g, "overallexp", 5)                       # very good .. very poor
    m["overall_good"], m["overall_poor"] = s[1] + s[2], s[4] + s[5]
    s = shares(g, "gpcontacthow", 6)                     # phoned, in person, website, NHS App, other web/app, another way
    m["how_phone"], m["how_inperson"], m["how_website"] = s[1], s[2], s[3]
    m["how_app"], m["how_otheronline"], m["how_other"] = s[4], s[5], s[6]
    s = shares(g, "localgpservicesphone", 6, drop=[1])   # 1 = haven't tried
    m["phone_easy"], m["phone_difficult"] = s[2] + s[3], s[5] + s[6]
    s = shares(g, "localgpserviceswebsite", 6, drop=[1])
    m["web_easy"], m["web_difficult"] = s[2] + s[3], s[5] + s[6]
    s = shares(g, "localgpservicesreception", 5, drop=[5])  # 5 = don't know
    m["reception_helpful"] = s[1] + s[2]
    s = shares(g, "gpcontactnextsteptiming", 5, drop=[5])   # 5 = can't remember
    m["next_thereandthen"], m["next_laterday"], m["next_nextday"], m["next_2plus"] = s[1], s[2], s[3], s[4]
    s = shares(g, "gpcontactoverall", 5)
    m["contact_good"], m["contact_poor"] = s[1] + s[2], s[4] + s[5]
    m.round(3).to_csv(EXTRACT, index=False)
    print(f"[gpps] wrote {EXTRACT} ({len(m)} practices)")
gp = pd.read_csv(EXTRACT)

# ---------------------------------------------------------------- OC rates
oc26 = pd.read_parquet("research/data/panel/oc_daytime_2026-02.parquet", columns=["gp_code", "TOTAL"])
oc26 = oc26.groupby("gp_code").TOTAL.sum().rename("oc_feb26")
with zipfile.ZipFile("research/data/oc_daytime_jan25.zip") as z:
    o = pd.read_csv(io.BytesIO(z.read(z.namelist()[0])), usecols=["GP_CODE", "VALUE"])
oc25 = o.groupby("GP_CODE").VALUE.sum().rename("oc_jan25")
WD_FEB26, WD_JAN25 = 20, 22

x = pd.read_parquet("research/data/xsec_master_2026.parquet",
                    columns=["gp_code", "list_size", "imd_score", "pct65plus", "region", "satisfaction"])
x = x.rename(columns={"satisfaction": "overall_good_2025"})

d = gp.merge(x, on="gp_code", how="inner").join(oc26, on="gp_code").join(oc25, on="gp_code")
d = d[d.oc_feb26.notna() & (d.list_size > 0) & d.overall_good.notna()].copy()
d["oc_rate"] = d.oc_feb26 / d.list_size * 1000 / WD_FEB26
d["oc_rate_jan25"] = d.oc_jan25 / d.list_size * 1000 / WD_JAN25   # NaN = practice absent from Jan 2025 file
d["tert"] = pd.qcut(d.oc_rate.rank(method="first"), 3, labels=["Low", "Mid", "High"])
cuts = [d.loc[d.tert == "Low", "oc_rate"].max(), d.loc[d.tert == "Mid", "oc_rate"].max()]
T = ["Low", "Mid", "High"]
R = {"n_practices": int(len(d)), "tertile_n": d.tert.value_counts().reindex(T).astype(int).tolist(),
     "cuts": [round(c, 2) for c in cuts]}

def tmeans(cols):
    return {c: d.groupby("tert", observed=True)[c].mean().reindex(T).round(1).tolist() for c in cols}

R["tertile_means"] = tmeans([
    "oc_rate", "overall_good", "overall_poor", "how_phone", "how_inperson", "how_website", "how_app",
    "how_otheronline", "how_other", "phone_easy", "phone_difficult", "web_easy", "web_difficult",
    "reception_helpful", "next_thereandthen", "next_laterday", "next_nextday", "next_2plus",
    "contact_good", "contact_poor", "imd_score", "list_size", "pct65plus", "overall_good_2025"])
R["tertile_n_valid"] = {c: d.groupby("tert", observed=True)[c].count().reindex(T).astype(int).tolist()
                        for c in ["overall_good", "phone_easy", "web_easy", "contact_good", "next_thereandthen", "how_phone"]}

reg_order = ["EAST OF ENGLAND", "LONDON", "MIDLANDS", "NORTH EAST AND YORKSHIRE", "NORTH WEST", "SOUTH EAST", "SOUTH WEST"]
ct = pd.crosstab(d.region, d.tert, normalize="columns").reindex(reg_order)[T] * 100
R["region_pct"] = {t: ct[t].round(1).tolist() for t in T}

d["imd_q"] = pd.qcut(d.imd_score, 5, labels=[1, 2, 3, 4, 5])
st = d.groupby(["imd_q", "tert"], observed=True).overall_good.mean().unstack()[T]
R["imd_strat"] = {t: st[t].round(1).tolist() for t in T}
R["imd_strat_n"] = {t: d.groupby(["imd_q", "tert"], observed=True).size().unstack()[t].astype(int).tolist() for t in T}

# ---------------------------------------------------------------- regression + decomposition
X = ["oc_rate", "imd_score", "list_size", "pct65plus"]
r = d.dropna(subset=["overall_good"] + X)
mod = sm.OLS(r.overall_good, sm.add_constant(r[X])).fit()
zs = (r[X + ["overall_good"]] - r[X + ["overall_good"]].mean()) / r[X + ["overall_good"]].std()
modz = sm.OLS(zs.overall_good, sm.add_constant(zs[X])).fit()
lo, hi = r[r.tert == "Low"], r[r.tert == "High"]
dec = {v: float(mod.params[v] * (hi[v].mean() - lo[v].mean())) for v in X}
gap = hi.overall_good.mean() - lo.overall_good.mean()
R["regression"] = {
    "n": int(len(r)), "r2": round(mod.rsquared, 3),
    "b": {v: float(mod.params[v]) for v in X}, "t": {v: round(float(mod.tvalues[v]), 1) for v in X},
    "p": {v: float(mod.pvalues[v]) for v in X}, "beta": {v: round(float(modz.params[v]), 3) for v in X},
    "low_mean": {v: round(float(lo[v].mean()), 2) for v in X}, "high_mean": {v: round(float(hi[v].mean()), 2) for v in X},
    "decomp": {v: round(dec[v], 2) for v in X}, "pred_gap": round(sum(dec.values()), 2), "gap": round(gap, 2),
}
# corr of age with satisfaction (for text)
R["r_age_sat"] = round(float(d[["pct65plus", "overall_good"]].corr().iloc[0, 1]), 2)

# ---------------------------------------------------------------- history of adoption (Jan 2025 -> Feb 2026)
# The Jan 2025 file has no zero rows: a practice missing from it was not reported (its supplier was
# not in the publication yet), which is NOT the same as using no OC. "Absent" keeps them separate.
R["share_absent_jan25"] = {t: round(float(((d.tert == t) & d.oc_rate_jan25.isna()).sum() / (d.tert == t).sum() * 100), 1) for t in T}
R["mean_rate_jan25"] = d.groupby("tert", observed=True).oc_rate_jan25.mean().reindex(T).round(2).tolist()
h = d[d.tert == "High"].copy()
h["r25"] = h.oc_rate_jan25.fillna(0)
nz = h[h.r25 > 0].copy()
nz["grp"] = pd.qcut(nz.r25.rank(method="first"), 5, labels=["Q1", "Q2", "Q3", "Q4", "Q5"]).astype(str)
h["grp"] = "Absent"
h.loc[nz.index, "grp"] = nz.grp
hist = h.groupby("grp").agg(n=("gp_code", "size"), r25=("oc_rate_jan25", "mean"), r26=("oc_rate", "mean"),
                            list_size=("list_size", "mean"), good=("overall_good", "mean")).reindex(["Absent", "Q1", "Q2", "Q3", "Q4", "Q5"])
R["history"] = {k: [round(float(v), 2) for v in hist[k]] for k in hist.columns}
from scipy import stats
R["history_anova"] = [round(float(v), 4) for v in stats.f_oneway(*[g.overall_good.dropna() for _, g in h.groupby("grp")])]
# adjusted for list size, IMD, age
hh = h.dropna(subset=["overall_good", "imd_score", "list_size", "pct65plus"])
mh = sm.OLS(hh.overall_good, sm.add_constant(pd.concat([pd.get_dummies(hh.grp, drop_first=False).drop(columns="Absent").astype(float),
                                                         hh[["imd_score", "list_size", "pct65plus"]]], axis=1))).fit()
R["history_adj_vs_absent"] = {g: [round(float(mh.params[g]), 2), round(float(mh.pvalues[g]), 4)] for g in ["Q1", "Q2", "Q3", "Q4", "Q5"]}

# models: current rate vs history (practices present in both files)
b2 = d.dropna(subset=["oc_rate_jan25", "overall_good", "imd_score", "list_size", "pct65plus"]).copy()
b2["oc_change"] = b2.oc_rate - b2.oc_rate_jan25
cov = ["imd_score", "list_size", "pct65plus"]
lo2, hi2 = b2[b2.tert == "Low"], b2[b2.tert == "High"]
def fit(cols):
    mm = sm.OLS(b2.overall_good, sm.add_constant(b2[cols + cov])).fit()
    oc_c = sum(mm.params[c] * (hi2[c].mean() - lo2[c].mean()) for c in cols)
    return {"r2": round(mm.rsquared, 3), "b": {c: round(float(mm.params[c]), 3) for c in cols},
            "p": {c: float(mm.pvalues[c]) for c in cols}, "oc_contrib": round(float(oc_c), 2),
            "list_contrib": round(float(mm.params["list_size"] * (hi2.list_size.mean() - lo2.list_size.mean())), 2),
            "imd_contrib": round(float(mm.params["imd_score"] * (hi2.imd_score.mean() - lo2.imd_score.mean())), 2)}
R["models"] = {"n": int(len(b2)), "gap": round(float(hi2.overall_good.mean() - lo2.overall_good.mean()), 2),
               "A_feb26": fit(["oc_rate"]), "B_jan25": fit(["oc_rate_jan25"]),
               "C_jan25_plus_change": fit(["oc_rate_jan25", "oc_change"])}

# ---------------------------------------------------------------- change over a year: GPPS 2025 -> 2026
c = b2.dropna(subset=["overall_good_2025"]).copy()
c["d_sat"] = c.overall_good - c.overall_good_2025
c["chg_grp"] = pd.cut(c.oc_change, [-np.inf, 1, 5, np.inf], labels=["Fell or rose < 1", "Rose 1-5", "Rose > 5"])
cg = c.groupby("chg_grp", observed=True).agg(n=("gp_code", "size"), r25=("oc_rate_jan25", "mean"), r26=("oc_rate", "mean"),
                                             s25=("overall_good_2025", "mean"), s26=("overall_good", "mean"), d=("d_sat", "mean"))
R["change_groups"] = {"labels": [str(i) for i in cg.index], **{k: [round(float(v), 2) for v in cg[k]] for k in cg.columns}}
mc = sm.OLS(c.d_sat, sm.add_constant(c[["oc_change", "oc_rate_jan25", "overall_good_2025"] + cov])).fit(cov_type="HC1")
R["change_model"] = {"n": int(len(c)), "b_change": round(float(mc.params["oc_change"]), 3),
                     "ci": [round(float(v), 3) for v in mc.conf_int().loc["oc_change"]], "p": float(mc.pvalues["oc_change"]),
                     "per10": round(float(mc.params["oc_change"] * 10), 2), "r2": round(mc.rsquared, 3)}
mc2 = sm.OLS(c.d_sat, sm.add_constant(c[["oc_change", "oc_rate_jan25"] + cov])).fit(cov_type="HC1")
R["change_model_nobaseline"] = {"b_change": round(float(mc2.params["oc_change"]), 3),
                                "ci": [round(float(v), 3) for v in mc2.conf_int().loc["oc_change"]], "p": float(mc2.pvalues["oc_change"])}
R["mean_d_sat"] = round(float(c.d_sat.mean()), 2)

d.drop(columns=["imd_q"]).to_csv(os.path.join(a.out, "practice_level.csv"), index=False)
with open(os.path.join(a.out, "results.json"), "w") as f:
    json.dump(R, f, indent=1)
print(json.dumps(R, indent=1))
