"""Monday report analysis. Reads research/monday/{daily,band_calls,band_oc}.parquet, writes CSVs to research/monday/."""
import io, zipfile, numpy as np, pandas as pd
O = "research/monday"; D = "research/data"
BH = pd.to_datetime(["2024-01-01","2024-03-29","2024-04-01","2024-05-06","2024-05-27","2024-08-26","2024-12-25","2024-12-26",
    "2025-01-01","2025-04-18","2025-04-21","2025-05-05","2025-05-26","2025-08-25","2025-12-25","2025-12-26",
    "2026-01-01","2026-04-03","2026-04-06","2026-05-04","2026-05-25","2026-08-31","2026-12-25","2026-12-28"])
DOW = ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"]
d = pd.read_parquet(f"{O}/daily.parquet")
d["calls_oc"] = d.inbound.fillna(0) + d.oc_total.fillna(0)
d["ans_oc"] = d.answered.fillna(0) + d.oc_total.fillna(0)
M = ["inbound","answered","ivr","abandoned","callback","oc_total","oc_clin","oc_admin","calls_oc","ans_oc"]

nat = d.groupby("date")[M].sum().reset_index()
nat["dow"] = nat.date.dt.dayofweek
nat["wk"] = nat.date - pd.to_timedelta(nat.dow, unit="D")
xmas = lambda s: ((s.dt.month == 12) & (s.dt.day >= 20)) | ((s.dt.month == 1) & (s.dt.day <= 4))
nat["bh"] = nat.date.isin(BH)
prev_work = nat.date - pd.to_timedelta(np.where(nat.dow == 0, 3, 1), unit="D")
nat["after_bh"] = prev_work.isin(BH) & ~nat.bh & (nat.dow < 5)
# a "clean" week: Mon-Fri all ordinary working days, outside Christmas, and day after BH not in it
bad = nat[(nat.dow < 5) & (nat.bh | nat.after_bh | xmas(nat.date))].wk.unique()
nat["clean"] = ~nat.wk.isin(bad)
# need both calls and OC months: calls Oct25-Jun26+Sep26; OC Dec25-Jun26+Sep26
nat["has_calls"] = nat.inbound > 0; nat["has_oc"] = nat.oc_total > 0
nat.to_csv(f"{O}/national_daily.csv", index=False)

def weekly_index(df, m):
    w = df[df.clean & (df.dow < 5)].pivot_table(index="wk", columns="dow", values=m)
    w = w.dropna()
    base = w[[1,2,3,4]].mean(axis=1)
    return w.div(base, axis=0)

rows = []
for m in M:
    req = "has_oc" if m.startswith("oc") else ("has_calls" if m in ["inbound","answered","ivr","abandoned","callback"] else None)
    sub = nat[nat[req]] if req else nat[nat.has_calls & nat.has_oc]
    wi = weekly_index(sub, m)
    # weekend too, relative to the same week's Tue-Fri
    ww = sub[sub.clean].pivot_table(index="wk", columns="dow", values=m).dropna()
    wk_base = ww[[1,2,3,4]].mean(axis=1)
    for k in range(7):
        r = ww[k] / wk_base
        rows.append(dict(measure=m, dow=DOW[k], n_weeks=len(r), mean=r.mean(), median=r.median(), p10=r.quantile(.1), p90=r.quantile(.9)))
idx = pd.DataFrame(rows); idx.to_csv(f"{O}/dow_index.csv", index=False)
print(idx[idx.dow=="Mon"].round(3).to_string())

# monthly Monday index (clean weeks), calls and OC
mon = []
for m in ["inbound","answered","oc_total","calls_oc"]:
    req = {"inbound":"has_calls","answered":"has_calls","oc_total":"has_oc","calls_oc":None}[m]
    sub = nat[nat[req]] if req else nat[nat.has_calls & nat.has_oc]
    wi = weekly_index(sub, m)
    for wk, v in wi[0].items():
        mon.append(dict(measure=m, wk=wk, month=wk.strftime("%Y-%m"), mon_index=v))
mon = pd.DataFrame(mon); mon.to_csv(f"{O}/monday_index_weekly.csv", index=False)
print(mon.groupby(["measure","month"]).mon_index.mean().unstack(0).round(3))

