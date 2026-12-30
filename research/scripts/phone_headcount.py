"""
Is staff HEADCOUNT associated with phone performance, over and above staff FTE and list size?

    python research/scripts/phone_headcount.py                      # everything the committed data allow
    python research/scripts/phone_headcount.py --before "<By Durations - October 2025.zip>" --after "<... October 2026.zip>"
                                                                    # adds within-practice change in talk time and 2-minute answering
Cross-section: calls and OC September 2026, workforce September 2026, list July 2026;
% of answered calls answered within 2 minutes is June 2026.
Within practice: Oct 2024 - Apr 2026 quarterly plus Oct 2026, with practice and region-by-month effects, and October to October.

All staffing, headcount and list terms are log2, so with FTE in the model
    log(headcount) = log(headcount / FTE) + log(FTE)
and the headcount coefficient IS the headcount-to-FTE coefficient: "more people" and "more part-time" cannot be told
apart at fixed FTE. The parameterisation only alters what "size" means (see size_remaining.csv).
Staff effects are shown for +20% headcount at the same FTE. Standard errors are clustered by PCN.
Outputs: research/data/phone_headcount/
"""
import argparse, os, sys, warnings
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from phone_staffing import MID
warnings.filterwarnings("ignore", category=pd.errors.PerformanceWarning)
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40); pd.set_option("display.max_rows", 500)
a = argparse.ArgumentParser(); a.add_argument("--before"); a.add_argument("--after"); a.add_argument("--out", default="research/data/phone_headcount"); a = a.parse_args()
OUT = a.out; os.makedirs(OUT, exist_ok=True)
P20 = np.log2(1.2); l2 = np.log2
OC_NAMES = {"talk": "talk time, sec", "over5": "% calls >5 min", "under1": "% calls <=1 min", "ans": "% answered", "aband": "% abandoned",
            "callback": "% callback requested", "u2": "% answered within 2 min (Jun 26)", "ans1k": "answered calls/1k/weekday", "mins1k": "phone minutes/1k/weekday", "calls1k": "calls reaching staff/1k/weekday"}


def ols(y, X, cl, names=None):
    """OLS with intercept; cluster-robust SE. Returns coef, se Series, r2."""
    A = np.column_stack([np.ones(len(X)), X.to_numpy(float)]); y = np.asarray(y, float)
    XtX = np.linalg.pinv(A.T @ A); b = XtX @ A.T @ y; e = y - A @ b
    g = pd.factorize(cl)[0]; S = np.zeros((g.max() + 1, A.shape[1])); np.add.at(S, g, A * e[:, None])
    k = A.shape[1]; G = g.max() + 1; V = XtX @ (S.T @ S) @ XtX * G / (G - 1) * (len(y) - 1) / (len(y) - k)
    ix = list(X.columns); return pd.Series(b[1:], ix), pd.Series(np.sqrt(np.diag(V))[1:], ix), 1 - e.var() / y.var()


def coef(y, X, cl): return pd.Series(np.linalg.lstsq(np.column_stack([np.ones(len(X)), X.to_numpy(float)]), np.asarray(y, float), rcond=None)[0][1:], X.columns)
def dum(s): return pd.get_dummies(s, drop_first=True).astype(float)
def vif(X): return pd.Series(np.diag(np.linalg.pinv(np.corrcoef(X.to_numpy(float), rowvar=False))), X.columns)


def staff(W, period):
    w = W[W.period == period].set_index("gp_code").copy()
    est = w[["src_gp", "src_nurse", "src_admin", "src_dpc"]].apply(lambda s: s.str.startswith("Fully estimated"))
    w["est"] = est.any(axis=1); w["dpc_nodata"] = w.src_dpc.str.startswith("No ")
    w["allprov"] = (w[["src_gp", "src_nurse", "src_admin"]] == "Fully provided").all(axis=1) & w.src_dpc.isin(["Fully provided", "No data provided"])
    for s in ("hc", "fte"):
        w["clin_" + s] = w["gp_" + s] + w["nurse_" + s] + w["dpc_" + s]; w["creg_" + s] = w["gpreg_" + s] + w["nurse_" + s] + w["dpc_" + s]
        w["cnod_" + s] = w["clin_" + s] - w["disp_" + s]; w["front_" + s] = w["recep_" + s] + w["tel_" + s]; w["anoe_" + s] = w["admin_" + s] - w["estates_" + s]
        w["all_" + s] = w["clin_" + s] + w["admin_" + s]; w["train_" + s] = w["gp_" + s] - w["gpfq_" + s]
    return w


