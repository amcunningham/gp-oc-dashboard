"""Online consultation (OC) submissions, daily, around bank holidays. Daily OC exists in the repo for
Dec 2025-Jun 2026 (data/panel/oc_daytime_*.parquet), so it covers Christmas/New Year 2025-26 and the
2026 spring bank holidays (Good Friday 3 Apr, Easter Monday 6 Apr, 4 May, 25 May).
Fixed panel: practices with submissions in every month Dec 2025-Jun 2026. Normal day-of-week index from
complete clean weeks. Same expected-value method as ed_bank_holidays.py.
Also: GP phone calls and GPAD appointments for the 2026 spring bank holiday weeks (ED to be added
when the 2026 UKHSA bulletins are available).
Run from research/: PYTHONPATH=scripts python scripts/ed_bank_holidays_oc.py --zip GPAD_DAILY.zip"""
import argparse, zipfile
import pandas as pd
from ed_bank_holidays import expected

D = "data/ed_icb/"
BH = pd.to_datetime(["2025-12-25", "2025-12-26", "2026-01-01", "2026-04-03", "2026-04-06", "2026-05-04", "2026-05-25"])
POST = pd.to_datetime(["2025-12-29", "2026-01-02", "2026-04-07", "2026-05-05", "2026-05-26"])
XMAS = pd.date_range("2025-12-22", "2026-01-02")
OCM = pd.period_range("2025-12", "2026-06", freq="M").astype(str)
REF = ["2025-12-15", "2026-01-05"]


def clean_mask(ix):
    c = pd.Series(True, index=ix)
    c[ix.dayofweek >= 5] = False
    c[ix.isin(BH) | ix.isin(POST) | ix.isin(XMAS)] = False
    return c


def dow_idx(g):
    w = g.copy(); w["wk"] = w.index - pd.to_timedelta(w.index.dayofweek, "D")
    bad = set((BH.append(XMAS)) - pd.to_timedelta((BH.append(XMAS)).dayofweek, "D"))
    w = w[~w.wk.isin(bad)]; w = w[w.groupby("wk")[g.columns[0]].transform("size") == 7]
    m = w.groupby(w.index.dayofweek)[list(g.columns)].mean()
    return m / m.loc[1:4].mean(), w.wk.nunique()


def ratios(g, name):
    idx, n = dow_idx(g)
    print(f"{name}: normal idx from {n} weeks\n", idx.round(3).T)
    cl = clean_mask(g.index)
    return pd.DataFrame({c + "_ratio": g[c] / expected(g[c], idx[c], cl, REF) for c in g.columns}), idx


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--zip", required=True); a = ap.parse_args()
    oc = pd.concat(pd.read_parquet(f"data/panel/oc_daytime_{m}.parquet", columns=["gp_code", "date", "CLINICAL", "ADMIN", "TOTAL"])
                   for m in OCM)
    oc["m"] = oc.date.dt.to_period("M")
    s = oc.groupby(["gp_code", "m"]).TOTAL.sum().unstack()
    keep = s[(s > 0).sum(axis=1) == len(OCM)].index
    print(f"OC practices with submissions in all {len(OCM)} months: {len(keep)} of {oc.gp_code.nunique()}")
    og = oc[oc.gp_code.isin(keep)].groupby("date")[["TOTAL", "CLINICAL", "ADMIN"]].sum()
    og.columns = ["oc", "oc_clinical", "oc_admin"]
    r_oc, _ = ratios(og, "OC")

    cm = pd.period_range("2025-12", "2026-06", freq="M").astype(str)
    c = pd.concat(pd.read_parquet(f"data/panel/cbt_daytime_{m}.parquet", columns=["gp_code", "date", "inbound", "CBT004"])
                  for m in cm)
    c["m"] = c.date.dt.to_period("M")
    k = c.groupby("gp_code").m.nunique(); k = k[k == len(cm)].index
    cg = c[c.gp_code.isin(k)].groupby("date")[["inbound", "CBT004"]].sum()
    cg.columns = ["calls", "abandoned"]
    print(f"CBT practices in all {len(cm)} months: {len(k)}")
    r_c, _ = ratios(cg, "Calls")

    z = zipfile.ZipFile(a.zip); fr = []
    for m in ["Dec_25", "Jan_26", "Feb_26", "Mar_26", "Apr_26", "May_26", "Jun_26"]:
        x = pd.read_csv(z.open(f"SUB_ICB_LOCATION_CSV_{m}.csv"),
                        usecols=["Appointment_Date", "TIME_BETWEEN_BOOK_AND_APPT", "COUNT_OF_APPOINTMENTS"])
        same = x.TIME_BETWEEN_BOOK_AND_APPT.str.replace(r"\s+", " ", regex=True).str.strip() == "Same Day"
        x["gp_all"] = x.COUNT_OF_APPOINTMENTS; x["gp_sameday"] = x.COUNT_OF_APPOINTMENTS * same
        fr.append(x.groupby("Appointment_Date")[["gp_all", "gp_sameday"]].sum())
    ag = pd.concat(fr).groupby(level=0).sum(); ag.index = pd.to_datetime(ag.index, format="%d%b%Y"); ag = ag.sort_index()
    r_a, _ = ratios(ag, "Appointments")

    out = r_oc.join(r_c).join(r_a)
    out["oc_n"] = og.oc
    out.insert(0, "type", "")
    out.loc[out.index.isin(XMAS), "type"] = "Christmas period"
    out.loc[out.index.isin(POST), "type"] = "day after BH"
    out.loc[out.index.isin(BH), "type"] = "bank holiday"
    out.insert(0, "dow", out.index.day_name().str[:3])
    ed = pd.read_csv(D + "ed_gp_bank_holidays.csv", parse_dates=["date"]).set_index("date")[["ed_ratio"]]
    out = out.join(ed)
    out.round(3).to_csv(D + "gp_oc_bank_holidays_2526.csv")
    pd.set_option("display.width", 220)
    show = ["dow", "type", "ed_ratio", "oc_ratio", "oc_clinical_ratio", "calls_ratio", "abandoned_ratio", "gp_sameday_ratio"]
    for lo, hi in [("2025-12-15", "2026-01-11"), ("2026-03-30", "2026-04-12"), ("2026-05-04", "2026-05-08"),
                   ("2026-05-25", "2026-05-29")]:
        print(out.loc[lo:hi, show].round(2).to_string(), "\n")
    print("clean-day OC ratio SD %.3f" % out.oc_ratio[clean_mask(out.index).values].std())


if __name__ == "__main__":
    main()
