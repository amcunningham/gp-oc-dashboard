"""Export Monday-report tables as JSON {rows, meta} for the report page."""
import json, pandas as pd, numpy as np
O = "research/monday"; E = f"{O}/export"
import os; os.makedirs(E, exist_ok=True)
code = {s: open(f"research/scripts/{s}").read() for s in ["monday_build.py", "monday_analysis.py", "monday_history.py", "monday_export.py"]}
def out(name, df, inputs, scripts):
    df = df.replace({np.nan: None})
    meta = [{"label": s, "value": code[s], "type": "code", "lang": "python"} for s in scripts] + [{"label": "Input", "value": inputs}]
    json.dump({"rows": df.to_dict("records"), "meta": meta}, open(f"{E}/{name}.json", "w"), default=str)
SRC = "NHS England Cloud Based Telephony (by day and time) Oct 2024-Oct 2026; Submissions via Online Consultation Systems (by day and time) Dec 2025-Jun 2026 and Sep 2026"
LAB = {"inbound": "Calls made", "answered": "Calls answered", "ivr": "Calls ended in phone menu", "abandoned": "Calls ended in queue",
       "callback": "Callbacks requested", "oc_total": "Online consultations", "oc_clin": "OC clinical", "oc_admin": "OC admin",
       "calls_oc": "Calls + online consultations", "ans_oc": "Answered calls + online consultations"}
i = pd.read_csv(f"{O}/dow_index.csv"); i["label"] = i.measure.map(LAB)
i["pct_above"] = (i["mean"] - 1) * 100
out("dow_index", i, SRC, ["monday_build.py", "monday_analysis.py"])
n = pd.read_csv(f"{O}/national_daily.csv", parse_dates=["date"])
DOW = ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"]
v = []
for m, req in [("inbound","has_calls"),("answered","has_calls"),("oc_total","has_oc")]:
    s = n[n.clean & n[req] & (n.date >= "2025-10-01")].groupby("dow")[m].mean()  # recent year only: telephony coverage grew from ~2,800 to ~5,000 practices
    for k, x in s.items(): v.append(dict(measure=m, label=LAB[m], dow=DOW[k], per_day=round(x)))
out("daily_volume", pd.DataFrame(v), SRC, ["monday_build.py", "monday_analysis.py"])
w = pd.read_csv(f"{O}/monday_index_weekly.csv")
mm = w.groupby(["measure","month"]).agg(mon_index=("mon_index","mean"), weeks=("mon_index","size")).reset_index()
mm["label"] = mm.measure.map(LAB); mm["pct_above"] = (mm.mon_index - 1) * 100
out("monthly_index", mm, SRC, ["monday_build.py", "monday_analysis.py"])
r = pd.read_csv(f"{O}/rates_by_dow.csv", index_col=0).reset_index().rename(columns={"index":"dow"})
for c in r.columns[1:]: r[c] = r[c] * 100
out("call_outcomes", r, "NHS England Cloud Based Telephony, Oct 2024-Oct 2026, ordinary weeks", ["monday_build.py", "monday_analysis.py"])
tc = pd.read_csv(f"{O}/tod_calls.csv"); ta = pd.read_csv(f"{O}/tod_answer_rate.csv")
t = tc[["band","Mon","Tue_Fri"]].merge(ta.rename(columns={"Mon":"ans_rate_mon","Tue_Fri":"ans_rate_tf"}), on="band")
t["ans_rate_mon"] *= 100; t["ans_rate_tf"] *= 100; t["ratio"] = t.Mon / t.Tue_Fri
t["Mon"] = t.Mon.round(); t["Tue_Fri"] = t.Tue_Fri.round()
out("tod_calls", t, "NHS England Cloud Based Telephony by day and time, Nov 2025-Feb 2026 (GMT months, ordinary weeks)", ["monday_build.py", "monday_analysis.py"])
to = pd.read_csv(f"{O}/tod_oc.csv")[["band","Mon","Tue_Fri"]]; to["ratio"] = to.Mon / to.Tue_Fri
to["Mon"] = to.Mon.round(); to["Tue_Fri"] = to.Tue_Fri.round()
out("tod_oc", to, "NHS England OC submissions by day and time, Dec 2025-Feb 2026 (GMT months, ordinary weeks)", ["monday_build.py", "monday_analysis.py"])
P = pd.read_csv(f"{O}/practice_monday.csv")
ok = P[(P.calls_wks >= 15) & (P.calls_per_day >= 30)]
bins = np.arange(0.9, 2.21, 0.05)
h = []
for col, lab, d in [("calls_mon_idx","Calls made",ok), ("oc_mon_idx","Online consultations",P[(P.oc_wks >= 10) & (P.oc_per_day >= 5)])]:
    x = d[col].dropna().clip(bins[0], bins[-1] - 1e-9)
    c, _ = np.histogram(x, bins)
    for lo, k in zip(bins[:-1], c): h.append(dict(measure=lab, bin_lo=round(lo,2), bin_hi=round(lo+0.05,2), practices=int(k)))
