"""
High-OC practices whose phone answering improved a lot, Oct 2025 to Oct 2026, without calls getting shorter.

    python research/scripts/phone_improvers.py --before "<By Durations - October 2025.zip>" --after "<... October 2026.zip>"

Rule: OC in the top two fifths (Oct 2026); % of answered calls picked up within 2 min up >=15 points AND % of calls
reaching staff that were answered up >=10 points; average talk time not down by more than 5 seconds; list
size within 10%. "instant" = % of answered calls with a recorded wait of 0-30 seconds.
"""
import argparse, io, os, sys, zipfile, json
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from phone_talk_change import load, OUT
p = argparse.ArgumentParser(); p.add_argument("--before", required=True); p.add_argument("--after", required=True); a = p.parse_args()

def inst(path):
    fr = []
    with zipfile.ZipFile(path) as z:
        for n in z.namelist():
            if n.lower().endswith(".csv") and "unmapped" not in n.lower():
                x = pd.read_csv(io.BytesIO(z.read(n)), usecols=["Date", "PRACTICE_CODE", "Indicator", "Duration", "Value"]); fr.append(x[x.Indicator == "CBT003"])
    d = pd.concat(fr); d = d[pd.to_datetime(d.Date).dt.dayofweek < 5]
    return 100 * d[d.Duration.isin(["0", "1_30"])].groupby("PRACTICE_CODE").Value.sum() / d.groupby("PRACTICE_CODE").Value.sum()

A, B = load(a.before), load(a.after)
J = A.assign(inst=inst(a.before)).join(B.assign(inst=inst(a.after)), lsuffix="0", rsuffix="1", how="inner")
J["list"] = pd.read_csv("research/data/list_jul26.csv").set_index("gp_code").iloc[:, 0]
H = pd.read_parquet("research/data/workforce_panel_rebuilt.parquet").sort_values("date"); J["list0"] = H[H.date <= "2025-12-31"].groupby("prac").patients.last()
o = pd.read_parquet("research/data/panel/oc_daytime_2026-10.parquet").groupby("gp_code").TOTAL.sum(); J["oc1"] = o / J["list"] * 1000
P = pd.read_parquet("research/data/panel_merged.parquet", columns=["month", "gp_code", "oc_total"]); J["oc0"] = P[P.month == "2025-10"].drop_duplicates("gp_code").set_index("gp_code").oc_total / J.list0 * 1000
J["sup"] = pd.read_csv("research/data/oc_suppliers_2026-10.csv").drop_duplicates("GP_CODE").set_index("GP_CODE").SUPPLIER
ix = {x["c"]: x for x in json.load(open("practice_portraits.json"))["index"]}
J["name"] = [ix.get(c, {}).get("n", c) for c in J.index]; J["pc"] = [ix.get(c, {}).get("p", "") for c in J.index]
J = J[(J["list"] >= 1000) & (abs(J["list"] / J.list0 - 1) <= .1) & J.oc1.notna()]
hi = J.oc1 >= J.oc1.quantile(.6); print("matched", len(J), "high OC", hi.sum(), "threshold", round(J.oc1.quantile(.6)))
for v in ["u2", "ans", "talk", "inst", "ivr", "callback"]: J["d_" + v] = J[v + "1"] - J[v + "0"]
J["calls%"] = 100 * (J.q1 / J.q0 - 1); J["inb%"] = 100 * ((J.inb1 / 22) / (J.inb0 / 23) - 1)
imp = (J.d_u2 >= 15) & (J.d_ans >= 10); keep = J.d_talk >= -5
print("improved", imp.sum(), "| high OC improved", (imp & hi).sum(), "| and talk not down", (imp & hi & keep).sum())
print("improved rate: high OC", round(100 * imp[hi].mean(), 1), "other", round(100 * imp[~hi].mean(), 1), "| mirror (worsened, high OC)", ((J.d_u2 <= -15) & (J.d_ans <= -10) & hi).sum())
C = J[imp & hi & keep].sort_values("d_u2", ascending=False)
cols = ["name", "pc", "list", "sup", "oc0", "oc1", "q0", "q1", "calls%", "inb%", "u20", "u21", "ans0", "ans1", "inst0", "inst1", "ivr0", "ivr1", "callback0", "callback1", "talk0", "talk1"]
C[cols].round(1).to_csv(f"{OUT}/high_oc_improvers.csv")
pd.set_option("display.width", 400); print(C[cols].assign(name=C.name.str[:32], sup=C["sup"].fillna("").str[:22]).round(0).to_string())
print("near-instant signature (inst1>=95, up >=40), any OC:"); E = J[(J.inst1 >= 95) & (J.d_inst >= 40)]
print(E[cols].assign(name=E.name.str[:32], sup=E["sup"].fillna("").str[:22]).round(0).to_string())
J["group"] = np.where(imp & hi & keep, "improver", np.where(hi & ~imp, "high OC, not improved", "other"))
ctl = J[J.group == "high OC, not improved"].sample(12, random_state=7)
print("random comparison practices\n", ctl[["name", "pc", "list", "sup", "u20", "u21", "talk0", "talk1", "inst0", "inst1"]].round(0).to_string())
k = J[J.name.str.contains("Merrow Park|Hereford Medical|Yardley Wood|Fakenham|Bentley|St Paul.?s Surgery|St Paul.?S Surgery|Healthbridge", case=False, regex=True)]
print("known users\n", k[["name", "pc", "list", "oc1", "calls%", "u20", "u21", "ans0", "ans1", "inst0", "inst1", "talk0", "talk1"]].round(0).to_string())
h = J[hi]; print("high OC: talk up >=30s", (h.d_talk >= 30).sum(), "of which improved", (imp[hi] & (h.d_talk >= 30)).sum(), "| improvers", len(C), "with talk up >=30s", (C.talk1 - C.talk0 >= 30).sum())