# day after bank holiday vs ordinary Monday, relative to the remaining ordinary days of that week
ab = []
for _, r in nat[nat.after_bh & nat.has_calls].iterrows():
    wkd = nat[(nat.wk == r.wk) & (nat.dow < 5) & ~nat.bh & (nat.date != r.date)]
    for m in ["inbound","answered","oc_total"]:
        if m == "oc_total" and not r.has_oc: continue
        ab.append(dict(date=r.date.date(), dow=DOW[r.dow], measure=m, index=r[m] / wkd[m].mean()))
ab = pd.DataFrame(ab); ab.to_csv(f"{O}/after_bank_holiday.csv", index=False); print(ab.round(3).to_string())

# rates by weekday (clean weeks, pooled)
cw = nat[nat.clean & nat.has_calls & (nat.dow < 5)].groupby("dow")[["inbound","answered","ivr","abandoned","callback"]].sum()
rates = pd.DataFrame({"answered_pct": cw.answered / cw.inbound, "ivr_pct": cw.ivr / cw.inbound,
                      "abandoned_pct": cw.abandoned / cw.inbound, "callback_pct": cw.callback / cw.inbound})
rates.index = DOW[:5]; rates.to_csv(f"{O}/rates_by_dow.csv"); print(rates.round(4))

# ---------- practice level (clean weeks, months with calls)
d["dow"] = d.date.dt.dayofweek; d["wk"] = d.date - pd.to_timedelta(d.dow, unit="D")
cleanwk = set(nat[nat.clean].wk)
pd_ = d[d.wk.isin(cleanwk) & (d.dow < 5)]
cm = set(nat[nat.has_calls].date); om = set(nat[nat.has_oc].date)
def prac_index(m, dates):
    x = pd_[pd_.date.isin(dates)].groupby(["gp_code","dow"])[m].sum().unstack()
    nwk = pd_[pd_.date.isin(dates)].groupby(["gp_code","dow"]).wk.nunique().unstack()
    return x, nwk
pc, nw = prac_index("inbound", cm)
po, nwo = prac_index("oc_total", om)
P = pd.DataFrame({"calls_mon_idx": pc[0] / pc[[1,2,3,4]].mean(axis=1), "calls_wks": nw[0],
                  "calls_per_day": pc.sum(axis=1) / nw.sum(axis=1)})
pa, _ = prac_index("answered", cm)
P["ans_mon_idx"] = pa[0] / pa[[1,2,3,4]].mean(axis=1)
P["ansrate_mon"] = pa[0] / pc[0]; P["ansrate_tf"] = pa[[1,2,3,4]].sum(axis=1) / pc[[1,2,3,4]].sum(axis=1)
P = P.join(pd.DataFrame({"oc_mon_idx": po[0] / po[[1,2,3,4]].mean(axis=1), "oc_wks": nwo[0], "oc_per_day": po.sum(axis=1) / nwo.sum(axis=1)}), how="outer")
lst = pd.read_csv(f"{D}/list_jul26.csv").set_index("gp_code")
imd = pd.read_csv("continuity-analysis-working-files/imd.csv", usecols=["Area Code","Area Type","Value"])
imd = imd[imd["Area Type"] == "GPs"].set_index("Area Code").Value.rename("imd")
P = P.join(lst).join(imd)
P["oc_share"] = P.oc_per_day / (P.oc_per_day + P.calls_per_day)
P.to_csv(f"{O}/practice_monday.csv")
ok = P[(P.calls_wks >= 15) & (P.calls_per_day >= 30)]
print("practices calls", len(ok)); print(ok.calls_mon_idx.describe(percentiles=[.1,.25,.5,.75,.9]).round(3))
oko = P[(P.oc_wks >= 10) & (P.oc_per_day >= 5)]
print("practices oc", len(oko)); print(oko.oc_mon_idx.describe(percentiles=[.1,.25,.5,.75,.9]).round(3))

def grp(df, col, q, lab):
    g = pd.qcut(df[col], q, labels=False) + 1
    return df.groupby(g).agg(n=("calls_mon_idx","size"), calls_mon_idx=("calls_mon_idx","median"),
        ans_gap_pp=("ansrate_mon", lambda s: 100*(s - df.loc[s.index,"ansrate_tf"]).median()),
        oc_mon_idx=("oc_mon_idx","median"), oc_share=("oc_share","median"), lo=(col,"min"), hi=(col,"max")).assign(by=lab)
