"""Earlier data points: OC weekday aggregates (Apr-Jun 2024, Jan 2025)."""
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
# calls: the daily panel now runs from Oct 2024, so the May 2025/2026 summaries are no longer needed
r = pd.DataFrame(rows); r.to_csv(f"{O}/history.csv", index=False); print(r.round(3).to_string())
