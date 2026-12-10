"""GP appointments by day of week, sub-ICB and ICB, April 2025 - March 2026 (matches the
ECDS 2025-26 A&E year used in ed_icb_dow.py).

Input: data/ed_icb/gpad_daily_subicb.parquet (built by build_gpad_daily_subicb.py from the NHS England
Appointments in General Practice daily data, October 2026 edition).
Output: data/ed_icb/gp_dow_2526_subicb.csv and gp_dow_2526_icb.csv

Monday index = Monday count / mean Tue-Fri count, per complete Mon-Fri week with no
bank holiday, averaged over weeks (counts pooled across weeks within an area).
Measures: all appointments, booked same day, GP booked same day, attended.

Run from research/:  python scripts/gp_dow_2526.py
"""
import pandas as pd

MONTHS = ["Apr_25", "May_25", "Jun_25", "Jul_25", "Aug_25", "Sep_25", "Oct_25", "Nov_25",
          "Dec_25", "Jan_26", "Feb_26", "Mar_26"]
BANK_HOLS = pd.to_datetime(["2025-04-18", "2025-04-21", "2025-05-05", "2025-05-26", "2025-08-25",
                            "2025-12-25", "2025-12-26", "2026-01-01"])


def load(path="data/ed_icb/gpad_daily_subicb.parquet"):
    d = pd.read_parquet(path)
    return d[(d.date >= "2025-04-01") & (d.date <= "2026-03-31")]


def monday_index(d, keys):
    d = d.copy()
    d["dow"] = d.date.dt.dayofweek
    d["wk"] = d.date - pd.to_timedelta(d.dow, unit="D")
    wd = d[d.dow < 5]
    bh_weeks = set((BANK_HOLS - pd.to_timedelta(BANK_HOLS.dayofweek, unit="D")))
    full = wd.groupby("wk").dow.nunique()
    weeks = [w for w in full[full == 5].index if w not in bh_weeks]
    wd = wd[wd.wk.isin(weeks)]
    g = wd.groupby(keys + ["dow"])[["all", "sameday", "gp_sameday", "attended"]].sum()
    out = {}
    for c in ["all", "sameday", "gp_sameday", "attended"]:
        u = g[c].unstack("dow")
        out[f"{c}_mon_idx"] = u[0] / u[[1, 2, 3, 4]].mean(axis=1)
    o = pd.DataFrame(out)
    o["sameday_share"] = 100 * g["sameday"].groupby(keys).sum() / g["all"].groupby(keys).sum()
    o["mon_sameday_share"] = 100 * g["sameday"].xs(0, level="dow") / g["all"].xs(0, level="dow")
    o["appts_year"] = d.groupby(keys)["all"].sum()
    o["n_weeks"] = len(weeks)
    # Weekend provision (enhanced access etc.), same non-bank-holiday weeks, all 7 days
    wk = d[d.wk.isin(weeks)]
    gw = wk.groupby(keys + ["dow"])["all"].sum().unstack("dow").reindex(columns=range(7), fill_value=0)
    o["sat_share"] = 100 * gw[5] / gw.sum(axis=1)
    o["sun_share"] = 100 * gw[6] / gw.sum(axis=1)
    o["wkend_idx"] = gw[[5, 6]].mean(axis=1) / gw[[1, 2, 3, 4]].mean(axis=1)
    o["wkend_appts_per_wk"] = (gw[5] + gw[6]) / len(weeks)
    return o.reset_index()


def main():
    d = load()
    sub = monday_index(d, ["SUB_ICB_LOCATION_CODE", "ICB_ONS_CODE"])
    icb = monday_index(d, ["ICB_ONS_CODE"])
    sub.to_csv("data/ed_icb/gp_dow_2526_subicb.csv", index=False)
    icb.to_csv("data/ed_icb/gp_dow_2526_icb.csv", index=False)
    print(f"weeks used: {icb.n_weeks.iloc[0]}; sub-ICBs {len(sub)}; ICBs {len(icb)}")
    print(icb.describe().round(3).to_string())


if __name__ == "__main__":
    main()