def calls(month):
    d = pd.read_parquet(f"research/data/panel/cbt_daytime_{month}.parquet"); d = d[pd.to_datetime(d.date).dt.dayofweek < 5]
    nd = d.date.nunique(); I = d.groupby("gp_code")[["inbound", "ivr_ended", "answered", "CBT004", "CBT005"]].sum()
    q = I.answered + I.CBT004 + I.CBT005
    M = pd.DataFrame({"inb": I.inbound, "answered": I.answered, "q": q / nd, "ans": 100 * I.answered / q, "aband": 100 * I.CBT004 / q, "callback": 100 * I.CBT005 / q, "ivr": 100 * I.ivr_ended / I.inbound})
    return M[(M.inb >= 200) & (M.answered >= 200) & (q > .05 * M.inb)]


def plausible(w):
    ok = ~w.est & (w.patients >= 1000)
    for g in ("clin", "admin"): r = w[g + "_hc"] / w[g + "_fte"]; ok &= (w[g + "_fte"] > 0) & r.between(.8, 5)
    return ok & (w.admin_fte / w.patients * 1e4).between(1, 60) & (w.clin_fte / w.patients * 1e4).between(1, 60)


W = pd.read_parquet("research/data/workforce_headcount_panel.parquet")
XM = pd.read_parquet("research/data/xsec_master_2026.parquet").drop_duplicates("gp_code").set_index("gp_code")[["region", "imd_score", "pct65plus", "nonwhite_pct", "rural", "dispensing_f"]]
MIXV = ["imd_score", "pct65plus", "nonwhite_pct", "rural", "dispensing_f"]

# ------------------------------------------------------------------ cross-section
b = pd.read_csv("research/data/phone_staffing_sep26/talk_time_bands.csv", index_col=0); n = b.sum(axis=1)
M = calls("2026-09"); lst = pd.read_csv("research/data/list_jul26.csv").set_index("gp_code").iloc[:, 0]; M["list"] = lst
k = 1000 / M["list"] / 22
M["talk"] = (b * pd.Series(MID)).sum(axis=1) / n; M["over5"] = 100 * b[">300"] / n; M["under1"] = 100 * b[["0_10", "11_30", "31_60"]].sum(axis=1) / n
BD = {"n_u1": ["0_10", "11_30", "31_60"], "n_1_2": ["61_90", "91_120"], "n_2_3": ["121_180"], "n_3_5": ["181_240", "241_300"], "n_o5": [">300"]}
for v, c in BD.items(): M[v] = b[c].sum(axis=1) * k
M["ans1k"] = n * k; M["mins1k"] = M.ans1k * M.talk / 60; M["calls1k"] = M.q * 1000 / M["list"]
M["u2"] = 100 * pd.read_csv("research/data/cbt_jun26/cbt_waiting_jun26_practice.csv").drop_duplicates("gp_code").set_index("gp_code").pct_u2_total
o = pd.read_parquet("research/data/panel/oc_daytime_2026-09.parquet").groupby("gp_code").TOTAL.sum(); M["oc"] = o / M["list"] * 1000
z = pd.read_csv("research/data/oc_suppliers_2026-10.csv").drop_duplicates("GP_CODE").set_index("GP_CODE").SUPPLIER.fillna("").str.upper(); M["sup"] = z
w = staff(W, 202609); M = M.join(XM).join(w); flow = [("practices with usable calls, Sep 2026", len(M))]
M = M[(M["list"] >= 1000) & M.oc.notna()].dropna(subset=["talk", "region"] + MIXV + ["clin_hc", "admin_hc"]); flow.append(("with list >=1,000, OC, covariates and workforce", len(M)))
for c in ("est", "dpc_nodata", "allprov"): M[c] = M[c].astype(bool)
M = M[~M.est]; flow.append(("staff figures not fully estimated by NHS England", len(M)))
M = M[plausible(M)]; flow.append(("plausible FTE and headcount", len(M)))
M = M[(M["list"] / M.patients - 1).abs() <= .1]; flow.append(("list within 10% of the workforce file's (drops mergers)", len(M)))
M["pcn"] = M.pcn.fillna("X" + M.index.to_series()); print(pd.DataFrame(flow).to_string(header=False)); pd.DataFrame(flow, columns=["step", "practices"]).to_csv(f"{OUT}/sample_flow.csv", index=False)
M["size"] = l2(M["list"]); M["oc100"] = M.oc.clip(upper=M.oc.quantile(.99)) / 100; M["oc100sq"] = M.oc100 ** 2
for g in ["clin", "admin", "gp", "nurse", "dpc", "creg", "cnod", "front", "anoe", "all"]:
    f, h = M[g + "_fte"].where(M[g + "_fte"] > 0), M[g + "_hc"].where(M[g + "_hc"] > 0)
    M["f_" + g] = l2(f / M["list"] * 1e4); M["h_" + g] = l2(h); M["r_" + g] = l2(h / f)       # FTE per patient, headcount, headcount per FTE
