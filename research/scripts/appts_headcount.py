"""
Do practices with more staff, or more kinds of staff, deliver fewer appointments for the same FTE and list size?

    python research/scripts/appts_headcount.py [--gpad research/data/gpad_crosstab_sep26.zip --src DIR]

--gpad and --src (DIR holds GPWPracticeCSV.092025.zip and .092026.zip) rebuild the committed extracts; without them the extracts are used.
Outcome is log(appointments in the month), with log FTE, log list size and log headcount on the right-hand side, so a headcount
coefficient is the % difference in appointments PER FTE. Modelling appointments / FTE directly would build in a spurious
association whenever FTE is misrecorded. Cross-section: September 2026 appointments, OC and workforce. Within practice:
appointments in each workforce census month, Sep 2024 - Mar 2026 (panel_merged) and Sep 2026.
Appointments are entries in practice appointment books (all statuses). "Other practice staff" can include PCN-employed
staff who are NOT in practice FTE, so GP appointments against GP FTE is the cleanest pairing.
Functions and covariates come from phone_headcount.py. SEs clustered by PCN. Outputs: research/data/appts_headcount/
"""
import argparse, os, sys, tempfile, zipfile
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__)); HERE = os.path.dirname(__file__)
p = argparse.ArgumentParser(); p.add_argument("--gpad"); p.add_argument("--src"); AR = p.parse_args(); sys.argv = sys.argv[:1] + ["--out", tempfile.mkdtemp()]
exec(open(os.path.join(HERE, "phone_headcount.py")).read().split("# ------------------------------------------------------------------ cross-section")[0].split('"""', 2)[2])
OUT = "research/data/appts_headcount"; os.makedirs(OUT, exist_ok=True); FA, FR = f"{OUT}/gpad_practice_sep26.csv", f"{OUT}/roles_sep26.csv"
if AR.gpad:
    import duckdb
    with tempfile.TemporaryDirectory() as t, zipfile.ZipFile(AR.gpad) as z:
        ns = [n for n in z.namelist() if n.endswith("Sep_26.csv")]; [z.extract(n, t) for n in ns]; fs = [os.path.join(t, n) for n in ns]
        duckdb.connect().execute(f"""select GP_CODE gp_code, sum(n) total, sum(case when h='GP' then n else 0 end) gp, sum(case when h='Other Practice staff' then n else 0 end) other,
          sum(case when h='GP' and c='Clinical Triage' then n else 0 end) gp_triage, sum(case when h='GP' and m in ('Face-to-Face','Home Visit') then n else 0 end) gp_f2f,
          sum(case when h='GP' and s='Attended' then n else 0 end) gp_att, sum(case when c='Clinical Triage' then n else 0 end) triage
          from (select GP_CODE, HCP_TYPE h, APPT_MODE m, NATIONAL_CATEGORY c, APPT_STATUS s, cast(COUNT_OF_APPOINTMENTS as bigint) n from read_csv({fs!r}, all_varchar=true, quote='"', escape='"')) group by 1 order by 1""").df().astype({k: int for k in ["total", "gp", "other", "gp_triage", "gp_f2f", "gp_att", "triage"]}).to_csv(FA, index=False)
