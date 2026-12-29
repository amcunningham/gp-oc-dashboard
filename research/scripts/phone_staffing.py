"""
Estimate how many call handlers each practice needs, by time of day (phone_staffing.html).

Run from the repo root:
    python research/scripts/phone_staffing.py --cbt research/data/cbt_daytime_sep26.zip

Demand is calls that got past the recorded menu: CBT003 answered + CBT004 ended in queue + CBT005
callback requested (= CBT001 inbound - CBT002 ended in menu). Handlers come from Erlang C: the smallest
number that answers a target share of calls within a target wait. Handling time is NOT in the files held
here, so it is an assumption (default 3 minutes); the page lets the reader change it.

Rates are averages over days on which the practice had any calls, for Mondays and for Tuesday-Friday.
Left out: practices whose call times look UTC-shifted (oc_timefix), and practices with thin data.
Outputs: phone_staffing.json (page data) and research/data/phone_staffing_sep26/*.csv
"""
import argparse, io, json, math, os, sys, zipfile
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
import oc_timefix

BANDS = ["08:00-09:59", "10:00-11:59", "12:00-13:59", "14:00-15:59", "16:00-17:59", "18:00-18:29"]
HOURS = [2, 2, 2, 2, 2, 0.5]


def erlang_c(n, load):
    """Probability a call has to wait with n handlers (n > load)."""
    b = 1.0
    for k in range(1, n + 1):
        b = load * b / (k + load * b)
    return b / (1 - (load / n) * (1 - b))


