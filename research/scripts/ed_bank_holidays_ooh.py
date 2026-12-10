"""GP out-of-hours (UKHSA GP OOH syndromic surveillance, sentinel providers) and NHS 111 (UKHSA remote health
advice: triaged calls, completed online assessments) around the 2025 bank holidays.
Normal day-of-week index from the complete normal weeks available in the bulletins we hold:
  OOH: 7-13 Apr and 8-14 Dec 2025; NHS 111: 8-14 and 15-21 Dec 2025 (no normal spring week; winter only).
Expected = week base (clean weekdays) x normal index, as in ed_bank_holidays.py. Christmas week uses the
base of the latest normal December week.
Run from research/: PYTHONPATH=scripts python scripts/ed_bank_holidays_ooh.py"""
import pandas as pd
from ed_bank_holidays import BH, POST, XMAS, expected

D = "data/ed_icb/"


def ratio(s, normal_weeks):
    norm = []
    for wk in normal_weeks:
        w = s.loc[pd.date_range(wk, periods=7)]
        norm.append((w / w.iloc[1:5].mean()).values)
    idx = pd.Series(sum(norm) / len(norm), index=range(7))
    print(f"normal {s.name} idx (Mon..Sun vs Tue-Fri):", idx.round(2).tolist())
    clean = pd.Series(True, index=s.index)
    clean[s.index.dayofweek >= 5] = False
    clean[s.index.isin(BH) | s.index.isin(POST) | s.index.isin(XMAS)] = False
    return s / expected(s, idx, clean, [normal_weeks[-1]])


def main():
    o = pd.read_csv(D + "ukhsa_gpooh_daily.csv", parse_dates=["date"]).set_index("date").ooh
    n = pd.read_csv(D + "ukhsa_111_daily.csv", parse_dates=["date"]).set_index("date")
    out = pd.DataFrame({"ooh": o, "ooh_ratio": ratio(o, ["2025-04-07", "2025-12-08"])})
    for c in ["nhs111_calls", "nhs111_online"]:
        out = out.join(pd.DataFrame({c: n[c], c + "_ratio": ratio(n[c], ["2025-12-08", "2025-12-15"])}), how="outer")
    ed = pd.read_csv(D + "ed_gp_bank_holidays.csv", parse_dates=["date"]).set_index("date")
    out = out.join(ed[["type", "ed_total", "ed_ratio", "gp_sameday_ratio", "calls_ratio"]])
    out.insert(0, "dow", out.index.day_name().str[:3])
    for c in ["ooh", "nhs111_calls", "ed_total"]:
        r = c.replace("_total", "") + "_ratio"
        out[c + "_excess"] = out[c] - out[c] / out[r]
    out.round(3).to_csv(D + "ooh_111_bank_holidays_2025.csv")
    pd.set_option("display.width", 220)
    cols = ["dow", "type", "ed_ratio", "ooh_ratio", "nhs111_calls_ratio", "nhs111_online_ratio", "gp_sameday_ratio",
            "calls_ratio", "ed_total_excess", "ooh_excess", "nhs111_calls_excess"]
    print(out[cols].round(2).round({"ed_total_excess": 0, "ooh_excess": 0, "nhs111_calls_excess": 0}).fillna("").to_string())


if __name__ == "__main__":
    main()
