"""Convert an NHS England 'Submissions via OC Systems By Day and Time' monthly zip (dated format, Dec 2025
onwards) into data/panel/oc_daytime_<YYYY-MM>.parquet, the format of the other months: one row per
practice x date x hourly band, summed across suppliers.
Usage (from research/): python scripts/build_oc_daytime_month.py ZIP YYYY-MM"""
import sys, zipfile
import pandas as pd

zpath, month = sys.argv[1], sys.argv[2]
cols = ["DATE", "GP_CODE", "PCN_CODE", "SUB_ICB_LOCATION_CODE", "SUBMISSION_TIME", "CLINICAL", "ADMIN", "UNKNOWN_OTHER", "TOTAL"]
with zipfile.ZipFile(zpath) as z:
    d = pd.concat(pd.read_csv(z.open(n), usecols=cols) for n in z.namelist() if n.endswith(".csv"))
d = d.rename(columns={"GP_CODE": "gp_code", "DATE": "date", "SUBMISSION_TIME": "band"})
d["date"] = pd.to_datetime(d.date)
d = d.groupby(["gp_code", "PCN_CODE", "SUB_ICB_LOCATION_CODE", "date", "band"], as_index=False)[
    ["CLINICAL", "ADMIN", "UNKNOWN_OTHER", "TOTAL"]].sum()
d["month"] = month
d.to_parquet(f"data/panel/oc_daytime_{month}.parquet", index=False)
print(len(d), d.date.min().date(), d.date.max().date(), d.gp_code.nunique(), int(d.TOTAL.sum()))
