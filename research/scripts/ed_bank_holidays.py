"""Bank holiday and post-bank-holiday ED (UKHSA EDSS sentinel Type 1) vs GP (GPAD daily) in 2025-26.

Expected value for each day = week base x normal day-of-week index.
  - Normal day-of-week index (relative to Tue-Fri mean):
      ED: ECDS 2025-26 national totals by day of arrival (ed_hour_dow_2526.csv)
      GP: GPAD daily, national, 44 complete non-bank-holiday weeks Apr 25-Mar 26 (daily data read to Jun 26)
  - Week base: from that week's 'clean' weekdays (not a bank holiday, not the working day after one,
    not 22 Dec-2 Jan). ED uses attendances per reporting ED because the sentinel set changes weekly.
    Christmas/New Year weeks have no clean days: base = mean of the 15-21 Dec and 5-11 Jan weeks.
Usage: PYTHONPATH=scripts python scripts/ed_bank_holidays.py --zip GPAD_DAILY.zip
"""
import argparse, zipfile
import numpy as np, pandas as pd

D = "data/ed_icb/"
BH = pd.to_datetime(["2025-04-18", "2025-04-21", "2025-05-05", "2025-05-26", "2025-08-25",
                     "2025-12-25", "2025-12-26", "2026-01-01",
                     "2026-04-03", "2026-04-06", "2026-05-04", "2026-05-25"])
POST = pd.to_datetime(["2025-04-22", "2025-05-06", "2025-05-27", "2025-08-26", "2025-12-29", "2026-01-02",
                       "2026-04-07", "2026-05-05", "2026-05-26"])
XMAS = pd.date_range("2025-12-22", "2026-01-02")
DOW = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
MONTHS = ["Apr_25", "May_25", "Jun_25", "Jul_25", "Aug_25", "Sep_25", "Oct_25", "Nov_25", "Dec_25",
          "Jan_26", "Feb_26", "Mar_26", "Apr_26", "May_26", "Jun_26"]


def gp_daily(zpath):
    z = zipfile.ZipFile(zpath); out = []
    for m in MONTHS:
        a = pd.read_csv(z.open(f"SUB_ICB_LOCATION_CSV_{m}.csv"),
                        usecols=["Appointment_Date", "TIME_BETWEEN_BOOK_AND_APPT", "HCP_TYPE", "COUNT_OF_APPOINTMENTS"])
        same = a.TIME_BETWEEN_BOOK_AND_APPT.str.replace(r"\s+", " ", regex=True).str.strip() == "Same Day"
        a["gp_all"] = a.COUNT_OF_APPOINTMENTS
        a["gp_sameday"] = a.COUNT_OF_APPOINTMENTS * same
        a["gp_gp_sameday"] = a.COUNT_OF_APPOINTMENTS * (same & (a.HCP_TYPE == "GP"))
        out.append(a.groupby("Appointment_Date")[["gp_all", "gp_sameday", "gp_gp_sameday"]].sum())
    g = pd.concat(out).groupby(level=0).sum()
    g.index = pd.to_datetime(g.index, format="%d%b%Y")
    return g.sort_index()


def gp_normal_idx(g):
    g = g.loc[:"2026-03-31"].copy(); g["wk"] = g.index - pd.to_timedelta(g.index.dayofweek, "D")
    bad = set((BH - pd.to_timedelta(BH.dayofweek, "D")))
    w = g[~g.wk.isin(bad)]
    w = w[w.groupby("wk").gp_all.transform("size") == 7]
    w["dow"] = w.index.dayofweek
    m = w.groupby("dow")[["gp_all", "gp_sameday", "gp_gp_sameday"]].mean()
    return m / m.loc[1:4].mean(), w.wk.nunique()


def expected(s, idx, clean_mask, xmas_ref_weeks):
    """s: daily series; idx: Series by dow (0-6); returns expected series."""
    df = pd.DataFrame({"v": s}); df["dow"] = df.index.dayofweek
    df["wk"] = df.index - pd.to_timedelta(df.dow, "D")
    df["i"] = df.dow.map(idx)
    c = df[clean_mask.reindex(df.index).fillna(False).values]
    base = c.groupby("wk").v.sum() / c.groupby("wk").i.sum()
    ref = base.reindex(pd.to_datetime(xmas_ref_weeks)).mean()
    df["base"] = df.wk.map(base).fillna(ref)
    return df.base * df.i


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--zip", required=True); a = ap.parse_args()
    ed = pd.read_csv(D + "ukhsa_edss_daily.csv", parse_dates=["date"]).set_index("date")
    ed["rate"] = ed.total / ed.n_eds
    e = pd.read_csv(D + "ed_hour_dow_2526.csv").groupby("day").total.sum().reindex(DOW)
    ed_idx = pd.Series((e / e.iloc[1:5].mean()).values, index=range(7))

    g = gp_daily(a.zip)
    gidx, nwk = gp_normal_idx(g)

    days = ed.index
    clean = pd.Series(True, index=g.index.union(days))
    clean[clean.index.dayofweek >= 5] = False
    clean[clean.index.isin(BH) | clean.index.isin(POST) | clean.index.isin(XMAS)] = False
    ref = ["2025-12-15", "2026-01-05"]

    out = pd.DataFrame(index=days)
    out["dow"] = days.day_name().str[:3]
    out["type"] = np.select([days.isin(BH), days.isin(POST), days.isin(XMAS)],
                            ["bank holiday", "day after BH", "Christmas period"], "")
    out["n_eds"] = ed.n_eds
    out["ed_total"] = ed.total
    out["ed_ratio"] = ed.rate / expected(ed.rate, ed_idx, clean, ref)
    for c in ["gp_all", "gp_sameday", "gp_gp_sameday"]:
        gg = g[c]
        out[c] = gg.reindex(days)
        out[c + "_ratio"] = (gg / expected(gg, gidx[c], clean, ref)).reindex(days)
    out.round(3).to_csv(D + "ed_gp_bank_holidays.csv")

    print("Normal ED day-of-week idx (ECDS 25-26):", ed_idx.round(3).tolist())
    print(f"Normal GP idx ({nwk} weeks):\n", gidx.round(3))
    pd.set_option("display.width", 200)
    print(out.round({"ed_ratio": 2, "gp_all_ratio": 2, "gp_sameday_ratio": 2, "gp_gp_sameday_ratio": 2})
          .drop(columns=["gp_all", "gp_sameday", "gp_gp_sameday"]).to_string())

    # check: how well does the method predict clean days?
    cl = out[clean.reindex(out.index).values]
    print("\nClean-day ED ratio: mean %.3f sd %.3f n %d" % (cl.ed_ratio.mean(), cl.ed_ratio.std(), len(cl)))
    wk = out[(out.index.dayofweek >= 5) & (out.type == "")]
    print("Ordinary weekend ED ratio: mean %.3f sd %.3f n %d" % (wk.ed_ratio.mean(), wk.ed_ratio.std(), len(wk)))
    # BH Monday + following Tuesday combined
    print("\nBH Monday + Tuesday combined (actual/expected):")
    for m in ["2025-04-21", "2025-05-05", "2025-05-26", "2025-08-25"]:
        d = pd.to_datetime([m]).append(pd.to_datetime([m]) + pd.Timedelta(days=1))
        r = out.loc[d]
        exp_ed = (r.ed_total / r.ed_ratio).sum(); exp_gp = (r.gp_all / r.gp_all_ratio).sum()
        print(f"  {m}: ED {r.ed_total.sum()/exp_ed:.3f}  GP all {r.gp_all.sum()/exp_gp:.3f}")


if __name__ == "__main__":
    main()