if AR.src:
  for yr in ("25", "26"):
    with zipfile.ZipFile(f"{AR.src}/GPWPracticeCSV.0920{yr}.zip") as f:
        d = pd.read_csv(f.open(next(x for x in f.namelist() if x.endswith("Detailed.csv"))), encoding="utf-8-sig", low_memory=False).set_index("PRAC_CODE")
    t = [c for c in d if c.endswith("_HC") and not any(k in c for k in ("TRAINEE", "_APP_", "APPRENTICE"))]; g = lambda pre, tot: [c for c in t if c.startswith(pre) and c != tot]
    num = d[g("TOTAL_N_", "") + g("TOTAL_DPC_", "TOTAL_DPC_HC") + g("TOTAL_ADMIN_", "TOTAL_ADMIN_HC") + ["TOTAL_GP_SEN_PTNR_HC", "TOTAL_GP_PTNR_PROV_HC"]].apply(pd.to_numeric, errors="coerce").fillna(0)
    pd.DataFrame({"k_clin": 1 + (num[g("TOTAL_N_", "") + g("TOTAL_DPC_", "TOTAL_DPC_HC")] > 0).sum(axis=1), "k_admin": (num[g("TOTAL_ADMIN_", "TOTAL_ADMIN_HC")] > 0).sum(axis=1),
                  "partners": num.TOTAL_GP_SEN_PTNR_HC + num.TOTAL_GP_PTNR_PROV_HC}).astype(int).rename_axis("gp_code").to_csv(FR.replace("26.csv", yr + ".csv"))
P100 = lambda b, m: 100 * (np.exp(b * m) - 1)
def ng(w):
    for s in ("hc", "fte"): w["ngp_" + s] = w["nurse_" + s] + w["dpc_" + s]
    return w
def logs(d, gs, per=None):
    for g in gs: d["h_" + g] = l2(d[g + "_hc"].where(d[g + "_hc"] > 0)); d["f_" + g] = l2(d[g + "_fte"].where(d[g + "_fte"] > 0))
    return d

A = pd.read_csv(FA).set_index("gp_code"); M = A.join(ng(staff(W, 202609)), how="inner").join(XM).join(pd.read_csv(FR).set_index("gp_code")); flow = [("practices with appointments and workforce, Sep 2026", len(M))]
M["list"] = M.patients; o = pd.read_parquet("research/data/panel/oc_daytime_2026-09.parquet").groupby("gp_code").TOTAL.sum(); M["oc"] = o / M["list"] * 1000
M = M.dropna(subset=["oc", "region", "clin_hc", "admin_hc"] + MIXV); flow.append(("with OC, covariates and complete staff groups", len(M)))
for c in ("est", "dpc_nodata", "allprov"): M[c] = M[c].astype(bool)
M = M[plausible(M) & (M.gp_fte > 0) & (M.ngp_fte > 0)]; flow.append(("plausible FTE and headcount", len(M)))
def sane(d): return (d.gp / d.gp_fte).between(50, 1500) & (d.total / d["list"] * 1000).between(100, 2000) & ((d.total - d.gp) / d.ngp_fte).between(20, 5000)
RAW = M.copy(); M = M[sane(M)].copy(); flow.append(("plausible appointments per FTE and per patient", len(M))); pd.DataFrame(flow, columns=["step", "practices"]).to_csv(f"{OUT}/sample_flow.csv", index=False); print(pd.DataFrame(flow).to_string(header=False))
M["pcn"] = M.pcn.fillna("X" + M.index.to_series()); M["size"] = l2(M["list"]); M["oc100"] = M.oc.clip(upper=M.oc.quantile(.99)) / 100; M["oc100sq"] = M.oc100 ** 2; M["gp_notri"] = M.gp - M.gp_triage
M["nadm_fte"] = M.ngp_fte + M.admin_fte; M["nadm_hc"] = M.ngp_hc + M.admin_hc; M = logs(M, ["clin", "admin", "gp", "ngp", "nurse", "dpc", "gpreg", "nadm", "all"])
COV = pd.concat([M[MIXV + ["oc100", "oc100sq"]], dum(M.region)], axis=1); LAB = {"gp": "GP appointments", "gp_notri": "GP, no triage", "gp_f2f": "GP face to face/visits", "other": "other-staff appointments", "total": "all appointments"}
desc = M.assign(gp_per_fte=M.gp / M.gp_fte, other_per_fte=M.other / M.ngp_fte, total_per_clin_fte=M.total / M.clin_fte, total_per_1k=M.total / M["list"] * 1000, gp_per_1k=M.gp / M["list"] * 1000, gp_people_per_fte=M.gp_hc / M.gp_fte, triage_pct_gp=100 * M.gp_triage / M.gp)
M["fifth"] = desc["fifth"] = pd.qcut(M["list"], 5, labels=False) + 1; q = ["list", "gp_hc", "gp_fte", "gp_people_per_fte", "ngp_hc", "ngp_fte", "k_clin", "gp_per_fte", "other_per_fte", "total_per_clin_fte", "gp_per_1k", "total_per_1k", "triage_pct_gp"]
desc[q].quantile([.1, .25, .5, .75, .9]).T.round(1).to_csv(f"{OUT}/descriptives.csv"); desc.groupby("fifth")[q].median().round(2).to_csv(f"{OUT}/by_size_fifth.csv"); print(desc.groupby("fifth")[q].median().round(2).to_string())
rows = []
def run(S, model, cols, keep, outs, extra=(), samp="all", store=rows):
    D0 = pd.concat([S[cols], COV.loc[S.index], *[e.loc[S.index] for e in extra]], axis=1); D0 = D0.loc[:, D0.std() > 1e-9]
    for v in outs:
        i = (S[v] > 0) & D0.notna().all(axis=1); y = np.log(S.loc[i, v]); D = D0[i]
        if model.startswith("within PCN"): D = D - D.groupby(S.pcn[i]).transform("mean"); y = y - y.groupby(S.pcn[i]).transform("mean"); D = D.loc[:, D.std() > 1e-9]
        b, s, r = ols(y, D, S.pcn[i])
        for t in keep:
            m, per = (1, "doubling of list") if t == "size" else (P20, "+20%") if t[:2] in ("h_", "f_") else (l2(1.1), "+10%") if t[:3] == "lk_" else (1, "+1")
            store.append(dict(sample=samp, n=int(i.sum()), outcome=v, model=model, term=t, per=per, pct=P100(b[t], m), lo=P100(b[t] - 1.96 * s[t], m), hi=P100(b[t] + 1.96 * s[t], m), r2=r))