REG = dum(M.region); COV = pd.concat([M[MIXV + ["oc100", "oc100sq"]], REG], axis=1)
def X(S, cols, extra=()): return pd.concat([S[cols], COV.loc[S.index], *extra], axis=1)
M["three"] = M[["r_gp", "r_nurse", "r_dpc"]].notna().all(axis=1)
OUTC = ["talk", "over5", "under1", "ans1k", "mins1k", "calls1k", "ans", "aband", "callback", "u2"]
desc = M[["list", "clin_hc", "clin_fte", "gp_hc", "gp_fte", "nurse_hc", "nurse_fte", "dpc_hc", "dpc_fte", "admin_hc", "admin_fte", "oc"] + OUTC].assign(clin_ratio=M.clin_hc / M.clin_fte, admin_ratio=M.admin_hc / M.admin_fte, gp_ratio=M.gp_hc / M.gp_fte, nurse_ratio=M.nurse_hc / M.nurse_fte, dpc_ratio=M.dpc_hc / M.dpc_fte).replace(np.inf, np.nan).quantile([.1, .25, .5, .75, .9]).T.round(2)
desc.to_csv(f"{OUT}/descriptives.csv"); print(desc.to_string())
M["fifth"] = pd.qcut(M["list"], 5, labels=False) + 1
t = M.assign(cr=M.clin_hc / M.clin_fte, ar=M.admin_hc / M.admin_fte).groupby("fifth")[["list", "clin_hc", "clin_fte", "cr", "admin_hc", "admin_fte", "ar", "talk", "ans", "mins1k"]].median().round(2); t.to_csv(f"{OUT}/by_size_fifth.csv"); print(t.to_string())

# collinearity
co = M[["size", "f_clin", "f_admin", "h_clin", "h_admin", "r_clin", "r_admin", "oc100", "talk", "ans"]].corr().round(2); co.to_csv(f"{OUT}/correlations.csv"); print(co.to_string())
F1 = ["size", "f_admin", "f_clin"]; vr = []
for nm, c in {"headcount, FTE/patient, size": F1 + ["h_admin", "h_clin"], "headcount/FTE ratio, FTE/patient, size": F1 + ["r_admin", "r_clin"],
              "by group, ratio": ["size", "f_admin", "f_gp", "f_nurse", "f_dpc", "r_admin", "r_gp", "r_nurse", "r_dpc"]}.items():
    v = vif(X(M[M.three] if "group" in nm else M, c))[c]; vr += [dict(spec=nm, term=i, vif=round(j, 2)) for i, j in v.items()]
pd.DataFrame(vr).to_csv(f"{OUT}/vif.csv", index=False); print(pd.DataFrame(vr).to_string())
def resid(v, S, c): D = X(S, c); A = np.column_stack([np.ones(len(D)), D]); return S[v] - A @ np.linalg.lstsq(A, S[v], rcond=None)[0]
print("SD of log2 headcount left after FTE, size, covariates: clinical %.3f (raw %.3f), admin %.3f (raw %.3f)" % (resid("h_clin", M, F1 + ["h_admin"]).std(), M.h_clin.std(), resid("h_admin", M, F1 + ["h_clin"]).std(), M.h_admin.std()))
w0 = staff(W, 202509).reindex(M.index); print("ratio Sep 25 vs Sep 26 correlation: clinical", round(l2(w0.clin_hc / w0.clin_fte).corr(M.r_clin), 2), "admin", round(l2(w0.admin_hc / w0.admin_fte).corr(M.r_admin), 2))

