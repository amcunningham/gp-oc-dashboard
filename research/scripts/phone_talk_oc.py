"""
Is phone call length related to online consultation (OC) use? Cross-section Oct 2026 and change since Oct 2025.

    python research/scripts/phone_talk_oc.py --before "<By Durations - October 2025.zip>" --after "<... October 2026.zip>"

OC is all submissions in the month per 1,000 registered patients. Forms completed by receptionists for callers are not
in the published count (AMC, Dec 2026), so total triage cannot be measured directly. High OC use is taken as a
marker of practices where receptionists also complete forms by phone. Calls by length per
1,000 patients separate two explanations: fewer short calls (quick queries moved online) or more long calls
(staff taking histories by phone).
"""
import argparse, io, os, sys, zipfile
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from phone_staffing import MID
from phone_talk_change import load, ols, OUT
p = argparse.ArgumentParser(); p.add_argument("--before", required=True); p.add_argument("--after", required=True); a = p.parse_args()


def bands(path):
    fr = []
    with zipfile.ZipFile(path) as z:
        for n in z.namelist():
            if n.lower().endswith(".csv") and "unmapped" not in n.lower():
                x = pd.read_csv(io.BytesIO(z.read(n)), usecols=["Date", "PRACTICE_CODE", "Indicator", "Duration", "Value"]); fr.append(x[x.Indicator == "CBT007"])
    d = pd.concat(fr); d = d[pd.to_datetime(d.Date).dt.dayofweek < 5]
    b = d.pivot_table(index="PRACTICE_CODE", columns="Duration", values="Value", aggfunc="sum").reindex(columns=list(MID)).fillna(0) / d.Date.nunique()
    return pd.DataFrame({"under1": b[["0_10", "11_30", "31_60"]].sum(axis=1), "m1_2": b[["61_90", "91_120"]].sum(axis=1), "m2_3": b["121_180"], "m3_5": b[["181_240", "241_300"]].sum(axis=1), "over5n": b[">300"]})


A, B = load(a.before), load(a.after)
J = B.add_suffix("1").join(A.add_suffix("0"), how="left").join(bands(a.after))
J["list"] = pd.read_csv("research/data/list_jul26.csv").set_index("gp_code").iloc[:, 0]
H = pd.read_parquet("research/data/workforce_panel_rebuilt.parquet").sort_values("date"); H = H[H.date <= "2025-12-31"].groupby("prac").patients.last(); J["list0"] = H
o = pd.read_parquet("research/data/panel/oc_daytime_2026-10.parquet")
J["oc1"] = o.groupby("gp_code").TOTAL.sum(); J["clin"] = o.groupby("gp_code").CLINICAL.sum() / J.oc1
P = pd.read_parquet("research/data/panel_merged.parquet", columns=["month", "gp_code", "oc_total"])
J["oc0"] = P[P.month == "2025-10"].drop_duplicates("gp_code").set_index("gp_code").oc_total
m5 = pd.read_parquet("research/data/panel/oc_daytime_2026-05.parquet").groupby("gp_code").TOTAL.sum(); p5 = P[P.month == "2026-05"].drop_duplicates("gp_code").set_index("gp_code").oc_total
c = pd.concat([m5, p5], axis=1).dropna(); print("OC source check, May 2026: ratio of totals", round(c.iloc[:, 0].sum() / c.iloc[:, 1].sum(), 4), "corr", round(c.corr().iloc[0, 1], 4))
J["oc1"] = J.oc1 / J["list"] * 1000; J["oc0"] = J.oc0 / J.list0 * 1000
J["sup"] = pd.read_csv("research/data/oc_suppliers_2026-10.csv").drop_duplicates("GP_CODE").set_index("GP_CODE").SUPPLIER.fillna("").str.upper()
X = pd.read_parquet("research/data/xsec_master_2026.parquet").drop_duplicates("gp_code").set_index("gp_code")[["region", "imd_score", "pct65plus", "nonwhite_pct"]]
J = J.join(X); J["size"] = np.log2(J["list"])
k = 1000 / J["list"]; L = ["under1", "m1_2", "m2_3", "m3_5", "over5n"]
for v in L: J[v] = J[v] * k
J["calls1k"] = J.q1 * k; J["ans1k"] = J[L].sum(axis=1); J["mins1k"] = J.ans1k * J.talk1 / 60
MIX = ["imd_score", "pct65plus", "nonwhite_pct"]
C = J[(J["list"] >= 1000) & J.oc1.notna()].dropna(subset=["talk1", "size", "region", "calls1k"] + MIX).copy(); print("cross-section", len(C))
R = pd.get_dummies(C.region, drop_first=True).astype(float)
C["ocq"] = pd.qcut(C.oc1, 5, labels=False) + 1
Z = pd.concat([C[["size"] + MIX], R], axis=1); Zc = Z - Z.mean()
g = C.groupby("ocq")[["oc1", "list", "talk1"]].median().round(1); g.insert(0, "n", C.groupby("ocq").size())
D = pd.get_dummies(C.ocq).astype(float)
for v in ["talk1"] + L + ["ans1k", "mins1k", "u21"]:       # adjusted means at average size and mix
    M = np.column_stack([D, Zc]); b = np.linalg.lstsq(M.astype(float), C[v].to_numpy(float), rcond=None)[0]; g["adj_" + v] = b[:5].round(2)
