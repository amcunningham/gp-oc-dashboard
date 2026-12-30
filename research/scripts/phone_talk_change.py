"""
Did practices whose calls got longer also get slower at answering? October 2025 to October 2026.

    python research/scripts/phone_talk_change.py --before "<By Durations - October 2025.zip>" --after "<... October 2026.zip>"

Weekday calls. First differences within practice, so anything fixed about a practice drops out. Main sample
leaves out practices that look merged or re-plumbed (list size changed >10%; calls reaching staff per weekday
changed by more than half or double; share ended in the menu moved >15 points; or an average talk time
change >60 seconds), because a new phone system can change every measure at once. "All" keeps them.
"""
import argparse, io, os, sys, zipfile
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from phone_staffing import MID
OUT = "research/data/phone_staffing_sep26"
U2 = ["0", "1_30", "31_60", "61_90", "91_120"]


def load(path):
    fr = []
    with zipfile.ZipFile(path) as z:
        for n in z.namelist():
            if n.lower().endswith(".csv") and "unmapped" not in n.lower():
                fr.append(pd.read_csv(io.BytesIO(z.read(n)), usecols=["Date", "PRACTICE_CODE", "Indicator", "Duration", "Value"]))
    d = pd.concat(fr); d["Date"] = pd.to_datetime(d.Date); d = d[d.Date.dt.dayofweek < 5]
    nd = d.Date.nunique()
    I = d.groupby(["PRACTICE_CODE", "Indicator"]).Value.sum().unstack(fill_value=0)
    t = d[d.Indicator == "CBT007"]; assert set(t.Duration) <= set(MID), set(t.Duration)
    b = t.pivot_table(index="PRACTICE_CODE", columns="Duration", values="Value", aggfunc="sum").reindex(columns=list(MID)).fillna(0)
    w = d[d.Indicator == "CBT003"]
    q = I.CBT003 + I.CBT004 + I.CBT005
    M = pd.DataFrame({"inb": I.CBT001, "answered": I.CBT003, "q": q / nd, "ivr": 100 * I.CBT002 / I.CBT001,
        "u2": 100 * w[w.Duration.isin(U2)].groupby("PRACTICE_CODE").Value.sum() / I.CBT003,
        "ans": 100 * I.CBT003 / q, "aband": 100 * I.CBT004 / q, "callback": 100 * I.CBT005 / q,
        "talk": (b * pd.Series(MID)).sum(axis=1) / b.sum(axis=1), "over5": 100 * b[">300"] / b.sum(axis=1)})
    print(os.path.basename(path)[-20:], "weekdays", nd, d.Date.min().date(), d.Date.max().date(), "practices", len(M),
          "| CBT007/CBT003", round(I.CBT007.sum() / I.CBT003.sum(), 4), "| parts/inbound", round((I.CBT002.sum() + I.CBT003.sum() + I.CBT004.sum() + I.CBT005.sum()) / I.CBT001.sum(), 4),
          "\n   talk bands", (b.sum() / b.sum().sum()).round(3).to_dict())
    return M[(M.inb >= 200) & (M.answered >= 200) & (q > .05 * M.inb)]


def ols(y, A):
    A = np.column_stack([np.ones(len(A)), np.asarray(A, float)]); X = np.linalg.inv(A.T @ A); b = X @ A.T @ y; e = y - A @ b
    V = X @ ((A * e[:, None] ** 2).T @ A) @ X * len(y) / (len(y) - A.shape[1])
    return b[1:], np.sqrt(np.diag(V))[1:], 1 - e.var() / y.var()