# main models
rows = []
def run(S, model, cols, keep, outs=OUTC, extra=(), samp="all"):
    for v in outs:
        d = S[S[v].notna()]; D = X(d, cols, [e.loc[d.index] for e in extra]); D = D.loc[:, D.std() > 0]; bb, s, r = ols(d[v], D, d.pcn)
        for t in keep:
            m = 1 if t == "size" else P20 if t[:2] in ("h_", "r_", "f_") else 1
            rows.append(dict(sample=samp, n=len(d), outcome=v, model=model, term=t, per={"size": "doubling of list"}.get(t, "+20%" if m != 1 else "+1 unit"), est=bb[t] * m, lo=(bb[t] - 1.96 * s[t]) * m, hi=(bb[t] + 1.96 * s[t]) * m, sd=S[v].std(), r2=r))
def battery(S, samp):
    run(S, "0 covariates + OC", ["size"], ["size"], samp=samp); run(S, "1 + FTE", F1, F1, samp=samp)
    run(S, "2a + admin headcount", F1 + ["h_admin"], ["size", "h_admin"], samp=samp); run(S, "2b + clinical headcount", F1 + ["h_clin"], ["size", "h_clin"], samp=samp)
    run(S, "2c + both", F1 + ["h_admin", "h_clin"], F1 + ["h_admin", "h_clin"], samp=samp); run(S, "2c' both, as ratios", F1 + ["r_admin", "r_clin"], ["size", "r_admin", "r_clin"], samp=samp)
    run(S, "3 2c + calls per patient", F1 + ["h_admin", "h_clin", "calls1k"], ["h_admin", "h_clin"], [v for v in OUTC if v not in ("calls1k", "ans1k", "mins1k")], samp=samp)
    run(S, "4 2c + talk time", F1 + ["h_admin", "h_clin", "talk"], ["h_admin", "h_clin"], ["ans", "aband", "callback", "u2"], samp=samp)
    T = S[S.three]; FG = ["size", "f_admin", "h_admin", "f_gp", "f_nurse", "f_dpc"]
    for g in ("gp", "nurse", "dpc"): run(T, f"5 by group, {g} alone", FG + ["h_" + g], ["h_" + g], samp=samp)
    run(T, "5 by group, joint", FG + ["h_gp", "h_nurse", "h_dpc"], ["h_admin", "h_gp", "h_nurse", "h_dpc", "f_gp", "f_nurse", "f_dpc"], samp=samp)
battery(M, "all"); M["oct"] = pd.qcut(M.oc, 3, labels=False) + 1; LO = M[M.oct == 1]; print("low-OC third: OC up to", round(LO.oc.max()), "per 1,000 a month; n", len(LO)); battery(LO, "low OC (lowest third)")
battery(M[M.oct == 3], "high OC (highest third)")
R = pd.DataFrame(rows); R.round(3).to_csv(f"{OUT}/models.csv", index=False)
fmt = lambda d: d.apply(lambda r: f"{r.est:+.2f} ({r.lo:+.2f},{r.hi:+.2f})", axis=1)
for samp in R["sample"].unique():
    q = R[(R["sample"] == samp) & R.outcome.isin(["talk", "over5", "ans1k", "mins1k", "ans", "aband", "u2"])]; q = q.assign(c=fmt(q)); print("\n==", samp, q.n.max()); print(q.pivot_table(index=["model", "term"], columns="outcome", values="c", aggfunc="first").to_string())
