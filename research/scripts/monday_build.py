"""Build a practice x date daily table of calls and OC submissions, for the Monday report.
Sources (all in research/data): panel/cbt_daytime_*.parquet (Oct 2024-Oct 2026; Oct 2024-Sep 2025 and Jul-Oct 2026
come from the data/wealden-ridge-telephony branch),
panel/oc_daytime_*.parquet (Dec 2025-Jun 2026), oc_daytime_sep26.zip.
Writes research/monday/daily.parquet and research/monday/band_*.parquet (time-of-day)."""
import glob, io, zipfile, duckdb, pandas as pd
D = "research/data"; OUT = "research/monday"
c = duckdb.connect()

# ---- calls
cbt = c.sql(f"""select gp_code, date, band, sum(inbound) inbound, sum(ivr_ended) ivr, sum(answered) answered,
  sum(CBT004) abandoned, sum(CBT005) callback from read_parquet('{D}/panel/cbt_daytime_*.parquet', union_by_name=true) group by all""").df()
cbt.to_parquet(f"{OUT}/band_calls.parquet")

# ---- OC
oc = c.sql(f"""select gp_code, date, band, sum(CLINICAL) oc_clin, sum(ADMIN) oc_admin, sum(TOTAL) oc_total
  from '{D}/panel/oc_daytime_*.parquet' group by all""").df()
fr = []
with zipfile.ZipFile(f"{D}/oc_daytime_sep26.zip") as z:
    for n in z.namelist():
        x = pd.read_csv(z.open(n), usecols=["DATE", "GP_CODE", "SUBMISSION_TIME", "CLINICAL", "ADMIN", "TOTAL"])
        fr.append(x.groupby(["GP_CODE", "DATE", "SUBMISSION_TIME"], as_index=False).sum())
s = pd.concat(fr); s.columns = ["gp_code", "date", "band", "oc_clin", "oc_admin", "oc_total"]
s["date"] = pd.to_datetime(s.date)
oc = pd.concat([oc, s], ignore_index=True)
oc.to_parquet(f"{OUT}/band_oc.parquet")

dc = cbt.groupby(["gp_code", "date"], as_index=False)[["inbound", "ivr", "answered", "abandoned", "callback"]].sum(min_count=1)
do = oc.groupby(["gp_code", "date"], as_index=False)[["oc_clin", "oc_admin", "oc_total"]].sum()
d = dc.merge(do, on=["gp_code", "date"], how="outer")
d.to_parquet(f"{OUT}/daily.parquet")
print(d.shape, d.date.min(), d.date.max(), d.gp_code.nunique())
