"""Build a compact copy of the GP appointment counts our analyses use, from the NHS England
'Appointments in General Practice' daily data (October 2026 edition, May 2024 - October 2026).

Output: data/ed_icb/gpad_daily_subicb.parquet, one row per sub-ICB location x appointment date:
  all         all appointments
  sameday     booked and held the same day (any staff)
  gp_sameday  same day, HCP_TYPE == GP
  attended    APPT_STATUS == Attended
Sub-ICB and ICB codes are as published in that edition (36 merged 2026 ICBs).

Run from research/:  python scripts/build_gpad_daily_subicb.py --zip <Appointments_GP_Daily zip>
"""
import argparse, re, zipfile
import pandas as pd


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--zip", required=True); a = ap.parse_args()
    z = zipfile.ZipFile(a.zip); parts = []
    for n in sorted(x for x in z.namelist() if re.match(r"SUB_ICB_LOCATION_CSV_\w{3}_\d{2}\.csv", x)):
        d = pd.read_csv(z.open(n), usecols=["SUB_ICB_LOCATION_CODE", "ICB_ONS_CODE", "Appointment_Date", "APPT_STATUS",
                                            "HCP_TYPE", "TIME_BETWEEN_BOOK_AND_APPT", "COUNT_OF_APPOINTMENTS"])
        same = d.TIME_BETWEEN_BOOK_AND_APPT.str.replace(r"\s+", " ", regex=True).str.strip() == "Same Day"
        c = d.COUNT_OF_APPOINTMENTS
        d = d.assign(all=c, sameday=c * same, gp_sameday=c * (same & (d.HCP_TYPE == "GP")),
                     attended=c * (d.APPT_STATUS == "Attended"))
        parts.append(d.groupby(["SUB_ICB_LOCATION_CODE", "ICB_ONS_CODE", "Appointment_Date"])
                     [["all", "sameday", "gp_sameday", "attended"]].sum().reset_index())
        print(n)
    g = pd.concat(parts)
    g["date"] = pd.to_datetime(g.Appointment_Date, format="%d%b%Y")
    g = g.drop(columns="Appointment_Date").groupby(["SUB_ICB_LOCATION_CODE", "ICB_ONS_CODE", "date"]).sum().reset_index()
    g[["all", "sameday", "gp_sameday", "attended"]] = g[["all", "sameday", "gp_sameday", "attended"]].astype("int64")
    g.sort_values(["date", "SUB_ICB_LOCATION_CODE"]).to_parquet("data/ed_icb/gpad_daily_subicb.parquet", index=False)
    print(len(g), "rows", g.date.min().date(), "to", g.date.max().date())


if __name__ == "__main__":
    main()