def main():
    p = argparse.ArgumentParser(); p.add_argument("--before", required=True); p.add_argument("--after", required=True); a = p.parse_args()
    A, B = load(a.before), load(a.after)
    J = A.join(B, lsuffix="0", rsuffix="1", how="inner")
    X = pd.read_parquet("research/data/xsec_master_2026.parquet").drop_duplicates("gp_code").set_index("gp_code")[["region", "imd_score", "pct65plus", "nonwhite_pct"]]
    H = pd.read_parquet("research/data/workforce_panel_rebuilt.parquet").sort_values("date")
    H = H[H.date <= "2025-12-31"].groupby("prac").patients.last()
    J["list"] = pd.read_csv("research/data/list_jul26.csv").set_index("gp_code").iloc[:, 0]; J["list0"] = H
    J = J.join(X).dropna(); J = J[J["list"] >= 1000]
    for v in ["u2", "ans", "aband", "callback", "talk", "over5", "ivr"]: J["d_" + v] = J[v + "1"] - J[v + "0"]
    J["d_lq"] = np.log2(J.q1 / J.q0); J["size"] = np.log2(J["list"]); J["d30"] = J.d_talk / 30
    J["ok"] = (abs(J["list"] / J.list0 - 1) <= .1) & (J.d_lq.abs() <= 1) & (J.d_ivr.abs() <= 15) & (J.d_talk.abs() <= 60)
    K = J[J.ok].copy()
    print("matched", len(J), "main sample", len(K))
    print("medians before/after\n", pd.DataFrame({v: [K[v + "0"].median(), K[v + "1"].median(), K["d_" + v].median(), K["d_" + v].std()] for v in ["talk", "over5", "u2", "ans", "aband", "ivr"]}, index=["2025", "2026", "median change", "sd change"]).round(1).to_string())
    print("Oct 25 vs Oct 26 correlation:", {v: round(K[v + "0"].corr(K[v + "1"]), 2) for v in ["talk", "u2", "ans", "aband"]})
    K["tq"] = pd.qcut(K.d_talk, 5, labels=False) + 1
    f = K.groupby("tq").agg(n=("d_talk", "size"), d_talk=("d_talk", "median"), d_u2=("d_u2", "mean"), d_ans=("d_ans", "mean"), d_aband=("d_aband", "mean"), d_calls=("d_lq", lambda s: 100 * (2 ** s.mean() - 1))).round(2)
    f.to_csv(f"{OUT}/talk_change_fifths.csv"); print(f.to_string())
    K["sq"] = pd.qcut(K["list"], 5, labels=False) + 1
    g = K.groupby("sq").agg(n=("list", "size"), list=("list", "median"), talk0=("talk0", "median"), talk1=("talk1", "median"), u20=("u20", "median"), u21=("u21", "median"), d_talk=("d_talk", "mean"), d_u2=("d_u2", "mean")).round(1)
    g.to_csv(f"{OUT}/talk_change_by_size.csv"); print(g.to_string())
    rows = []
    for nm, S in [("main", K), ("all", J), ("larger half", K[K["list"] >= K["list"].median()]), ("smaller half", K[K["list"] < K["list"].median()])]:
        R = pd.get_dummies(S.region, drop_first=True).astype(float); mix = S[["size", "imd_score", "pct65plus", "nonwhite_pct"]]
        for o in ["u2", "ans", "aband"]:
            y = S["d_" + o].to_numpy()
            for k, c in [("change only", S[["d30"]]), ("+ calls, menu", S[["d30", "d_lq", "d_ivr"]]), ("+ calls, menu, size, mix", pd.concat([S[["d30", "d_lq", "d_ivr"]], mix, R], axis=1))]:
                b, s, r = ols(y, c); rows.append(dict(sample=nm, n=len(S), outcome=o, model=k, per30s=b[0], lo=b[0] - 1.96 * s[0], hi=b[0] + 1.96 * s[0], r2=r))
            if nm == "main":        # same practices, between-practice association for comparison
                b, s, r = ols(S[o + "1"].to_numpy(), pd.concat([S.talk1 / 30, mix, R], axis=1)); rows.append(dict(sample=nm, n=len(S), outcome=o, model="BETWEEN practices, Oct 2026", per30s=b[0], lo=b[0] - 1.96 * s[0], hi=b[0] + 1.96 * s[0], r2=r))
    # share of the size gap explained, both months, and using the within-practice slope
    R = pd.get_dummies(K.region, drop_first=True).astype(float); mix = pd.concat([K[["size", "imd_score", "pct65plus", "nonwhite_pct"]], R], axis=1)
    for o in ["u2", "ans", "aband"]:
        w = next(r["per30s"] for r in rows if r["sample"] == "main" and r["outcome"] == o and r["model"] == "+ calls, menu, size, mix")
        for t in "01":
            b0 = ols(K[o + t].to_numpy(), mix)[0][0]; b1 = ols(K[o + t].to_numpy(), pd.concat([mix, K["talk" + t]], axis=1))[0][0]
            ts = ols(K["talk" + t].to_numpy(), mix)[0][0] / 30
            print(f"{o} Oct 202{5 + int(t)}: size gap per doubling {b0:.2f}; explained by between-practice slope {100 * (1 - b1 / b0):.0f}%, by within-practice slope {100 * w * ts / b0:.0f}%")
    # which exclusion matters? slope per +30 sec for u2 / ans / aband, change only
    F = {"list size": abs(J["list"] / J.list0 - 1) <= .1, "calls": J.d_lq.abs() <= 1, "menu": J.d_ivr.abs() <= 15}
    base = F["list size"] & F["calls"] & F["menu"]
    sens = [("no exclusions", J)] + [("only " + k, J[v]) for k, v in F.items()] + [("list+calls+menu, any talk change", J[base])]
    sens += [(f"list+calls+menu, talk change <= {c}s", J[base & (J.d_talk.abs() <= c)]) for c in (120, 90, 60, 45, 30)]
    out = []
    for k, S in sens:
        r = {"sample": k, "n": len(S)}
        for o in ["u2", "ans", "aband"]:
            b, se, _ = ols(S["d_" + o].to_numpy(), S[["d30"]]); r[o] = b[0]; r[o + "_se"] = se[0]
        out.append(r)
    r = {"sample": "all practices, ranks (Spearman)", "n": len(J)}
    for o in ["u2", "ans", "aband"]: r[o] = J.d_talk.rank().corr(J["d_" + o].rank())
    out.append(r)
    sn = pd.DataFrame(out).round(2); sn.to_csv(f"{OUT}/talk_change_sensitivity.csv", index=False); print(sn.to_string())
    E = J[J.d_talk.abs() > 60]; print("talk change >60s:", len(E)); print(E[["talk0", "talk1", "u20", "u21", "ivr0", "ivr1", "q0", "q1", "list"]].describe().loc[["min", "50%", "max"]].round(0).to_string())
    T = pd.DataFrame(rows).round(2); T.to_csv(f"{OUT}/talk_change_models.csv", index=False); print(T.to_string())


if __name__ == "__main__":
    main()
