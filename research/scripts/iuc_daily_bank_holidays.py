"""NHS 111 (IUC ADC) daily volumes and dispositions on bank holidays, England.

Source: NHS England IUC ADC provisional raw weekly files (daily counts for 28 IUC
contract areas): Aug 2025, Sep 2025, Dec 2025, Jan 2026, May 2026, in data/iuc/.
Item definitions: IUC ADC Specification 2026-27.

Each bank holiday is compared with the mean of the same weekday in the same month,
excluding bank holidays and 24 Dec - 2 Jan. BRISDOC (Bristol, N Somerset & S Glos)
did not report 22-28 Dec 2025 and is dropped from all of December.
Sentinel A&E ratios (observed / expected) are from data/ed_icb/ed_gp_bank_holidays.csv.
"""
import glob
import pandas as pd

ITEMS = {"A01": "calls received", "C01": "calls triaged", "E02": "ambulance",
         "E03": "recommended ETC", "E04": "recommended Type 1/2 ED",
         "E16": "self-care", "E34": "recommended primary care",
         "G03": "booked GP practice/hub", "G05": "booked IUC treatment service",
         "G09": "booked slot Type 1/2 ED"}
DISP = ["E02", "E03", "E05", "E12", "E13", "E14", "E15", "E16", "E18", "E34"]  # sum = E01
BH = pd.to_datetime(["2025-08-25", "2025-12-25", "2025-12-26", "2026-01-01",
                     "2026-05-04", "2026-05-25"])
HOLIDAY_PERIOD = pd.date_range("2025-12-24", "2026-01-02")

frames = []
for f in sorted(glob.glob("data/iuc/Provisional-IUCADC-Raw-*.csv")):
    d = pd.read_csv(f)
    d.columns = [c.upper() for c in d.columns]
    d["date"] = pd.to_datetime(d.DATE, dayfirst=True)
    if d.date.dt.month.iloc[0] == 12:
        d = d[~d.CONTRACT_CODE.isin(["111AI5"])]  # BRISDOC
    frames.append(d)
d = pd.concat(frames)
assert d[d.date.dt.month == 12].CONTRACT_CODE.nunique() == 27

w = d.pivot_table(index="date", columns="ITEM_NUMBER", values="VALUE", aggfunc="sum")
w["E01"] = w[DISP].sum(axis=1)
w["dow"] = w.index.dayofweek
w["month"] = w.index.to_period("M")
w["bh"] = w.index.isin(BH)
w["ordinary"] = ~w.bh & ~w.index.isin(HOLIDAY_PERIOD)

cols = list(ITEMS) + ["E01"]
rows = []
for day in BH:
    comp = w[w.ordinary & (w.dow == day.dayofweek) & (w.month == day.to_period("M"))]
    obs, exp = w.loc[day, cols], comp[cols].mean()
    r = {"date": day.date(), "dow": day.day_name()[:3], "n_comparators": len(comp)}
    for c in cols:
        r[f"{c}_obs"], r[f"{c}_exp"] = obs[c], round(exp[c])
        r[f"{c}_ratio"] = round(obs[c] / exp[c], 3)
    r["ed_per100_obs"] = round(obs.E04 / obs.C01 * 100, 2)
    r["ed_per100_exp"] = round(exp.E04 / exp.C01 * 100, 2)
    rows.append(r)
bh = pd.DataFrame(rows)

ed = pd.read_csv("data/ed_icb/ed_gp_bank_holidays.csv", parse_dates=["date"])
ed["date"] = ed.date.dt.date
bh = bh.merge(ed[["date", "n_eds", "ed_total", "ed_ratio"]], on="date", how="left")
bh["ed_sentinel_shortfall"] = (bh.ed_total / bh.ed_ratio - bh.ed_total).round()

# ordinary days: weekday pattern
o = w[w.ordinary].copy()
o["day"] = o.dow.map(dict(enumerate(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"])))
o["ed_per100"] = o.E04 / o.C01 * 100
o["pc_per100"] = o.E34 / o.C01 * 100
o["gp_booked_per100"] = o.G03 / o.C01 * 100
wk = o.groupby("day")[["C01", "E04", "E34", "G03", "ed_per100", "pc_per100", "gp_booked_per100"]].mean()
wk = wk.reindex(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]).round(1)

pd.set_option("display.width", 250)
show = ["date", "dow", "n_comparators"] + [f"{c}_{s}" for c in ["C01", "E04", "E34", "E02", "G03", "G05"] for s in ("obs", "exp", "ratio")]
out = ("== Bank holidays vs same weekday in same month (England, 28 contract areas; Dec 27)\n"
       + bh[show].to_string(index=False)
       + "\n\n== 111 Type 1/2 ED recommendations per 100 triaged, and sentinel A&E\n"
       + bh[["date", "dow", "ed_per100_obs", "ed_per100_exp", "E04_obs", "E04_exp", "n_eds", "ed_ratio", "ed_sentinel_shortfall"]].to_string(index=False)
       + "\n\nMean extra 111 ED recommendations per bank holiday: "
       + f"{(bh.E04_obs - bh.E04_exp).mean():.0f}; mean sentinel A&E shortfall: {bh.ed_sentinel_shortfall.mean():.0f}\n"
       + "\n== Ordinary days, mean by weekday (5 months)\n" + wk.to_string() + "\n")
open("data/iuc/run_output_iuc_bank_holidays.txt", "w").write(out)
bh.to_csv("data/iuc/iuc_bank_holidays.csv", index=False)
w.drop(columns=["month"]).to_csv("data/iuc/iuc_daily_england.csv")
print(out)