# does the headcount effect differ by OC use or by size? joint sample interaction
ir = []
for v in ["talk", "ans", "mins1k"]:
    for by in ("oc100", "size"):
        D = X(M, F1 + ["h_admin", "h_clin"]); cen = M[by] - M[by].mean()
        for g in ("admin", "clin"): D[f"{g}_x"] = (M["r_" + g] - M["r_" + g].mean()) * cen
        bb, s, _ = ols(M[v], D, M.pcn); ir += [dict(outcome=v, by=by, term=g, est=bb[g + "_x"] * P20, lo=(bb[g + "_x"] - 1.96 * s[g + "_x"]) * P20, hi=(bb[g + "_x"] + 1.96 * s[g + "_x"]) * P20) for g in ("admin", "clin")]
pd.DataFrame(ir).round(3).to_csv(f"{OUT}/interactions.csv", index=False); print(pd.DataFrame(ir).round(2).to_string())

# calls of each length per 1,000 patients; adjusted means by fifth of clinical people per FTE
br = []
for v in BD:
    bb, s, _ = ols(M[v], X(M, F1 + ["h_admin", "h_clin"]), M.pcn)
    for t in ("h_admin", "h_clin", "size"): m = 1 if t == "size" else P20; br.append(dict(band=v, mean=M[v].mean(), term=t, est=bb[t] * m, lo=(bb[t] - 1.96 * s[t]) * m, hi=(bb[t] + 1.96 * s[t]) * m, pct=100 * bb[t] * m / M[v].mean()))
pd.DataFrame(br).round(3).to_csv(f"{OUT}/call_length_bands.csv", index=False); print(pd.DataFrame(br).round(3).to_string())
fr = []
for g, og in (("clin", "admin"), ("admin", "clin")):
    fq = pd.qcut(M["r_" + g], 5, labels=False) + 1; Z = X(M, F1 + ["r_" + og]); Z = Z - Z.mean(); D = pd.get_dummies(fq).astype(float)
    q = pd.DataFrame({"group": g, "fifth": range(1, 6), "people_per_fte": (2 ** M["r_" + g]).groupby(fq).median().values})
    for v in ["talk", "over5", "ans", "aband", "mins1k", "u2"]: i = M[v].notna(); q["adj_" + v] = np.linalg.lstsq(np.column_stack([D[i], Z[i]]), M.loc[i, v], rcond=None)[0][:5]
    fr.append(q)
pd.concat(fr).round(2).to_csv(f"{OUT}/by_ratio_fifth.csv", index=False); print(pd.concat(fr).round(2).to_string())

# how much of the size association remains: PCN bootstrap
rng = np.random.default_rng(1); grp = [np.asarray(v) for v in pd.Series(np.arange(len(M))).groupby(M.pcn.to_numpy()).apply(np.asarray)]
draws = [np.concatenate([grp[i] for i in rng.integers(0, len(grp), len(grp))]) for _ in range(500)]
MOD = {"covariates + OC": ["size"], "+ FTE": F1, "+ headcount per FTE (staff grow with list)": F1 + ["r_admin", "r_clin"], "+ headcount (same number of people)": F1 + ["h_admin", "h_clin"], "+ clinical headcount only": F1 + ["h_clin"], "+ admin headcount only": F1 + ["h_admin"]}
sr = []
for v in ["talk", "ans", "aband", "u2", "mins1k"]:
    d = M.reset_index(drop=True); cv = COV.reset_index(drop=True); y = d[v].to_numpy(float); okv = ~np.isnan(y); DD = {m: pd.concat([d[c], cv], axis=1) for m, c in MOD.items()}
    f = lambda i: {m: coef(y[i], D.iloc[i], None)["size"] for m, D in DD.items()}
    pt = f(np.flatnonzero(okv)); bs = pd.DataFrame([f(i[okv[i]]) for i in draws])
    for m in MOD:
        rem = 100 * bs[m] / bs["+ FTE"]; sr.append(dict(outcome=v, model=m, size=pt[m], lo=bs[m].quantile(.025), hi=bs[m].quantile(.975), pct_of_FTE_model=100 * pt[m] / pt["+ FTE"], pct_lo=rem.quantile(.025), pct_hi=rem.quantile(.975)))
SR = pd.DataFrame(sr).round(2); SR.to_csv(f"{OUT}/size_remaining.csv", index=False); print(SR.to_string())

