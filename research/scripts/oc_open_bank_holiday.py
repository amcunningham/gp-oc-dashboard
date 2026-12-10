"""Do practices that keep online consultations (OC) open on a bank holiday have a smaller catch-up the next
working day? Practice-level, daily OC (dated files, Dec 2025 onwards) and cloud telephony.

Events (holiday -> next working day): 2026 Monday bank holidays 6 Apr, 4 May, 25 May, 31 Aug (primary);
New Year's Day Thu 1 Jan -> Fri 2 Jan 2026 (secondary).
Normal day = mean of the same weekday pair (holiday weekday, next-day weekday) in up to 4 nearest weeks
within +/-6 weeks, excluding bank holidays, days after them and 22 Dec-2 Jan, where both OC and call
data exist.
Exposure: OC on the holiday / practice's normal OC on that weekday.
  open = >= 25%; off = no submissions; partial (between) reported separately.
Eligible: normal OC on that weekday >= 10 and normal calls on the next weekday >= 50.
Outcomes on the next working day, practice actual / practice normal: calls, abandoned calls, OC,
calls + OC; and both days together (calls + OC on the holiday and the next day vs normal pair).
Run from research/: python scripts/oc_open_bank_holiday.py"""
import numpy as np, pandas as pd
import statsmodels.formula.api as smf

P = "data/panel/"
BH = pd.to_datetime(["2025-12-25", "2025-12-26", "2026-01-01", "2026-04-03", "2026-04-06", "2026-05-04",
                     "2026-05-25", "2026-08-31"])
EXCL = set(BH) | set(BH + pd.Timedelta(days=1)) | set(pd.date_range("2025-12-22", "2026-01-02")) | \
       {pd.Timestamp("2025-12-29"), pd.Timestamp("2026-04-07")}
EVENTS = [("2026-04-06", "2026-04-07", "primary"), ("2026-05-04", "2026-05-05", "primary"),
          ("2026-05-25", "2026-05-26", "primary"), ("2026-08-31", "2026-09-01", "primary"),
          ("2026-01-01", "2026-01-02", "secondary")]


def load():
    cm = pd.period_range("2025-11", "2026-09", freq="M").astype(str)
    c = pd.concat(pd.read_parquet(f"{P}cbt_daytime_{m}.parquet", columns=["gp_code", "date", "inbound", "CBT004"])
                  for m in cm).groupby(["gp_code", "date"]).sum().rename(columns={"inbound": "calls", "CBT004": "aband"})
    om = ["2025-12", "2026-01", "2026-02", "2026-03", "2026-04", "2026-05", "2026-06", "2026-08", "2026-09"]
    o = pd.concat(pd.read_parquet(f"{P}oc_daytime_{m}.parquet", columns=["gp_code", "date", "TOTAL"])
                  for m in om).groupby(["gp_code", "date"]).TOTAL.sum().rename("oc")
    dates_c = set(c.index.get_level_values(1)); dates_o = set(o.index.get_level_values(1))
    d = c.join(o, how="outer").fillna(0)
    return d, dates_c & dates_o


def normal_pairs(d1, d2, have):
    out = []
    for k in [1, -1, 2, -2, 3, -3, 4, -4, 5, -5, 6, -6]:
        a, b = d1 + pd.Timedelta(weeks=k), d2 + pd.Timedelta(weeks=k)
        if a not in EXCL and b not in EXCL and a in have and b in have:
            out.append((a, b))
        if len(out) == 4:
            break
    return out


