"""Earlier data points: OC weekday aggregates (Apr-Jun 2024, Jan 2025) and calls May 2025 vs May 2026."""
import zipfile, pandas as pd, numpy as np
D = "research/data"; O = "research/monday"
BH = set(pd.to_datetime(["2024-04-01","2024-05-06","2024-05-27","2025-01-01","2025-05-05","2025-05-26","2026-05-04","2026-05-25"]))
DOWN = ["Monday","Tuesday","Wednesday","Thursday","Friday"]
def workdays(y, m):
    days = pd.date_range(f"{y}-{m:02d}-01", periods=pd.Period(f"{y}-{m:02d}").days_in_month)
    days = [x for x in days if x not in BH]
    return pd.Series([x.dayofweek for x in days]).value_counts()
rows = []
for f in ["oc_daytime_apr-jun24.zip", "oc_daytime_jan25.zip"]:
    with zipfile.ZipFile(f"{D}/{f}") as z:
        for n in z.namelist():
            x = pd.read_csv(z.open(n), usecols=["MONTH","WEEKDAY","VALUE"])
            mth = pd.to_datetime(x.MONTH.iloc[0])
            t = x.groupby("WEEKDAY").VALUE.sum()
            wd = workdays(mth.year, mth.month)
            per = pd.Series({k: t.get(DOWN[k], np.nan) / wd[k] for k in range(5)})
            rows.append(dict(month=mth.strftime("%Y-%m"), source="OC weekday file", mon_index=per[0] / per[[1,2,3,4]].mean(),
                             note="clean (no bank holidays)" if wd.max()==wd.min() or mth.month in (6,) else "month has bank holiday(s); post-holiday days inflate Tue-Fri"))
m = pd.read_parquet(f"{D}/cbt_daytime_may.parquet")
for yr, g in m.groupby("yr"):
    nd = g.groupby("dow").ndays.max(); t = g.groupby("dow").inbound.sum() / nd
    a = g.groupby("dow").answered.sum() / nd
    rows.append(dict(month=f"{yr}-05", source="Calls (May day/time file)", mon_index=t[1] / t[[2,3,4,5]].mean(),
                     note=f"answered-calls index {a[1]/a[[2,3,4,5]].mean():.3f}; bank-holiday Mondays dropped, Tuesdays after them kept"))
r = pd.DataFrame(rows); r.to_csv(f"{O}/history.csv", index=False); print(r.round(3).to_string())