G = pd.concat([grp(ok.dropna(subset=["list_jul26"]), "list_jul26", 5, "list size quintile"),
               grp(ok.dropna(subset=["imd"]), "imd", 5, "IMD quintile (5 = most deprived)"),
               grp(ok.dropna(subset=["oc_share"]), "oc_share", 5, "OC share of contacts quintile")])
G.to_csv(f"{O}/practice_groups.csv"); print(G.round(3).to_string())
ok2 = ok.dropna(subset=["ansrate_mon"]).copy()
print("corr Monday call index vs Monday answer gap:", np.corrcoef(ok2.calls_mon_idx, ok2.ansrate_mon - ok2.ansrate_tf)[0,1].round(3))
print("median Monday answer gap pp:", (100*(ok2.ansrate_mon-ok2.ansrate_tf)).median().round(2),
      " share of practices with lower Monday answering:", ((ok2.ansrate_mon < ok2.ansrate_tf).mean()).round(3))

# ---------- time of day, GMT months (Nov 2025 - Feb 2026), clean weeks only
bc = pd.read_parquet(f"{O}/band_calls.parquet"); bo = pd.read_parquet(f"{O}/band_oc.parquet")
gmt = lambda x: x[(x.date >= "2025-11-01") & (x.date < "2026-03-01")]
def tod(b, m):
    b = gmt(b).copy(); b["dow"] = b.date.dt.dayofweek; b["wk"] = b.date - pd.to_timedelta(b.dow, unit="D")
    b = b[b.wk.isin(cleanwk)]
    t = b.groupby(["dow","band"])[m].sum().unstack(0)
    n = b.groupby("dow").date.nunique()
    t = t / n
    return pd.DataFrame({"Mon": t[0], "Tue_Fri": t[[1,2,3,4]].mean(axis=1), "Sat": t[5], "Sun": t[6]})
tc = tod(bc, "inbound"); tc["mon_ratio"] = tc.Mon / tc.Tue_Fri; tc.to_csv(f"{O}/tod_calls.csv"); print(tc.round(0))
ta = tod(bc, "answered"); ta.to_csv(f"{O}/tod_answered.csv")
to = tod(bo, "oc_total"); to["mon_ratio"] = to.Mon / to.Tue_Fri; to.to_csv(f"{O}/tod_oc.csv"); print(to.round(0))
# answer rate by band, Mon vs Tue-Fri
ar = pd.DataFrame({"Mon": ta.Mon / tc.Mon, "Tue_Fri": ta.Tue_Fri / tc.Tue_Fri}); ar.to_csv(f"{O}/tod_answer_rate.csv"); print(ar.round(3))

# OC waiting at the start of the day: submissions since 18:30 on previous working day up to 08:00
bo2 = bo.copy(); bo2["dow"] = bo2.date.dt.dayofweek
bo2["h"] = bo2.band.str[:2].astype(int)
cleanweeks_oc = nat[nat.clean & nat.has_oc]
inbox = []
for wk in sorted(set(cleanweeks_oc.wk)):
    days = {k: wk + pd.Timedelta(days=k) for k in range(7)}
    prev_fri = wk - pd.Timedelta(days=3); prev_sat = wk - pd.Timedelta(days=2); prev_sun = wk - pd.Timedelta(days=1)
    s = bo2[(bo2.date >= prev_fri) & (bo2.date <= days[4])].groupby(["date","h"]).oc_total.sum()
    def win(dlist_full, d_eve, d0):
        tot = 0
        tot += s.loc[d_eve][s.loc[d_eve].index >= 18].sum() if d_eve in s.index.get_level_values(0) else 0
        for x in dlist_full: tot += s.loc[x].sum() if x in s.index.get_level_values(0) else 0
        tot += s.loc[d0][s.loc[d0].index < 8].sum() if d0 in s.index.get_level_values(0) else 0
        return tot
    if prev_fri not in s.index.get_level_values(0): continue
    inbox.append(dict(wk=wk, Mon=win([prev_sat, prev_sun], prev_fri, days[0]), Tue=win([], days[0], days[1]),
                      Wed=win([], days[1], days[2]), Thu=win([], days[2], days[3]), Fri=win([], days[3], days[4])))
inbox = pd.DataFrame(inbox); inbox.to_csv(f"{O}/oc_overnight_inbox.csv", index=False)
print("OC waiting at 8am (mean per week):"); print(inbox.drop(columns="wk").mean().round(0))