g.to_csv(f"{OUT}/talk_by_oc_fifth.csv"); print(g.T.to_string())
rows = []
def add(name, y, W, S, i=0, scale=1):
    b, s, r = ols(S[y].to_numpy(float), W); rows.append(dict(model=name, n=len(S), outcome=y, coef=b[i] * scale, lo=(b[i] - 1.96 * s[i]) * scale, hi=(b[i] + 1.96 * s[i]) * scale, r2=r))
C["oc100"] = C.oc1.clip(upper=C.oc1.quantile(.99)) / 100
add("talk per +100 OC/1k/month, unadjusted", "talk1", C[["oc100"]], C)
W = pd.concat([C[["oc100"]], Z], axis=1); add("  + size, mix, region", "talk1", W, C)
add("  + calls per patient", "talk1", pd.concat([W, C[["calls1k"]]], axis=1), C)
S1 = C[~C["sup"].str.contains(",") & (C["sup"] != "")]; top = S1["sup"].value_counts(); S1 = S1[S1["sup"].isin(top[top >= 60].index)]
W1 = pd.concat([W.loc[S1.index], pd.get_dummies(S1["sup"], drop_first=True).astype(float)], axis=1); add("  + size, mix, region, OC supplier (single-supplier)", "talk1", W1.loc[:, W1.std() > 0], S1)
add("size: sec per doubling, mix+region", "talk1", Z, C); add("size: sec per doubling, + OC", "talk1", W, C, 1)
add("size: sec per doubling, + OC + calls per patient", "talk1", pd.concat([W, C[["calls1k"]]], axis=1), C, 1)
for v in ["u21", "ans1", "aband1"]:
    add("OC per +100, mix (no talk)", v, W, C); add("OC per +100, mix + talk", v, pd.concat([W, C[["talk1"]]], axis=1), C)
s = S1.groupby("sup").agg(n=("talk1", "size"), talk=("talk1", "median"), oc=("oc1", "median"), list=("list", "median")).round(0).sort_values("talk"); print(s.to_string())
K = C.dropna(subset=["talk0", "oc0", "list0"]).copy()
for v in ["talk", "ivr", "u2", "ans", "aband"]: K["d_" + v] = K[v + "1"] - K[v + "0"]
K["d_lq"] = np.log2(K.q1 / K.q0); K["d_oc"] = K.oc1 - K.oc0
allK = K; K = K[(abs(K["list"] / K.list0 - 1) <= .1) & (K.d_lq.abs() <= 1) & (K.d_ivr.abs() <= 15)]; print("change sample", len(allK), len(K), "| within 60s", (K.d_talk.abs() <= 60).sum())
bins = [-1e9, -20, 20, 50, 100, 1e9]; K = K.copy(); K["ob"] = pd.cut(K.d_oc, bins, labels=["fell >20", "-20 to +20", "+20 to +50", "+50 to +100", "rose >100"])
h = K.groupby("ob", observed=True).agg(n=("d_oc", "size"), oc0=("oc0", "median"), oc1=("oc1", "median"), d_talk=("d_talk", "mean"), med=("d_talk", "median"), se=("d_talk", "sem"), d_calls=("d_lq", lambda v: 100 * (2 ** v.mean() - 1)), d_u2=("d_u2", "mean")).round(2); h.to_csv(f"{OUT}/talk_change_by_oc_change.csv"); print(h.to_string())
for nm, S in [("all matched", allK), ("exclusions", K), ("exclusions, talk <=60s", K[K.d_talk.abs() <= 60])]:
    S = S.assign(doc=S.d_oc.clip(S.d_oc.quantile(.01), S.d_oc.quantile(.99)) / 100)
    add(f"CHANGE talk per +100 OC, {nm}", "d_talk", S[["doc"]], S); add(f"CHANGE + calls, {nm}", "d_talk", S[["doc", "d_lq"]], S)
T = pd.DataFrame(rows).round(2); T.to_csv(f"{OUT}/talk_oc_models.csv", index=False); print(T.to_string())
# adopters: calls of each length per 1,000 patients per weekday, before and after, against practices with steady OC
b0 = bands(a.before); K = K.join(b0.add_suffix("_b"), how="left")
for v in L: K[v + "_b"] = K[v + "_b"] / K.list0 * 1000
out = []
for nm in ["-20 to +20", "rose >100"]:
    S = K[K.ob == nm]
    for v in L:
        d = S[v] - S[v + "_b"]; out.append(dict(group=nm, n=len(S), band=v, before=S[v + "_b"].mean(), after=S[v].mean(), change=d.mean(), se=d.sem(), pct=100 * (S[v].mean() / S[v + "_b"].mean() - 1)))
    m0 = sum(S[v + "_b"] for v in L) * S.talk0 / 60; m1 = sum(S[v] for v in L) * S.talk1 / 60
    out.append(dict(group=nm, n=len(S), band="minutes", before=m0.mean(), after=m1.mean(), change=(m1 - m0).mean(), se=(m1 - m0).sem(), pct=100 * (m1.mean() / m0.mean() - 1)))
F = pd.DataFrame(out).round(2); F.to_csv(f"{OUT}/talk_bands_oc_adopters.csv", index=False); print(F.to_string())