def handlers(calls_per_hour, aht_min=3.0, target=0.8, wait_s=120):
    load = calls_per_hour * aht_min / 60
    if load <= 0:
        return 0
    n = math.floor(load) + 1
    while 1 - erlang_c(n, load) * math.exp(-(n - load) * wait_s / (aht_min * 60)) < target:
        n += 1
    return n


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cbt", default="research/data/cbt_daytime_sep26.zip")
    p.add_argument("--list", default="research/data/list_jul26.csv")
    p.add_argument("--out", default="research/data/phone_staffing_sep26")
    a = p.parse_args()
    os.makedirs(a.out, exist_ok=True)

    fr = []
    with zipfile.ZipFile(a.cbt) as z:
        for n in z.namelist():
            if n.lower().endswith(".csv") and "unmapped" not in n.lower():
                fr.append(pd.read_csv(io.BytesIO(z.read(n)), usecols=["Date", "PRACTICE_CODE", "Indicator", "Time_Category", "Value"]))
    d = pd.concat(fr, ignore_index=True)
    d["Date"] = pd.to_datetime(d.Date)
    d["Time_Category"] = d.Time_Category.str.replace(" ", "")
    d = d[d.Date.dt.dayofweek < 5]
    utc = oc_timefix.cbt_utc_practices(d[d.Indicator == "CBT001"], gp="PRACTICE_CODE", date="Date",
                                       band="Time_Category", val="Value", label="staffing")
    w = d.pivot_table(index=["PRACTICE_CODE", "Date", "Time_Category"], columns="Indicator", values="Value",
                      aggfunc="sum").fillna(0)
    gap = (w.CBT001 - w[["CBT002", "CBT003", "CBT004", "CBT005"]].sum(axis=1)).abs().sum() / w.CBT001.sum()
    print(f"outcomes vs inbound: total absolute difference {gap:.3%} of inbound")
    w["queue"] = w[["CBT003", "CBT004", "CBT005"]].sum(axis=1)
    w["answered"] = w.CBT003
    w = w.loc[w.index.get_level_values(2).isin(BANDS), ["CBT001", "queue", "answered"]]

    day = w.groupby(level=[0, 1]).sum()
    day = day[day.CBT001 > 0]
    dt = pd.Series(np.where(day.index.get_level_values(1).dayofweek == 0, "mon", "tf"), index=day.index)
    nd = dt.groupby([dt.index.get_level_values(0), dt]).size().unstack(fill_value=0)
    tot = day.groupby(level=0).sum()
    thin = set(nd.index[(nd.mon < 3) | (nd.tf < 12)]) | set(tot.index[(tot.CBT001 < 200) | (tot.queue < 0.05 * tot.CBT001)])
    keep = [c for c in nd.index if c not in utc and c not in thin]
    print(f"practices: {len(nd)} with calls, {len(utc)} UTC-shifted, {len(thin - utc)} thin data, {len(keep)} used")

    r = w.reset_index()
    r["day"] = np.where(r.Date.dt.dayofweek == 0, "mon", "tf")
    r = r[r.PRACTICE_CODE.isin(keep)].groupby(["PRACTICE_CODE", "day", "Time_Category"])[["queue", "answered"]].sum()
    idx = pd.MultiIndex.from_product([keep, ["mon", "tf"], BANDS], names=["gp_code", "day", "band"])
    r = r.reindex(idx).fillna(0).reset_index()
    r["days"] = [nd.at[g, k] for g, k in zip(r.gp_code, r.day)]
    hrs = dict(zip(BANDS, HOURS))
    for c in ["queue", "answered"]:
        r[c + "_ph"] = r[c] / r.days / r.band.map(hrs)          # average calls per hour
    lst = pd.read_csv(a.list).set_index("gp_code").iloc[:, 0]
    r["list"] = r.gp_code.map(lst)
    r["need3"] = [handlers(x) for x in r.queue_ph]
    r.drop(columns=["queue", "answered"]).round(2).to_csv(f"{a.out}/practice_band.csv", index=False)

    q = lambda s, x: s.quantile(x)
    s = r.groupby(["day", "band"]).agg(calls_ph=("queue_ph", "median"), answered_ph=("answered_ph", "median"),
        p10=("need3", lambda s: q(s, .1)), p25=("need3", lambda s: q(s, .25)), median=("need3", "median"),
        p75=("need3", lambda s: q(s, .75)), p90=("need3", lambda s: q(s, .9))).round(2)
    s.to_csv(f"{a.out}/national_summary.csv"); print(s)

    m = r[(r.day == "mon") & (r.band == BANDS[0]) & r.list.notna()].copy()
    t = [dict(aht=h, **{f"p{int(x*100)}": pd.Series([handlers(c, h) for c in m.queue_ph]).quantile(x) for x in (.1, .5, .9)}) for h in (2, 3, 4, 5, 6)]
    t = pd.DataFrame(t); t.to_csv(f"{a.out}/sensitivity_aht.csv", index=False); print(t)
    m["size"] = pd.qcut(m.list, 5)
    m["per10k"] = m.need3 / m.list * 1e4; m["c10k"] = m.queue_ph / m.list * 1e4
    z = m.groupby("size", observed=True).agg(n=("list", "size"), lo=("list", "min"), hi=("list", "max"), calls_ph=("queue_ph", "median"),
        need=("need3", "median"), need_mean=("need3", "mean"), calls_per10k=("c10k", "median"), per10k=("per10k", "median")).round(2)
    z.to_csv(f"{a.out}/by_list_size.csv"); print(z)

    names = {x["c"]: x["n"] for x in json.load(open("practice_portraits.json"))["index"]}
    jn = pd.read_csv("research/data/cbt_jun26/cbt_waiting_jun26_practice.csv").dropna(subset=["gp_code"])
    for c, n in zip(jn.gp_code, jn.gp_name):
        names.setdefault(c, str(n).title())
    P = {}
    for g, x in r.groupby("gp_code"):
        l = x["list"].iloc[0]
        P[g] = [names.get(g, g), None if pd.isna(l) else int(l)] + [
            [round(v, 1) for v in x.loc[x.day == k, c]] for k in ("mon", "tf") for c in ("queue_ph", "answered_ph")]
    out = {g: [names.get(g, g), "utc" if g in utc else "thin"] for g in sorted((utc | thin) & set(nd.index))}
    typ = [[round(float(s.loc[(k, b), c]), 1) for b in BANDS] for k in ("mon", "tf") for c in ("calls_ph", "answered_ph")]
    json.dump({"month": "2026-09", "bands": BANDS, "typical": typ, "practices": P, "left_out": out},
              open("phone_staffing.json", "w"), separators=(",", ":"), ensure_ascii=False)
    print("unnamed:", sum(g not in names for g in nd.index), "json KB:", os.path.getsize("phone_staffing.json") // 1024)


if __name__ == "__main__":
    assert [handlers(60, wait_s=20)] == [5] and round(erlang_c(4, 3), 3) == 0.509
    main()