# sensitivity of the headcount terms
M["f2c"] = M.f_clin ** 2; M["f2a"] = M.f_admin ** 2; M["s2"] = M["size"] ** 2; M["fcs"] = M.f_clin * M["size"]; M["fas"] = M.f_admin * M["size"]
wd = staff(W, 202603).reindex(M.index)
for g in ("clin", "admin"): M["d_f_" + g] = l2(wd[g + "_fte"] / M["list"] * 1e4); M["d_h_" + g] = l2(wd[g + "_hc"])
M["partner"] = np.nan; M["trainshare"] = 100 * (M.train_hc / M.clin_hc).fillna(0); M["hastrain"] = (M.train_hc > 0).astype(float)
B = F1 + ["h_admin", "h_clin"]; sv = M["sup"].fillna(""); single = ~sv.str.contains(",") & (sv != ""); tp = sv[single].value_counts(); single &= sv.isin(tp[tp >= 60].index)
OK = lambda c: M[c].notna().all(axis=1)
SENS = [("main", M, B, ()), ("+ calls per patient", M, B + ["calls1k"], ()), ("sub-ICB fixed effects", M, B, (dum(M.sub_icb),)), ("PCN fixed effects", M[M.groupby("pcn").pcn.transform("size") > 1], B, ("PCN",)),
        ("+ OC supplier (single supplier)", M[single], B, (dum(sv[single]).reindex(M.index).fillna(0),)), ("+ GP trainees present", M, B + ["hastrain", "trainshare"], ()),
        ("curved FTE and size", M, B + ["f2c", "f2a", "s2", "fcs", "fas"], ()), ("staff data fully provided", M[M.allprov], B, ()), ("DPC data present", M[~M.dpc_nodata], B, ()),
        ("workforce Mar 2026", M[OK(["d_f_clin", "d_h_clin", "d_f_admin", "d_h_admin"])], ["size", "d_f_admin", "d_f_clin", "d_h_admin", "d_h_clin"], ()),
        ("GPs without trainees or locums", M[OK(["h_creg", "f_creg"])], ["size", "f_admin", "f_creg", "h_admin", "h_creg"], ()), ("clinical without dispensers", M[OK(["h_cnod", "f_cnod"])], ["size", "f_admin", "f_cnod", "h_admin", "h_cnod"], ()),
        ("admin without cleaners/estates", M, ["size", "f_anoe", "f_clin", "h_anoe", "h_clin"], ()), ("reception + telephonists only", M[OK(["h_front", "f_front"])], ["size", "f_front", "f_clin", "h_front", "h_clin"], ()),
        ("lists 5,000-15,000", M[M["list"].between(5000, 15000)], B, ()), ("smaller half", M[M["list"] < M["list"].median()], B, ()), ("larger half", M[M["list"] >= M["list"].median()], B, ()),
        ("ratios trimmed to 1st-99th centile", M[M.r_clin.between(*M.r_clin.quantile([.01, .99])) & M.r_admin.between(*M.r_admin.quantile([.01, .99]))], B, ())]
sn = []
for nm, S, c, ex in SENS:
    for v in ["talk", "over5", "mins1k", "ans", "aband", "u2"]:
        d = S[S[v].notna()]; D = X(d, c, [e.loc[d.index] for e in ex if not isinstance(e, str)]); y = d[v]
        if nm.startswith("PCN"): D = D - D.groupby(d.pcn).transform("mean"); y = y - y.groupby(d.pcn).transform("mean")
        D = D.loc[:, D.std() > 1e-9]; bb, s, _ = ols(y, D, d.pcn)
        for t in [i for i in c if "h_" in i[:4]]: sn.append(dict(check=nm, n=len(d), outcome=v, staff="clinical" if any(i in t for i in ("clin", "creg", "cnod")) else "admin", est=bb[t] * P20, lo=(bb[t] - 1.96 * s[t]) * P20, hi=(bb[t] + 1.96 * s[t]) * P20))