G = ["f_gp", "f_ngp", "f_admin"]; H = ["h_gp", "h_ngp", "h_admin"]; K = ["k_clin", "k_admin", "partners"]; C2 = ["f_clin", "f_admin"]; ALL = list(LAB)
def battery(S, samp):
    run(S, "0 size and FTE", ["size"] + G, ["size"] + G, ALL, samp=samp); run(S, "1 all clinical and admin", ["size"] + C2 + ["h_clin", "h_admin"], C2 + ["h_clin", "h_admin"], ["total"], samp=samp)
    for h in H: run(S, f"2 {h} alone", ["size"] + G + [h], [h], ALL, samp=samp)
    run(S, "3 headcounts jointly", ["size"] + G + H, ["size"] + G + H, ALL, samp=samp); run(S, "4 + roles and partners", ["size"] + G + H + K, H + K, ALL, samp=samp)
    T = S[S.dpc_hc > 0]; run(T, "5 GPs, nurses, DPC", ["size", "f_gp", "f_nurse", "f_dpc", "f_admin", "h_gp", "h_nurse", "h_dpc", "h_admin"], ["h_gp", "h_nurse", "h_dpc", "h_admin"], ALL, samp=samp)
battery(M, "all"); th = pd.qcut(M.oc, 3, labels=False); battery(M[th == 0], "low OC (lowest third)"); battery(M[th == 2], "high OC (highest third)")
# as Dobson et al. framed it, GP appointments per GP FTE: +10% other staff per GP, and +10% kinds of staff
M["types"] = M.k_clin + M.k_admin; M["lk_types"] = l2(M.types); M["lk_staff"] = l2(M.nadm_fte); run(M, "6 staff FTE v staff types", ["size", "f_gp", "lk_staff", "lk_types"], ["lk_staff", "lk_types"], ["gp", "gp_notri", "gp_f2f"])
R = pd.DataFrame(rows).round(3); R.to_csv(f"{OUT}/models.csv", index=False); fm = lambda d: d.apply(lambda r: f"{r.pct:+.1f} ({r.lo:+.1f},{r.hi:+.1f})", axis=1); pv = lambda d, ix: print(d.assign(c=fm(d)).pivot_table(index=ix, columns="outcome", values="c", aggfunc="first", sort=False).fillna("").to_string())
for s in R["sample"].unique(): print("\n==", s); pv(R[R["sample"] == s], ["model", "n", "term"])
X_ = pd.concat([M[["size"] + G + H + K], COV], axis=1); v = vif(X_).round(1)[["size"] + G + H + K]; v.rename("vif").to_csv(f"{OUT}/vif.csv"); print("VIF", v.to_dict())