out("practice_hist", pd.DataFrame(h), "practice_monday.csv: practices with >=15 ordinary weeks and >=30 calls a day (calls) or >=10 weeks and >=5 OC a day (OC); ends of the range folded into the end bins", ["monday_analysis.py", "monday_export.py"])
q = ok.dropna(subset=["ansrate_mon"]).copy(); q["gap"] = 100 * (q.ansrate_mon - q.ansrate_tf)
summ = pd.DataFrame([dict(measure="calls", practices=len(ok), median=ok.calls_mon_idx.median(), p10=ok.calls_mon_idx.quantile(.1), p90=ok.calls_mon_idx.quantile(.9),
                          ans_gap_median=q.gap.median(), share_lower_monday=100*(q.gap < 0).mean()),
                     dict(measure="oc", practices=int(P[(P.oc_wks >= 10) & (P.oc_per_day >= 5)].shape[0]),
                          median=P[(P.oc_wks >= 10) & (P.oc_per_day >= 5)].oc_mon_idx.median(),
                          p10=P[(P.oc_wks >= 10) & (P.oc_per_day >= 5)].oc_mon_idx.quantile(.1), p90=P[(P.oc_wks >= 10) & (P.oc_per_day >= 5)].oc_mon_idx.quantile(.9))])
out("practice_summary", summ, "practice_monday.csv", ["monday_analysis.py", "monday_export.py"])
g = pd.read_csv(f"{O}/practice_groups.csv").rename(columns={"Unnamed: 0":"quintile"})
g["range"] = g.apply(lambda r: f"{r.lo:,.0f}–{r.hi:,.0f}" if r.by.startswith("list") else (f"{r.lo:.0%}–{r.hi:.0%}" if r.by.startswith("OC") else f"{r.lo:.1f}–{r.hi:.1f}"), axis=1)
g["key"] = g.by.str.split(" ").str[0] + "-" + g.quintile.astype(str)
out("practice_groups", g, "practice_monday.csv joined to registered list (Jul 2026) and IMD 2025 (Fingertips 94240)", ["monday_analysis.py", "monday_export.py"])
ab = pd.read_csv(f"{O}/after_bank_holiday.csv").pivot(index=["date","dow"], columns="measure", values="index").reset_index().sort_values("date", ascending=False)
ab["what"] = ab.date.map({"2024-12-27":"Friday after Boxing Day","2025-01-02":"Thursday after New Year's Day",
                          "2025-04-22":"Tuesday after Easter Monday","2025-05-06":"Tuesday after early May bank holiday",
                          "2025-05-27":"Tuesday after spring bank holiday","2025-08-26":"Tuesday after August bank holiday","2025-12-29":"Monday after Christmas","2026-01-02":"Friday after New Year's Day","2026-04-07":"Tuesday after Easter Monday",
                          "2026-05-05":"Tuesday after early May bank holiday","2026-05-26":"Tuesday after spring bank holiday","2026-09-01":"Tuesday after August bank holiday"})
out("after_bank_holiday", ab, SRC, ["monday_analysis.py", "monday_export.py"])
ib = pd.read_csv(f"{O}/oc_overnight_inbox.csv").drop(columns="wk").mean().round().reset_index(); ib.columns = ["dow","oc_waiting"]
ib["vs_tue_fri"] = ib.oc_waiting / ib.oc_waiting[1:].mean()
out("oc_inbox", ib, "OC submissions from 18:00 on the previous working day to 08:00, ordinary weeks Dec 2025-Jun 2026 and Sep 2026", ["monday_analysis.py"])
hst = pd.read_csv(f"{O}/history.csv"); hst["pct_above"] = (hst.mon_index - 1) * 100
out("history", hst, "OC by day and time Apr-Jun 2024, Jan 2025 (weekday x month totals)", ["monday_history.py"])
for f in sorted(os.listdir(E)): print(f, os.path.getsize(f"{E}/{f}"))
