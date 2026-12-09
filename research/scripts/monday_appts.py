"""Monday vs Tue-Fri for appointments (GPAD daily, sub-ICB x date), June 2026, set beside calls and OC for the same weeks.
Input: research/data/gpad_daily/app1.zip (SUB_ICB_LOCATION_CSV_Jun_26.csv from NHS England Appointments in General Practice,
daily CSV, October 2026 edition). Writes research/monday/appts_*.csv."""
import zipfile, numpy as np, pandas as pd
O = "research/monday"
z = zipfile.ZipFile("research/data/gpad_daily/app1.zip")
a = pd.read_csv(z.open(z.namelist()[0]))
a["date"] = pd.to_datetime(a.Appointment_Date, format="%d%b%Y")
a["dow"] = a.date.dt.dayofweek; a["wk"] = a.date - pd.to_timedelta(a.dow, unit="D")
a["tb"] = a.TIME_BETWEEN_BOOK_AND_APPT.str.replace(r"\s+", " ", regex=True).str.strip()
print(a.tb.value_counts().index.tolist()); print(a.APPT_MODE.unique(), a.HCP_TYPE.unique(), a.APPT_STATUS.unique())
# complete Mon-Fri weeks inside June 2026 (no bank holidays in June 2026)
full = a[a.dow < 5].groupby("wk").dow.nunique(); weeks = full[full == 5].index
a = a[a.wk.isin(weeks)]
same = a.tb == "Same Day"; ahead = a.tb.isin(["8 to 14 Days", "15 to 21 Days", "22 to 28 Days", "More than 28 Days"])
M = {"All appointments": a.index == a.index, "Attended": a.APPT_STATUS == "Attended", "Did not attend": a.APPT_STATUS == "DNA",
     "Booked same day": same, "Booked 1–7 days before": a.tb.isin(["1 Day", "2 to 7 Days"]),
     "Booked 8+ days before": ahead,
     "GP": a.HCP_TYPE == "GP", "Other practice staff": a.HCP_TYPE == "Other Practice staff",
     "Face-to-face": a.APPT_MODE == "Face-to-Face", "Telephone": a.APPT_MODE == "Telephone",
     "GP, booked same day": (a.HCP_TYPE == "GP") & same}
rows = []; daily = []
for lab, m in M.items():
    s = a[m].groupby(["wk", "dow"]).COUNT_OF_APPOINTMENTS.sum().unstack()
    r = s[0] / s[[1, 2, 3, 4]].mean(axis=1)
    rows.append(dict(measure=lab, group="Appointments", mon_index=r.mean(), lo=r.min(), hi=r.max(), weeks=len(r),
                     mon_per_day=s[0].mean(), tf_per_day=s[[1, 2, 3, 4]].values.mean()))
    for k in range(5): daily.append(dict(measure=lab, dow=["Mon","Tue","Wed","Thu","Fri"][k], index=(s[k] / s[[1,2,3,4]].mean(axis=1)).mean()))
# calls and OC for the same weeks
n = pd.read_csv(f"{O}/national_daily.csv", parse_dates=["date", "wk"])
n = n[n.wk.isin(weeks) & (n.dow < 5)]
for lab, col, g in [("Calls made", "inbound", "Contacts"), ("Calls answered", "answered", "Contacts"), ("Online consultation requests", "oc_total", "Contacts")]:
    s = n.pivot(index="wk", columns="dow", values=col); r = s[0] / s[[1, 2, 3, 4]].mean(axis=1)
    rows.append(dict(measure=lab, group=g, mon_index=r.mean(), lo=r.min(), hi=r.max(), weeks=len(r), mon_per_day=s[0].mean(), tf_per_day=s[[1,2,3,4]].values.mean()))
    for k in range(5): daily.append(dict(measure=lab, dow=["Mon","Tue","Wed","Thu","Fri"][k], index=(s[k] / s[[1,2,3,4]].mean(axis=1)).mean()))