# sensitivity. Noise in FTE would make headcount stand in for true hours, so also average FTE and headcount over three censuses
av = {s: ng(staff(W, s)).reindex(M.index) for s in (202512, 202603, 202609)}
for g in ("gp", "ngp", "admin"):
    for s in ("fte", "hc"): x = pd.concat([d[f"{g}_{s}"] for d in av.values()], axis=1); M[f"{'f' if s == 'fte' else 'h'}_{g}_av"] = l2(x.mean(axis=1, skipna=False).where(lambda z: z > 0))
M["trainfte"] = (M.gp_fte - M.gpfq_fte) / M.gp_fte; M["trainhc"] = M.train_hc; base = ["size"] + G + H + K; sq = (M[["size"] + G + H] - M[["size"] + G + H].mean()).pow(2).add_suffix("_sq"); sn = []; SO = ["gp", "gp_notri", "gp_f2f", "other", "total"]; keep = H + K
sup = pd.read_csv("research/data/oc_suppliers_2026-10.csv").drop_duplicates("GP_CODE").set_index("GP_CODE").SUPPLIER.fillna("").str.upper().reindex(M.index).fillna("").str.split(",").str[0]; sup = sup.where(sup.map(sup.value_counts()) >= 60, "OTHER")
def sen(nm, S, c, k, ex=()): run(S, nm, c, k, SO, ex, store=sn)
sen("main", M, base, keep); sen("list size left out", M, base[1:], keep); sen("OC supplier added", M, base, keep, (dum(sup),)); sen("sub-ICB fixed effects", M, base, keep, (dum(M.sub_icb),)); sen("within PCN", M[M.groupby("pcn").pcn.transform("size") > 1], base, keep)
sen("curved size, FTE, headcount", M, base, keep, (sq,)); sen("trainee share of GP FTE and trainee numbers added", M, base + ["trainfte", "trainhc"], keep)
sen("qualified GPs without locums, trainee share added", M, ["size", "f_gpreg", "f_ngp", "f_admin", "h_gpreg", "h_ngp", "h_admin", "trainfte", "trainhc"] + K, ["h_gpreg", "h_ngp", "h_admin"] + K); sen("staff data fully provided", M[M.allprov], base, keep); sen("FTE and headcount averaged over 3 censuses", M, ["size"] + [i + "_av" for i in G + H] + K, [i + "_av" for i in H] + K)
sen("lists 5,000-15,000", M[M["list"].between(5000, 15000)], base, keep); sen("smaller half", M[M["list"] < M["list"].median()], base, keep); sen("larger half", M[M["list"] >= M["list"].median()], base, keep)
SN = pd.DataFrame(sn).round(3); SN["term"] = SN.term.str.replace("_av", "").str.replace("gpreg", "gp"); SN.to_csv(f"{OUT}/sensitivity.csv", index=False); print("\n== sensitivity")
for t in keep: print(t); pv(SN[SN.term == t], ["model", "n"])

