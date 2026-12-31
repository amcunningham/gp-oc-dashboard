"""
Are the number of different staff ROLES, or of GP PARTNERS, associated with phone performance beyond headcount and FTE?

    python research/scripts/phone_role_mix.py --src DIR --before "<By Durations - October 2025.zip>" --after "<... October 2026.zip>"

DIR holds GPWPracticeCSV.092025.zip and .092026.zip. Uses the sample, covariates and functions of phone_headcount.py
(everything above its "# main models" line). Roles = job titles in the workforce file with at least one person: GPs count as
one, plus each nurse and direct patient care title (clinical), and each admin title (admin). Trainee/apprentice
titles are left out. Output: research/data/phone_headcount/role_mix.csv
"""
import argparse, os, sys, tempfile, zipfile
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
p = argparse.ArgumentParser(); p.add_argument("--src", required=True); p.add_argument("--before", required=True); p.add_argument("--after", required=True); A_ = p.parse_args()
sys.argv = [sys.argv[0], "--out", tempfile.mkdtemp()]; __doc__ = None
_o = sys.stdout; sys.stdout = open(os.devnull, "w"); _src = open(os.path.join(os.path.dirname(__file__), "phone_headcount.py")).read()
exec(_src.split("# main models")[0]); sys.stdout = _o
from phone_talk_change import load
# wave() and its helpers come from the within-practice section
_w = _src.split("# ------------------------------------------------------------------ within practice")[1].split("wr = []")[0]; exec(_w)

def roles(mmyyyy):
    with zipfile.ZipFile(f"{A_.src}/GPWPracticeCSV.{mmyyyy}.zip") as f:
        n = next(x for x in f.namelist() if x.endswith("Detailed.csv")); d = pd.read_csv(f.open(n), encoding="utf-8-sig", low_memory=False).set_index("PRAC_CODE")
    t = [c for c in d if c.endswith("_HC") and not any(k in c for k in ("TRAINEE", "_APP_", "APPRENTICE"))]
    nu = [c for c in t if c.startswith("TOTAL_N_")]; dp = [c for c in t if c.startswith("TOTAL_DPC_") and c != "TOTAL_DPC_HC"]; ad = [c for c in t if c.startswith("TOTAL_ADMIN_") and c != "TOTAL_ADMIN_HC"]
    num = d[nu + dp + ad + ["TOTAL_GP_SEN_PTNR_HC", "TOTAL_GP_PTNR_PROV_HC", "TOTAL_GP_HC"]].apply(pd.to_numeric, errors="coerce").fillna(0)
    print(mmyyyy, "titles: nurse", len(nu), "DPC", len(dp), "admin", len(ad))
    return pd.DataFrame({"k_clin": 1 + (num[nu + dp] > 0).sum(axis=1), "k_admin": (num[ad] > 0).sum(axis=1), "partners": num.TOTAL_GP_SEN_PTNR_HC + num.TOTAL_GP_PTNR_PROV_HC})
R1, R0 = roles("092026"), roles("092025"); M = M.join(R1); T = ["k_clin", "k_admin", "partners"]
print(M[T].describe().loc[["mean", "std", "10%" if False else "25%", "50%", "75%"]].round(1).to_string()); print("by size fifth\n", M.groupby("fifth")[T].median().to_string())
print("correlation with log headcount/size\n", M[T + ["h_clin", "h_admin", "size"]].corr().round(2).loc[T].to_string()); B = F1 + ["h_admin", "h_clin"]
v = vif(X(M, B + T)); print("VIF", v[T].round(2).to_dict())
rows = []
def go(lab, d, y, D, cl, terms, o, scale=1):
    bb, s, _ = ols(y, D, cl)
    for t in terms: m = P20 if t[:2] in ("h_", "r_", "lh") else 1; rows.append(dict(design=lab, n=len(D), outcome=o, term=t, est=bb[t] * m, lo=(bb[t] - 1.96 * s[t]) * m, hi=(bb[t] + 1.96 * s[t]) * m))
O = ["talk", "over5", "mins1k", "ans", "aband", "u2"]
for o in O:
    d = M[M[o].notna()]
    go("1 roles and partners, FTE and size only", d, d[o], X(d, F1 + T), d.pcn, T, o)
    go("2 + headcounts", d, d[o], X(d, B + T), d.pcn, T + ["h_admin", "h_clin"], o)
    e = d[~d.dpc_nodata]; go("2, DPC data present", e, e[o], X(e, B + T), e.pcn, T, o)
    go("2, curved size, FTE and headcount", d, d[o], pd.concat([X(d, B + T), d[B].pow(2).add_suffix("_sq")], axis=1), d.pcn, T, o)
    sb = dum(d.sub_icb); D = pd.concat([X(d, B + T), sb], axis=1); go("2, within sub-ICB", d, d[o], D, d.pcn, T, o)
    c0 = coef(d[o], X(d, F1 + ["r_admin", "r_clin"]), None)["size"]; c1 = coef(d[o], X(d, F1 + ["r_admin", "r_clin"] + T), None)["size"]; print(f"size per doubling, {o}: {c0:.2f} -> {c1:.2f} with roles and partners")
D25, D26 = wave("2025-10", 202509, load(A_.before)).join(R0), wave("2026-10", 202609, load(A_.after)).join(R1)
for d in (D25, D26): d["mins1k"] = d.q * d.ans / 100 * d.talk / 60 / d.patients * 1000
J = D25.join(D26, lsuffix="0", rsuffix="1", how="inner"); J = J[((J.patients1 / J.patients0 - 1).abs() <= .1) & (l2(J.q1 / J.q0).abs() <= 1) & ((J.ivr1 - J.ivr0).abs() <= 15)]
D = pd.DataFrame({t: J[t + "1"] - J[t + "0"] for t in T + ["lh_clin", "lh_admin", "lf_clin", "lf_admin", "size"]}); D["oc"] = (J.oc1 - J.oc0).clip(-300, 300) / 100
k = (D[["lh_clin", "lh_admin", "lf_clin", "lf_admin"]].abs() <= 1).all(axis=1); J, D = J[k], D[k]; print("within: % of practices changing", (100 * (D[T] != 0).mean()).round().to_dict())
for o in O: go("Within practice, Oct 2025 to Oct 2026", J, J[o + "1"] - J[o + "0"], pd.concat([D, dum(J.region0)], axis=1), J.pcn1.fillna("none"), T, o)
Q = pd.DataFrame(rows).round(3); Q.to_csv("research/data/phone_headcount/role_mix.csv", index=False)
print(Q.assign(c=fmt(Q) if "fmt" in globals() else Q.apply(lambda r: f"{r.est:+.2f} ({r.lo:+.2f},{r.hi:+.2f})", axis=1)).pivot_table(index=["design", "n", "term"], columns="outcome", values="c", aggfunc="first", sort=False).fillna("").to_string())
