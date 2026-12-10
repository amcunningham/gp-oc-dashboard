"""National A&E arrivals by hour and day of week, 2025-26 (ECDS National Report Tables,
'Time of day distribution'), split into ambulance and walk-in (= total - ambulance).

Question: when is the Monday and weekend excess in A&E, and is it walk-in or ambulance?

Input: data/ed_icb/ecds_national_tables_2526.xlsx (NHS England ECDS National Report Tables, Hospital A&E Activity 2025-26); override with --xlsx
Output: data/ed_icb/ed_hour_dow_2526.csv (long), ed_hour_ratios_2526.csv; printed summary.
Run from research/:  python scripts/ed_time_of_week.py
"""
import argparse

import openpyxl
import pandas as pd

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def load(path):
    ws = openpyxl.load_workbook(path, read_only=True)["Time of day distribution"]
    rows = list(ws.iter_rows(values_only=True))
    hdr = next(i for i, r in enumerate(rows) if r[0] == "Reporting Period")
    out = []
    for r in rows[hdr + 1:]:
        if r[0] in DAYS and r[1] in ("Total", "Number of A&E attendances where patient arrived by ambulance"):
            kind = "total" if r[1] == "Total" else "ambulance"
            for h in range(24):
                out.append(dict(day=r[0], hour=h, kind=kind, n=r[2 + h]))
    d = pd.DataFrame(out).pivot_table(index=["day", "hour"], columns="kind", values="n").reset_index()
    d["walkin"] = d.total - d.ambulance
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--xlsx", default="data/ed_icb/ecds_national_tables_2526.xlsx")
    d = load(ap.parse_args().xlsx)
    d.to_csv("data/ed_icb/ed_hour_dow_2526.csv", index=False)

    w = d.pivot(index="hour", columns="day", values="walkin")[DAYS]
    a = d.pivot(index="hour", columns="day", values="ambulance")[DAYS]
    tf_w = w[["Tuesday", "Wednesday", "Thursday", "Friday"]].mean(axis=1)
    tf_a = a[["Tuesday", "Wednesday", "Thursday", "Friday"]].mean(axis=1)
    r = pd.DataFrame({"tf_walkin": tf_w,
                      "mon_walkin_idx": w.Monday / tf_w, "sat_walkin_idx": w.Saturday / tf_w,
                      "sun_walkin_idx": w.Sunday / tf_w,
                      "mon_amb_idx": a.Monday / tf_a, "sat_amb_idx": a.Saturday / tf_a,
                      "sun_amb_idx": a.Sunday / tf_a,
                      "mon_excess_walkin": w.Monday - tf_w})
    r.to_csv("data/ed_icb/ed_hour_ratios_2526.csv")

    tot = d.groupby("day")[["total", "ambulance", "walkin"]].sum().loc[DAYS]
    tf = tot.loc[["Tuesday", "Wednesday", "Thursday", "Friday"]].mean()
    print("Whole-day index vs mean Tue-Fri:")
    print((tot / tf).round(3).to_string())
    ex = r.mon_excess_walkin
    print(f"\nMonday walk-in excess over Tue-Fri: {ex.sum():,.0f}/yr; "
          f"{ex[8:12].sum() / ex.sum():.0%} of it arrives 08:00-11:59, "
          f"{ex[8:18].sum() / ex.sum():.0%} 08:00-17:59")
    print("\nBy hour (walk-in index vs Tue-Fri; ambulance index):")
    print(r.drop(columns=["tf_walkin"]).round(2).to_string())

    # GP core hours (08:00-18:29) vs out of hours, walk-in
    core = list(range(8, 18))
    for day in ["Monday", "Saturday", "Sunday"]:
        print(f"{day}: walk-ins 08-18h idx {w.loc[core, day].sum() / tf_w[core].sum():.3f}; "
              f"other hours idx {w.drop(core)[day].sum() / tf_w.drop(core).sum():.3f}")


if __name__ == "__main__":
    main()