# within practice
PM = pd.read_parquet("research/data/panel_merged.parquet", columns=["month", "gp_code", "total", "gp", "oc_total"]).drop_duplicates(["month", "gp_code"])
def wave(m, per):
    d = (A[["total", "gp"]].assign(oc_total=o) if m == "2026-09" else PM[PM.month == m].set_index("gp_code")[["total", "gp", "oc_total"]]).join(ng(staff(W, per)), how="inner").join(XM.region)
    d["list"] = d.patients; d["oth"] = d.total - d.gp; d = d[plausible(d) & (d.gp_fte > 0) & (d.ngp_fte > 0) & (d.gp > 0) & (d.oth > 0)]; d = d[sane(d)]; d["size"] = l2(d.patients); d["oc"] = (d.oc_total / d.patients * 1000).clip(upper=500) / 100; d["month"] = m; d["tr"] = (d.gp_fte - d.gpfq_fte) / d.gp_fte
    return logs(d, ["gp", "ngp", "admin"]).dropna(subset=["oc", "region"] + G + H)
wr = []; CO = G + H + ["size", "oc", "tr"]
def add(lab, n, y, D, cl, v):
    b, s, _ = ols(y, D, cl)
    for t in G + H: wr.append(dict(design=lab, n=n, outcome=v, term=t, pct=P100(b[t], P20), lo=P100(b[t] - 1.96 * s[t], P20), hi=P100(b[t] + 1.96 * s[t], P20)))
WM = [("2024-09", 202409), ("2024-12", 202412), ("2025-03", 202503), ("2025-06", 202506), ("2025-09", 202509), ("2025-12", 202512), ("2026-03", 202603), ("2026-09", 202609)]; WV = {m: wave(m, q_) for m, q_ in WM}
for a_, b_ in (("2024-09", "2025-09"), ("2025-09", "2026-09")):
    J = WV[a_].join(WV[b_], lsuffix="0", rsuffix="1", how="inner"); J = J[(J.patients1 / J.patients0 - 1).abs() <= .1]; D = pd.DataFrame({t: J[t + "1"] - J[t + "0"] for t in CO}); Y = {v: np.log(J[v + "1"] / J[v + "0"]) for v in ("gp", "oth", "total")}
    k = (D[G + H].abs() <= 1).all(axis=1) & (pd.DataFrame(Y).abs() <= np.log(2)).all(axis=1); low = J.oc0.le(.75) & J.oc1.le(.75)
    for lab, i in (("", k), (", low OC", k & low)): [add(f"{a_} to {b_}{lab}", int(i.sum()), Y[v][i], pd.concat([D[i], dum(J.region0[i])], axis=1), J.pcn1[i].fillna("none"), v) for v in Y]
Q = pd.concat(WV.values()).reset_index(names="gp_code"); Q = Q[(Q.patients / Q.groupby("gp_code").patients.transform("median")).between(.9, 1.1)]
for v in ("gp", "oth", "total"): Q = Q[(Q[v] / Q.groupby("gp_code")[v].transform("median")).between(.5, 2)]
Q = Q[Q.groupby("gp_code").month.transform("size") >= 3]; Q["rm"] = Q.region + Q.month
def dem(d, x):
    x = x.astype(float)
    for _ in range(40): x = x - x.groupby(d.gp_code).transform("mean"); x = x - x.groupby(d.rm).transform("mean")
    return x
for lab, d in (("", Q), (", low OC", Q[Q.groupby("gp_code").oc.transform("max") <= .75])):
    D = pd.DataFrame({t: dem(d, d[t]) for t in CO}); [add("8 census months, practice fixed effects" + lab, d.gp_code.nunique(), dem(d, np.log(d[v])), D, d.gp_code, v) for v in ("gp", "oth", "total")]
d = WV["2026-09"]; D = pd.concat([d[CO], dum(d.region), XM.loc[d.index, MIXV].fillna(0)], axis=1); [add("BETWEEN practices, Sep 2026, same variables", len(d), np.log(d[v]), D, d.pcn.fillna("none"), v) for v in ("gp", "oth", "total")]
WR = pd.DataFrame(wr).round(3); WR.to_csv(f"{OUT}/within_practice.csv", index=False); print("\n== within"); pv(WR, ["design", "n", "term"])

