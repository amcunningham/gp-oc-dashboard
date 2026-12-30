"""
Do longer calls explain why larger practices answer the phone less well? (September 2026, cross-section)

    python research/scripts/phone_size_talk.py --durations "<Cloud Based Telephony By Durations - September 2026.zip>"

Outcomes, weekdays, of calls that got past the recorded menu (CBT003 + CBT004 + CBT005):
  u2 = % of ANSWERED calls answered within 2 minutes; aband = % abandoned in the queue; ans = % answered.
OLS on log2(list size), so the size coefficient is points per doubling of list size. The share "explained"
is the fall in that coefficient when talk time is added, with a 500-draw practice bootstrap 95% CI.
"""
import argparse, io, sys, os, zipfile
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from phone_staffing import talk_time

p = argparse.ArgumentParser(); p.add_argument("--durations", required=True); a = p.parse_args()
OUT = "research/data/phone_staffing_sep26"
fr = []
with zipfile.ZipFile(a.durations) as z:
    for n in z.namelist():
        if n.lower().endswith(".csv") and "unmapped" not in n.lower():
            fr.append(pd.read_csv(io.BytesIO(z.read(n)), usecols=["Date", "PRACTICE_CODE", "Indicator", "Duration", "Value"]))
d = pd.concat(fr); d = d[pd.to_datetime(d.Date).dt.dayofweek < 5]
I = d.groupby(["PRACTICE_CODE", "Indicator"]).Value.sum().unstack(fill_value=0)
x = d[(d.Indicator == "CBT003") & d.Duration.isin(["0", "1_30", "31_60", "61_90", "91_120"])].groupby("PRACTICE_CODE").Value.sum()
M = pd.DataFrame({"queue": I.CBT003 + I.CBT004 + I.CBT005, "answered": I.CBT003, "inb": I.CBT001})
M["u2"] = 100 * x / I.CBT003; M["aband"] = 100 * I.CBT004 / M.queue; M["ans"] = 100 * I.CBT003 / M.queue
M["callback"] = 100 * I.CBT005 / M.queue
M["talk"] = talk_time(None, f"{OUT}/talk_time_bands.csv")
M["list"] = pd.read_csv("research/data/list_jul26.csv").set_index("gp_code").iloc[:, 0]
X = pd.read_parquet("research/data/xsec_master_2026.parquet").drop_duplicates("gp_code").set_index("gp_code")
M = M.join(X[["imd_score", "pct65plus", "nonwhite_pct", "region"]])
W = pd.read_parquet("research/data/workforce_panel_rebuilt.parquet"); W = W[W.date == W.date.max()].drop_duplicates("prac").set_index("prac")
print("workforce date", W.date.iloc[0])
M["admin10k"] = W.admin_fte / M.list * 1e4
M = M[(M.inb >= 200) & (M.answered >= 200) & (M.queue > .05 * M.inb) & (M["list"] >= 1000)]
M["calls1k"] = M.queue / M.list * 1000 / 22
M["load"] = M.queue * M.talk / 3600 / 22 / M.list * 1e4     # talk hours arriving per weekday per 10,000
M["size"] = np.log2(M["list"])
M = M[(M.admin10k > 1) & (M.admin10k < 60)].dropna()
print("practices", len(M))
M["fifth"] = pd.qcut(M["list"], 5, labels=False) + 1
g = M.groupby("fifth")[["list", "talk", "u2", "aband", "ans", "callback", "calls1k", "load", "admin10k"]].median().round(1)
g.to_csv(f"{OUT}/size_talk_by_fifth.csv"); print(g.to_string())
print("correlations\n", M[["size", "talk", "calls1k", "admin10k", "u2", "aband", "ans"]].corr(method="spearman").round(2).to_string())

R = pd.get_dummies(M.region, drop_first=True).astype(float)
D = pd.concat([M[["size", "talk", "calls1k", "admin10k", "imd_score", "pct65plus", "nonwhite_pct"]], R], axis=1)
D["talk2"] = (D.talk - D.talk.mean()) ** 2 / 1000
BASE = ["imd_score", "pct65plus", "nonwhite_pct"] + list(R)
SETS = {"size only": ["size"], "size + talk": ["size", "talk"],
        "size + mix": ["size"] + BASE, "size + mix + talk": ["size", "talk"] + BASE,
        "size + mix + talk (curved)": ["size", "talk", "talk2"] + BASE,
        "size + mix + calls + admin": ["size", "calls1k", "admin10k"] + BASE,
        "size + mix + calls + admin + talk": ["size", "talk", "calls1k", "admin10k"] + BASE}

def ols(y, A):
    A = np.column_stack([np.ones(len(A)), A]); XtX = np.linalg.inv(A.T @ A); b = XtX @ A.T @ y; e = y - A @ b
    V = XtX @ ((A * e[:, None] ** 2).T @ A) @ XtX * len(y) / (len(y) - A.shape[1])
    return b[1:], np.sqrt(np.diag(V))[1:], 1 - e.var() / y.var()

rng = np.random.default_rng(1); rows = []
draws = [rng.integers(0, len(M), len(M)) for _ in range(500)]
for o in ["u2", "aband", "ans"]:
    y = M[o].to_numpy()
    for k, c in SETS.items():
        b, s, r2 = ols(y, D[c].to_numpy())
        row = dict(outcome=o, model=k, size=b[0], lo=b[0] - 1.96 * s[0], hi=b[0] + 1.96 * s[0], r2=r2)
        if "talk" in c: row["talk_per30s"], row["talk_se"] = b[1] * 30, s[1] * 30
        rows.append(row)
    for a0, a1 in [("size only", "size + talk"), ("size + mix", "size + mix + talk"), ("size + mix", "size + mix + talk (curved)"),
                   ("size + mix + calls + admin", "size + mix + calls + admin + talk")]:
        f = lambda i: 1 - ols(y[i], D[SETS[a1]].to_numpy()[i])[0][0] / ols(y[i], D[SETS[a0]].to_numpy()[i])[0][0]
        bs = [f(i) for i in draws]
        rows.append(dict(outcome=o, model=f"EXPLAINED {a1} vs {a0}", size=100 * f(np.arange(len(M))), lo=100 * np.quantile(bs, .025), hi=100 * np.quantile(bs, .975)))
T = pd.DataFrame(rows).round(2); T.to_csv(f"{OUT}/size_talk_models.csv", index=False); print(T.to_string())
b, s, _ = ols(M.talk.to_numpy(), D[["size"] + BASE].to_numpy()); print("talk sec per doubling, adj", b[0], s[0])