R = pd.DataFrame(rows); R["pct_above"] = (R.mon_index - 1) * 100
R.to_csv(f"{O}/appts_monday_jun26.csv", index=False); print(R.round(3).to_string())
pd.DataFrame(daily).to_csv(f"{O}/appts_dow_jun26.csv", index=False)
# DNA rate and same-day share by weekday
t = a.groupby("dow").apply(lambda g: pd.Series({"dna_pct": 100 * g[g.APPT_STATUS == "DNA"].COUNT_OF_APPOINTMENTS.sum() / g.COUNT_OF_APPOINTMENTS.sum(),
     "same_day_pct": 100 * g[g.tb == "Same Day"].COUNT_OF_APPOINTMENTS.sum() / g.COUNT_OF_APPOINTMENTS.sum(),
     "gp_pct": 100 * g[g.HCP_TYPE == "GP"].COUNT_OF_APPOINTMENTS.sum() / g.COUNT_OF_APPOINTMENTS.sum(),
     "f2f_pct": 100 * g[g.APPT_MODE == "Face-to-Face"].COUNT_OF_APPOINTMENTS.sum() / g.COUNT_OF_APPOINTMENTS.sum()}))
t = t.loc[[0,1,2,3,4]]; t.index = ["Mon","Tue","Wed","Thu","Fri"]; t.to_csv(f"{O}/appts_shares_jun26.csv"); print(t.round(1))
# where the extra Monday appointments come from: Monday minus Tue-Fri average, by booking interval
inc = []
for lab in ["Booked same day", "Booked 1–7 days before", "Booked 8+ days before"]:
    r = R[R.measure == lab].iloc[0]; inc.append(dict(measure=lab, extra_per_monday=r.mon_per_day - r.tf_per_day))
inc = pd.DataFrame(inc); inc["share_of_extra"] = 100 * inc.extra_per_monday / inc.extra_per_monday.sum(); inc.to_csv(f"{O}/appts_extra_jun26.csv", index=False); print(inc.round(1))
# sub-ICB: does an area's Monday same-day flex go with its Monday answering drop?
d = pd.read_parquet(f"{O}/daily.parquet"); d = d[d.date.isin(n.date)]
pm = pd.read_parquet("research/data/panel/cbt_daytime_2026-06.parquet", columns=["gp_code", "SUB_ICB_LOCATION_CODE"]).drop_duplicates("gp_code")
d = d.merge(pm, on="gp_code"); d["dow"] = d.date.dt.dayofweek
c = d.groupby(["SUB_ICB_LOCATION_CODE", "dow"])[["inbound", "answered"]].sum().unstack()
ar = c["answered"] / c["inbound"]
areas = pd.DataFrame({"calls_idx": c["inbound"][0] / c["inbound"][[1,2,3,4]].mean(axis=1), "ans_gap_pp": 100 * (ar[0] - c["answered"][[1,2,3,4]].sum(axis=1) / c["inbound"][[1,2,3,4]].sum(axis=1)),
                      "calls_tf": c["inbound"][[1,2,3,4]].mean(axis=1)})
s = a[same].groupby(["SUB_ICB_LOCATION_CODE", "dow"]).COUNT_OF_APPOINTMENTS.sum().unstack()
tot = a.groupby(["SUB_ICB_LOCATION_CODE", "dow"]).COUNT_OF_APPOINTMENTS.sum().unstack()
areas = areas.join(pd.DataFrame({"sameday_idx": s[0] / s[[1,2,3,4]].mean(axis=1), "appts_idx": tot[0] / tot[[1,2,3,4]].mean(axis=1)}), how="inner")
areas["flex_gap"] = areas.calls_idx - areas.appts_idx
areas = areas[areas.calls_tf >= 2000]
areas.to_csv(f"{O}/appts_subicb_jun26.csv"); print(len(areas), areas.corr().round(2).loc[["ans_gap_pp"]])

# ---- export for the report page
import json
code = open(__file__).read()
meta = [{"label": "monday_appts.py", "value": code, "type": "code", "lang": "python"},
        {"label": "Input", "value": "NHS England Appointments in General Practice, daily CSV by sub-ICB (SUB_ICB_LOCATION_CSV_Jun_26.csv), summed to England; complete weeks 1-26 June 2026; calls and OC for the same weeks from research/monday/national_daily.csv"}]
def out(name, df):
    json.dump({"rows": df.replace({np.nan: None}).to_dict("records"), "meta": meta}, open(f"{O}/export/{name}.json", "w"), default=str)
out("appts_monday", R)
sh = t.reset_index().rename(columns={"index": "dow"}); out("appts_shares", sh)
out("appts_area", pd.DataFrame([dict(areas=len(areas), r_calls_gap=areas.corr().loc["calls_idx", "ans_gap_pp"],
                                      r_sameday_gap=areas.corr().loc["sameday_idx", "ans_gap_pp"], r_appts_gap=areas.corr().loc["appts_idx", "ans_gap_pp"])]))
