"""Add GP phone calls (cloud-based telephony, daily by practice) to the bank holiday analysis.
Fixed panel: practices reporting in every month Apr 2025-Jan 2026. Measures (all daily bands):
inbound calls, abandoned in queue (CBT004), callback requested (CBT005), answered (CBT003).
Normal day-of-week index from complete non-bank-holiday weeks Apr 2025-Jan 2026; same expected-value
method as ed_bank_holidays.py. Run from research/: PYTHONPATH=scripts python scripts/ed_bank_holidays_calls.py"""
import glob
import pandas as pd
from ed_bank_holidays import BH, POST, XMAS, expected

D = "data/ed_icb/"
MONTHS = pd.period_range("2025-04", "2026-01", freq="M").astype(str)
COLS = {"inbound": "calls", "CBT004": "abandoned", "CBT005": "callback", "answered": "answered"}


def main():
    frames = [pd.read_parquet(f"data/panel/cbt_daytime_{m}.parquet",
                              columns=["gp_code", "date", "inbound", "answered", "CBT004", "CBT005"]) for m in MONTHS]
    c = pd.concat(frames)
    c["m"] = c.date.dt.to_period("M")
    keep = c.groupby("gp_code").m.nunique()
    keep = keep[keep == len(MONTHS)].index
    print(f"practices in all {len(MONTHS)} months: {len(keep)} of {c.gp_code.nunique()}")
    g = c[c.gp_code.isin(keep)].groupby("date")[list(COLS)].sum().rename(columns=COLS)

    # normal day-of-week index from complete clean weeks
    w = g.copy(); w["wk"] = w.index - pd.to_timedelta(w.index.dayofweek, "D")
    bad = set(BH - pd.to_timedelta(BH.dayofweek, "D")) | set(XMAS - pd.to_timedelta(XMAS.dayofweek, "D"))
    w = w[~w.wk.isin(bad)]; w = w[w.groupby("wk").calls.transform("size") == 7]
    m = w.groupby(w.index.dayofweek)[list(COLS.values())].mean()
    idx = m / m.loc[1:4].mean()
    print(f"normal idx ({w.wk.nunique()} weeks):\n", idx.round(3))

    clean = pd.Series(True, index=g.index)
    clean[g.index.dayofweek >= 5] = False
    clean[g.index.isin(BH) | g.index.isin(POST) | g.index.isin(XMAS)] = False
    out = pd.read_csv(D + "ed_gp_bank_holidays.csv", parse_dates=["date"]).set_index("date")
    for col in COLS.values():
        out[col] = g[col].reindex(out.index)
        out[col + "_ratio"] = (g[col] / expected(g[col], idx[col], clean, ["2025-12-15", "2026-01-05"])).reindex(out.index)
    out["abandon_rate"] = out.abandoned / out.calls
    out.round(3).to_csv(D + "ed_gp_bank_holidays.csv")
    pd.set_option("display.width", 220)
    show = ["dow", "type", "ed_ratio", "gp_sameday_ratio", "calls_ratio", "abandoned_ratio", "callback_ratio", "abandon_rate"]
    print(out[out.index.dayofweek < 5][show].round(2).to_string())
    # usual abandonment rate on clean days
    cl = out[clean.reindex(out.index).fillna(False).values]
    print("\nclean-day calls ratio sd %.3f; abandon rate clean Tue %.3f, clean Mon %.3f" % (
        cl.calls_ratio.std(), cl[cl.index.dayofweek == 1].abandon_rate.mean(), cl[cl.index.dayofweek == 0].abandon_rate.mean()))


if __name__ == "__main__":
    main()