# people per 10,000 instead of logs: +1 person per 10,000 patients at the same FTE
for v in ["talk", "over5", "mins1k", "ans", "aband", "u2"]:
    d = M[M[v].notna()]; Q = pd.DataFrame({f"{g}{s}": d[f"{g}_{s}"] / d["list"] * 1e4 for g in ("clin", "admin") for s in ("hc", "fte")}); bb, s, _ = ols(d[v], pd.concat([Q, X(d, ["size"])], axis=1), d.pcn)
    for g, nm in (("clinhc", "clinical"), ("adminhc", "admin")): sn.append(dict(check="linear: +1 person per 10,000 patients, same FTE", n=len(d), outcome=v, staff=nm, est=bb[g], lo=bb[g] - 1.96 * s[g], hi=bb[g] + 1.96 * s[g]))
SN = pd.DataFrame(sn).round(3); SN.to_csv(f"{OUT}/sensitivity.csv", index=False); print(SN.assign(c=fmt(SN)).pivot_table(index=["staff", "check", ], columns="outcome", values="c", aggfunc="first", sort=False).to_string())

# ------------------------------------------------------------------ within practice
OCM = pd.read_parquet("research/data/panel_merged.parquet", columns=["month", "gp_code", "oc_total"]).drop_duplicates(["month", "gp_code"])
def oc_month(m):
    f = f"research/data/panel/oc_daytime_{m}.parquet"
    return pd.read_parquet(f).groupby("gp_code").TOTAL.sum() if m >= "2026-06" else OCM[OCM.month == m].set_index("gp_code").oc_total
def wave(m, period, src=None):
    c = calls(m) if src is None else src; w = staff(W, period); d = c.join(w, how="inner"); d = d[plausible(d)].join(XM.region); d["oc"] = oc_month(m) / d.patients * 1000
    d["calls1k"] = d.q / d.patients * 1000; d["size"] = l2(d.patients); d["month"] = m
    for g in ("clin", "admin", "gp", "nurse", "dpc"): d["lh_" + g] = l2(d[g + "_hc"].where(d[g + "_hc"] > 0)); d["lf_" + g] = l2(d[g + "_fte"].where(d[g + "_fte"] > 0))
    return d.dropna(subset=["region", "oc"])
wr = []; WV = ["ans", "aband", "callback", "calls1k"]
def wadd(design, d, y, D, cl, terms, v):
    bb, s, _ = ols(y, D, cl)
    for t in terms: wr.append(dict(design=design, n=d, outcome=v, term=t, est=bb[t] * P20, lo=(bb[t] - 1.96 * s[t]) * P20, hi=(bb[t] + 1.96 * s[t]) * P20))
def change(name, A, B_, outs):
    J = A.join(B_, lsuffix="0", rsuffix="1", how="inner"); J = J[((J.patients1 / J.patients0 - 1).abs() <= .1) & (l2(J.q1 / J.q0).abs() <= 1) & ((J.ivr1 - J.ivr0).abs() <= 15)]
    D = pd.DataFrame({t: J[t + "1"] - J[t + "0"] for t in ["lh_clin", "lh_admin", "lf_clin", "lf_admin", "size"]}); D["oc"] = (J.oc1 - J.oc0).clip(-300, 300) / 100
    print(name, "n", len(J), "| headcount changed: clinical %.0f%%, admin %.0f%%" % (100 * (D.lh_clin != 0).mean(), 100 * (D.lh_admin != 0).mean()), "| SD of log2 change", D.std().round(3).to_dict())
    k = (D[["lh_clin", "lh_admin", "lf_clin", "lf_admin"]].abs() <= 1).all(axis=1); J, D = J[k], D[k]; low = J.oc0.rank(pct=True).le(1 / 3) & (J.oc1 - J.oc0).abs().le(20)
    for lab, i in (("", D.index), (", low and steady OC", D.index[low])):
        for v in outs: wadd(name + lab, len(i), J.loc[i, v + "1"] - J.loc[i, v + "0"], pd.concat([D.loc[i], dum(J.loc[i, "region0"])], axis=1), J.loc[i, "pcn1"].fillna("none"), ["lh_clin", "lh_admin", "lf_clin", "lf_admin"], v)
    G = pd.DataFrame({t: J[t + "1"] - J[t + "0"] for g in ("gp", "nurse", "dpc", "admin") for t in ("lh_" + g, "lf_" + g)}).assign(size=D["size"], oc=D.oc).dropna(); G = G[(G.abs() <= 1.5).all(axis=1)]
    for v in outs: wadd(name + ", by group", len(G), (J[v + "1"] - J[v + "0"])[G.index], pd.concat([G, dum(J.loc[G.index, "region0"])], axis=1), J.loc[G.index, "pcn1"].fillna("none"), ["lh_gp", "lh_nurse", "lh_dpc", "lh_admin"], v)