# roles and partners, Sep 2025 to Sep 2026
r5, r6 = (pd.read_csv(FR.replace("26.csv", y + ".csv")).set_index("gp_code") for y in ("25", "26")); xr = []
J = WV["2025-09"].join(WV["2026-09"], lsuffix="0", rsuffix="1", how="inner"); J = J[(J.patients1 / J.patients0 - 1).abs() <= .1]; D = pd.DataFrame({t: J[t + "1"] - J[t + "0"] for t in CO}).join((r6 - r5)[K]); Y = pd.DataFrame({v: np.log(J[v + "1"] / J[v + "0"]) for v in ("gp", "oth", "total")})
k = (D[G + H].abs() <= 1).all(axis=1) & (Y.abs() <= np.log(2)).all(axis=1) & D[K].notna().all(axis=1); print("\n% changing number of roles", (100 * (D.loc[k, K] != 0).mean()).round().to_dict())
def put(lab, n, v, b, s, ts, m=1):
    for t in ts: xr.append(dict(design=lab, n=n, outcome=v, term=t, pct=P100(b[t], m), lo=P100(b[t] - 1.96 * s[t], m), hi=P100(b[t] + 1.96 * s[t], m)))
for v in Y: b, s, _ = ols(Y[v][k], pd.concat([D[k], dum(J.region0[k])], axis=1), J.pcn1[k].fillna("none")); put("one more, Sep 2025 to Sep 2026", int(k.sum()), v, b, s, K)
# size: per doubling of list with STAFF PER PATIENT held constant, then people per FTE, then roles and partners
Z = M.copy()
for g in ("gp", "ngp", "admin"): Z["pp_" + g] = Z["f_" + g] - Z["size"]; Z["r_" + g] = Z["h_" + g] - Z["f_" + g]
PP, RR = [f"pp_{g}" for g in ("gp", "ngp", "admin")], [f"r_{g}" for g in ("gp", "ngp", "admin")]
for v in ("gp", "gp_notri", "gp_f2f", "other", "total"):
    for lab, c in (("size, FTE per patient fixed", PP), ("+ people per FTE", PP + RR), ("+ roles and partners", PP + RR + K)):
        i = Z[v] > 0; b, s, _ = ols(np.log(Z.loc[i, v]), pd.concat([Z.loc[i, ["size"] + c], COV[i]], axis=1), Z.pcn[i]); b["size"] -= np.log(2); put(lab + " (appointments per patient, per doubling)", int(i.sum()), v, b, s, ["size"])
# attended only; and the outlier filter on appointments per FTE removed
i = M.gp_att > 0; b, s, _ = ols(np.log(M.gp_att[i]), pd.concat([M.loc[i, base], COV[i]], axis=1), M.pcn[i]); put("GP appointments attended", int(i.sum()), "gp", b, s, H, P20); put("GP appointments attended", int(i.sum()), "gp", b, s, K)
U = RAW[(RAW.gp > 0)].copy(); U["pcn"] = U.pcn.fillna("X" + U.index.to_series()); U["size"] = l2(U["list"]); U["oc100"] = U.oc.clip(upper=U.oc.quantile(.99)) / 100; U["oc100sq"] = U.oc100 ** 2; U = logs(U, ["gp", "ngp", "admin"])
for v in ("gp", "total"): b, s, _ = ols(np.log(U[v]), pd.concat([U[base + MIXV + ["oc100", "oc100sq"]], dum(U.region)], axis=1), U.pcn); put("no outlier filter", len(U), v, b, s, H, P20); put("no outlier filter", len(U), v, b, s, K)
XR = pd.DataFrame(xr).round(3); XR.to_csv(f"{OUT}/size_roles_extra.csv", index=False); pv(XR, ["design", "n", "term"])
print("elasticities: +10% GP FTE goes with % GP appointments", R[(R["sample"] == "all") & (R.model == "0 size and FTE") & (R.outcome == "gp")][["term", "per", "pct", "lo", "hi"]].to_string())