def main():
    d, have = load()
    wide = {k: d[k].unstack(fill_value=0) for k in ["calls", "aband", "oc"]}
    rows = []
    for s1, s2, tier in EVENTS:
        d1, d2 = pd.Timestamp(s1), pd.Timestamp(s2)
        pairs = normal_pairs(d1, d2, have)
        n1 = [a for a, _ in pairs]; n2 = [b for _, b in pairs]
        f = pd.DataFrame({
            "oc_bh": wide["oc"][d1], "oc_n1": wide["oc"][n1].mean(axis=1),
            "calls_bh": wide["calls"][d1], "calls_n1": wide["calls"][n1].mean(axis=1),
            "calls_d2": wide["calls"][d2], "calls_n2": wide["calls"][n2].mean(axis=1),
            "aband_d2": wide["aband"][d2], "aband_n2": wide["aband"][n2].mean(axis=1),
            "oc_d2": wide["oc"][d2], "oc_n2": wide["oc"][n2].mean(axis=1)})
        f = f[(f.oc_n1 >= 10) & (f.calls_n2 >= 50)].copy()
        f["event"], f["tier"], f["n_normal"] = s1, tier, len(pairs)
        rows.append(f)
        print(s1, "normal pairs:", [a.date().isoformat() for a in n1])
    f = pd.concat(rows).reset_index().rename(columns={"index": "gp_code"})
    f["oc_bh_pct"] = 100 * f.oc_bh / f.oc_n1
    f["group"] = np.select([f.oc_bh_pct >= 25, f.oc_bh == 0], ["open", "off"], "partial")
    f["oc_share"] = f.oc_n2 / (f.oc_n2 + f.calls_n2)
    f["share_q"] = f.groupby("event").oc_share.transform(lambda s: pd.qcut(s, 4, labels=False))
    f.to_csv("data/ed_icb/oc_open_bank_holiday_practices.csv", index=False)

    def summ(g):
        return pd.Series({
            "practices": len(g),
            "OC on holiday % normal": 100 * g.oc_bh.sum() / g.oc_n1.sum(),
            "next-day calls %": 100 * g.calls_d2.sum() / g.calls_n2.sum(),
            "next-day abandoned %": 100 * g.aband_d2.sum() / g.aband_n2.sum(),
            "next-day OC %": 100 * g.oc_d2.sum() / g.oc_n2.sum(),
            "next-day calls+OC %": 100 * (g.calls_d2 + g.oc_d2).sum() / (g.calls_n2 + g.oc_n2).sum(),
            "two days calls+OC %": 100 * (g.calls_bh + g.oc_bh + g.calls_d2 + g.oc_d2).sum()
                                   / (g.calls_n1 + g.oc_n1 + g.calls_n2 + g.oc_n2).sum(),
            "normal OC share %": 100 * g.oc_n2.sum() / (g.oc_n2 + g.calls_n2).sum()})
    pd.set_option("display.width", 220)
    prim = f[f.tier == "primary"]
    print("\nPrimary (4 Monday bank holidays 2026), pooled:")
    print(prim.groupby("group").apply(summ).round(1).T.to_string())
    print("\nBy event (open vs off):")
    print(f[f.group != "partial"].groupby(["event", "group"]).apply(summ).round(1).to_string())

    # within-OC-share comparison and regression
    print("\nPrimary, by normal OC-share quartile (0 = most phone-based):")
    print(prim[prim.group != "partial"].groupby(["share_q", "group"]).apply(summ)[
        ["practices", "next-day calls %", "next-day calls+OC %", "two days calls+OC %", "normal OC share %"]].round(1).to_string())
    r = prim[prim.group != "partial"].copy()
    r["open"] = (r.group == "open").astype(int)
    r["y_calls"] = np.log(r.calls_d2.clip(lower=1) / r.calls_n2)
    r["y_cont"] = np.log((r.calls_d2 + r.oc_d2).clip(lower=1) / (r.calls_n2 + r.oc_n2))
    r["y_two"] = np.log((r.calls_bh + r.oc_bh + r.calls_d2 + r.oc_d2).clip(lower=1) / (r.calls_n1 + r.oc_n1 + r.calls_n2 + r.oc_n2))
    r["lsize"] = np.log(r.calls_n2 + r.oc_n2)
    for y in ["y_calls", "y_cont", "y_two"]:
        m = smf.ols(f"{y} ~ open + C(share_q) + lsize + C(event)", data=r).fit(
            cov_type="cluster", cov_kwds={"groups": pd.factorize(r.gp_code)[0]})
        b, lo, hi = m.params["open"], *m.conf_int().loc["open"]
        print(f"{y}: open vs off {100*(np.exp(b)-1):+.1f}% (95% CI {100*(np.exp(lo)-1):+.1f} to {100*(np.exp(hi)-1):+.1f}), n={int(m.nobs)}")
    # are the same practices open each time?
    op = prim.pivot_table(index="gp_code", columns="event", values="group", aggfunc="first")
    k = (op == "open").sum(axis=1)
    print("\nPractices open on k of the 4 holidays (among those eligible on all 4):")
    print(k[op.notna().all(axis=1)].value_counts().sort_index().to_string())


if __name__ == "__main__":
    main()