O24, O25, O26 = wave("2024-10", 202409), wave("2025-10", 202509), wave("2026-10", 202609)
change("Oct 2024 to Oct 2025 (staff Sep to Sep)", O24, O25, WV); change("Oct 2025 to Oct 2026 (staff Sep to Sep)", O25, O26, WV)
Q = pd.concat([wave(m, p) for m, p in [("2024-10", 202409), ("2025-01", 202412), ("2025-04", 202503), ("2025-07", 202506), ("2025-10", 202509), ("2026-01", 202512), ("2026-04", 202603), ("2026-10", 202609)]]).reset_index(names="gp_code")
for c in ("patients", "q"): r = Q[c] / Q.groupby("gp_code")[c].transform("median"); Q = Q[r.between(.9, 1.1) if c == "patients" else r.between(.5, 2)]
Q = Q[Q.groupby("gp_code").month.transform("size") >= 3]; Q["oc"] = Q.oc.clip(upper=500) / 100; Q["rm"] = Q.region + Q.month
def within(d, v):
    x = d[v].astype(float)
    for _ in range(60): x = x - x.groupby(d.gp_code).transform("mean"); x = x - x.groupby(d.rm).transform("mean")
    return x
for lab, d in (("", Q), (", low OC", Q[Q.groupby("gp_code").oc.transform("max") <= .75])):
    T = ["lh_clin", "lh_admin", "lf_clin", "lf_admin"]; D = pd.DataFrame({t: within(d, t) for t in T + ["size", "oc"]}); print("quarterly panel", lab, "practices", d.gp_code.nunique(), "rows", len(d), "within SD", D.std().round(3).to_dict())
    for v in WV: wadd("Panel of 8 months, practice fixed effects" + lab, d.gp_code.nunique(), within(d, v), D, d.gp_code, T, v)
# same practices, one October, between practices
d = O25; D = pd.concat([d[["lh_clin", "lh_admin", "lf_clin", "lf_admin", "size", "oc"]], dum(d.region), XM.loc[d.index, MIXV].fillna(0)], axis=1)
for v in WV: wadd("BETWEEN practices, Oct 2025, for comparison", len(d), d[v], D, d.pcn.fillna("none"), ["lh_clin", "lh_admin", "lf_clin", "lf_admin"], v)
if a.before and a.after:
    from phone_talk_change import load
    D25, D26 = wave("2025-10", 202509, load(a.before)), wave("2026-10", 202609, load(a.after)); DV = ["talk", "over5", "mins1k", "u2", "ans", "aband"]
    for d in (D25, D26): d["mins1k"] = d.q * d.ans / 100 * d.talk / 60 / d.patients * 1000
    change("By Durations, Oct 2025 to Oct 2026", D25, D26, DV)
    i = D25.index.intersection(D26.index); i = i[(D26.talk[i] - D25.talk[i]).abs() <= 60]; change("By Durations, talk change within 60 sec", D25.loc[i], D26.loc[i], DV)
    for lab, d in (("Oct 2025", D25), ("Oct 2026", D26)):
        D = pd.concat([d[["lh_clin", "lh_admin", "lf_clin", "lf_admin", "size", "oc"]].assign(oc2=d.oc ** 2 / 1000), dum(d.region), XM.loc[d.index, MIXV]], axis=1).dropna()
        for v in DV: wadd("BETWEEN practices, By Durations, " + lab, len(D), d.loc[D.index, v], D, d.pcn[D.index].fillna("none"), ["lh_clin", "lh_admin", "lf_clin", "lf_admin"], v)
else: print("No By Durations files given: change in talk time and 2-minute answering NOT tested")
WR = pd.DataFrame(wr).round(3); WR.to_csv(f"{OUT}/within_practice.csv", index=False); print(WR.assign(c=fmt(WR)).pivot_table(index=["design", "n", "term"], columns="outcome", values="c", aggfunc="first", sort=False).to_string())
