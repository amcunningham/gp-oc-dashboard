"""GP appointments by day of week, sub-ICB and ICB, April 2025 - March 2026 (matches the
ECDS 2025-26 A&E year used in ed_icb_dow.py).

Input: NHS England Appointments in General Practice, daily CSV, October 2026 edition
(SUB_ICB_LOCATION_CSV_<Mon>_<YY>.csv inside the zip), passed as --zip.
Output: data/ed_icb/gp_dow_2526_subicb.csv and gp_dow_2526_icb.csv

Monday index = Monday count / mean Tue-Fri count, per complete Mon-Fri week with no
bank holiday, averaged over weeks (counts pooled across weeks within an area).
Measures: all appointments, booked same day, GP booked same day, attended.

Run from research/:  python scripts/gp_dow_2526.py --zip <path to Appointments_GP_Daily zip>
"""
import argparse
import zipfile

import pandas as pd

MONTHS = ["Apr_25", "May_25", "Jun_25", "Jul_25", "Aug_25", "Sep_25", "Oct_25", "Nov_25",
          "Dec_25", "Jan_26", "Feb_26", "Mar_26"]
BANK_HOLS = pd.to_datetime(["2025-04-18", "2025-04-21", "2025-05-05", "2025-05-26", "2025-08-25",
                            "2025-12-25", "2025-12-26", "2026-01-01"])


def load(zpath):
    z = zipfile.ZipFile(zpath)
    parts = []
    for m in MONTHS:
        a = pd.read_csv(z.open(f"SUB_ICB_LOCATION_CSV_{m}.csv"),
                        usecols=["SUB_ICB_LOCATION_CODE", "ICB_ONS_CODE", "Appointment_Date", "APPT_STATUS",
                                 "HCP_TYPE", "TIME_BETWEEN_BOOK_AND_APPT", "COUNT_OF_APPOINTMENTS"])
        tb = a.TIME_BETWEEN_BOOK_AND_APPT.str.replace(r"\s+", " ", regex=True).str.strip()
        a["same"] = tb == "Same Day"
        a["all"] = a.COUNT_OF_APPOINTMENTS
        a["sameday"] = a.COUNT_OF_APPOINTMENTS * a.same
        a["gp_sameday"] = a.COUNT_OF_APPOINTMENTS * (a.same & (a.HCP_TYPE == "GP"))
        a["attended"] = a.COUNT_OF_APPOINTMENTS * (a.APPT_STATUS == "Attended")
        g = a.groupby(["SUB_ICB_LOCATION_CODE", "ICB_ONS_CODE", "Appointment_Date"])[
            ["all", "sameday", "gp_sameday", "attended"]].sum().reset_index()
        parts.append(g)
        print(m, len(a), "rows")
    d = pd.concat(parts)
    d["date"] = pd.to_datetime(d.Appointment_Date, format="%d%b%Y")
    return d.drop(columns="Appointment_Date")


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
    ap = argparse.ArgumentParser()
    ap.add_argument("--zip", required=True)
    a = ap.parse_args()
    d = load(a.zip)
    sub = monday_index(d, ["SUB_ICB_LOCATION_CODE", "ICB_ONS_CODE"])
    icb = monday_index(d, ["ICB_ONS_CODE"])
    sub.to_csv("data/ed_icb/gp_dow_2526_subicb.csv", index=False)
    icb.to_csv("data/ed_icb/gp_dow_2526_icb.csv", index=False)
    print(f"weeks used: {icb.n_weeks.iloc[0]}; sub-ICBs {len(sub)}; ICBs {len(icb)}")
    print(icb.describe().round(3).to_string())


if __name__ == "__main__":
    main()
