"""GP out-of-hours (UKHSA GP OOH syndromic surveillance, sentinel providers) around bank holidays, 2025.
Normal day-of-week index from the two complete normal weeks available (7-13 Apr, 8-14 Dec 2025);
expected = week base (clean weekdays) x normal index, as in ed_bank_holidays.py. Christmas week
uses the 8-14 Dec base. Run from research/: PYTHONPATH=scripts python scripts/ed_bank_holidays_ooh.py"""
import pandas as pd
from ed_bank_holidays import BH, POST, XMAS, expected

D = "data/ed_icb/"


def main():
    o = pd.read_csv(D + "ukhsa_gpooh_daily.csv", parse_dates=["date"]).set_index("date").ooh
    norm = []
    for wk in ["2025-04-07", "2025-12-08"]:
        w = o.loc[pd.date_range(wk, periods=7)]
        norm.append((w / w.iloc[1:5].mean()).values)
    idx = pd.Series(sum(norm) / len(norm), index=range(7))
    print("normal OOH idx (Mon..Sun vs Tue-Fri):", idx.round(2).tolist())
    clean = pd.Series(True, index=o.index)
    clean[o.index.dayofweek >= 5] = False
    clean[o.index.isin(BH) | o.index.isin(POST) | o.index.isin(XMAS)] = False
    out = pd.DataFrame({"ooh": o, "ooh_ratio": o / expected(o, idx, clean, ["2025-12-08"])})
    ed = pd.read_csv(D + "ed_gp_bank_holidays.csv", parse_dates=["date"]).set_index("date")
    out = out.join(ed[["type", "ed_total", "ed_ratio", "gp_sameday_ratio", "calls_ratio"]])
    out.insert(0, "dow", out.index.day_name().str[:3])
    out["ooh_excess"] = out.ooh - out.ooh / out.ooh_ratio
    out["ed_excess"] = out.ed_total - out.ed_total / out.ed_ratio
    out.round(3).to_csv(D + "ooh_bank_holidays_2025.csv")
    pd.set_option("display.width", 200)
    print(out.round({"ooh_ratio": 2, "ed_ratio": 2, "gp_sameday_ratio": 2, "calls_ratio": 2, "ooh_excess": 0,
                     "ed_excess": 0}).fillna("").to_string())


if __name__ == "__main__":
    main()
