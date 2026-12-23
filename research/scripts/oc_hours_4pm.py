#!/usr/bin/env python3
"""
Practices that stopped taking OC requests at about 4pm in January 2025 and take them until 18:30 now.

Did later opening add requests, or move them? Compared with practices that already took requests after 4pm.
January 2025 'By Day and Time' file (2-hour bands, break at 16:00) against
  2026-09 (latest month held) and 2026-01 (same season, both GMT, no time correction needed).

Groups (weekday OC, 300+ in both months; share = 16:00-17:59 / all weekday OC):
  shut4  : <1% in January 2025, with >=3% at 14:00-15:59 (so shut at about 4pm, not earlier); >=4% now
  open   : >=4% in both months
Wider group ('any time before 4pm'): <1% after 4pm in January 2025 whatever the 14:00-15:59 share, >=4% now;
run with 300+ and with 100+ OC in both months. Practice counts at each step go to four_pm_funnel.csv.
Rates are per 1,000 patients per working weekday (registered list January 2025 in both months).
Changes are means after limiting each measure to its 2nd-98th percentile within group; 95% CI from
2,000 bootstrap resamples of practices. 'adj' = OLS on group, adjusted for
January 2025 OC rate, deprivation, list size and region (robust SEs).

    python research/scripts/oc_hours_4pm.py --out research/data/oc_hours_sep26
"""
import argparse, io, os, sys, zipfile
import numpy as np, pandas as pd
import statsmodels.formula.api as smf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import oc_timefix

p = argparse.ArgumentParser()
p.add_argument("--data", default="research/data")
p.add_argument("--out", required=True)
a = p.parse_args()
R = a.data
WDAYS = {"2025-01": 22, "2026-01": 21, "2026-09": 22}     # weekdays less bank holidays
BANDS = ["00", "06", "08", "10", "12", "14", "16", "18"]


def wide(gp, band, val):
    h = band.str[:2].astype(int)
    h = np.where(h < 6, 0, h // 2 * 2)
    x = pd.DataFrame({"gp": gp.values, "h": [f"{i:02d}" for i in h], "v": val.values})
    return x.pivot_table(index="gp", columns="h", values="v", aggfunc="sum", fill_value=0).reindex(columns=BANDS, fill_value=0)


def oc_old():
    with zipfile.ZipFile(f"{R}/oc_daytime_jan25.zip") as z:
        d = pd.concat([pd.read_csv(io.BytesIO(z.read(n))) for n in z.namelist() if n.endswith(".csv")])
    d = d[~d.WEEKDAY.isin(["Saturday", "Sunday"]) & (d.SUBMISSION_TIME != "Unknown")]
    return wide(d.GP_CODE, d.SUBMISSION_TIME, d.VALUE)


def oc_new(m):
    d = pd.read_parquet(f"{R}/panel/oc_daytime_{m}.parquet", columns=["gp_code", "date", "band", "TOTAL"])
    d = oc_timefix.fix(d, oc_timefix.supplier_lookup(m), label=m)
    d = d[pd.to_datetime(d.date).dt.dayofweek < 5]
    return wide(d.gp_code, d.band, d.TOTAL)


def calls(m):
    c = pd.read_parquet(f"{R}/panel/cbt_daytime_{m}.parquet", columns=["gp_code", "date", "band", "inbound"])
    utc = oc_timefix.cbt_utc_practices(c, label=m)
    c = c[c.date.dt.dayofweek < 5]
    t = c.groupby("gp_code").inbound.sum()
    r = c[c.band.str[:2] == "08"].groupby("gp_code").inbound.sum() / t * 100
    r[r.index.isin(utc)] = np.nan
    return t, r


def appts(m):
    """total, GP, same-day, over 7 and over 14 days (of appointments with a known booking gap)."""
    if m != "2026-09":
        w = pd.read_parquet(f"{R}/waits_panel.parquet"); w = w[w.month == m].set_index("gp_code")
        return pd.DataFrame({"total": w.total, "gp": w.gp, "same": w.same_day, "known": w.total - w.unk,
                             "o7": w.d8_14 + w.d15_21 + w.d22_28 + w.d28plus, "o14": w.d15_21 + w.d22_28 + w.d28plus})
    fr = []
    with zipfile.ZipFile(f"{R}/gpad_crosstab_sep26.zip") as z:
        for n in z.namelist():
            if "Sep_26" in n:
                with z.open(n) as f:
                    for ch in pd.read_csv(f, usecols=["GP_CODE", "HCP_TYPE", "TIME_BETWEEN_BOOK_AND_APPT", "COUNT_OF_APPOINTMENTS"], chunksize=500000):
                        fr.append(ch.groupby(["GP_CODE", "HCP_TYPE", "TIME_BETWEEN_BOOK_AND_APPT"]).COUNT_OF_APPOINTMENTS.sum())
    s = pd.concat(fr).groupby(level=[0, 1, 2]).sum().reset_index()
    s.columns = ["g", "h", "t", "v"]
    print("booking-gap labels:", sorted(s.t.unique()))
    o14 = s.t.str.contains("15  to|15 to|22|28")
    o7 = o14 | s.t.str.contains(r"8  to 14|8 to 14")
    unk = s.t.str.contains("Unknown")
    f = lambda k: s[k].groupby("g").v.sum()
    x = pd.DataFrame({"total": s.groupby("g").v.sum(), "gp": f(s.h == "GP"), "same": f(s.t.str.strip() == "Same Day"), "u": f(unk), "o7": f(o7), "o14": f(o14)}).fillna(0)
    x["known"] = x.total - x.u
    return x


pm = pd.read_parquet(f"{R}/panel_merged.parquet", columns=["month", "gp_code", "supplier", "list_size", "imd_score", "region"])
base = pm[pm.month == "2025-01"].set_index("gp_code")
ls = base.list_size


def outcomes(m, oc):
    wd, t = WDAYS[m], oc.sum(axis=1)
    k = 1000 / ls / wd
    c, cam = calls(m); ap = appts(m)
    o = pd.DataFrame({"oc_all": t * k, "oc_before4": oc[["00", "06", "08", "10", "12", "14"]].sum(axis=1) * k,
                      "oc_after4": oc[["16", "18"]].sum(axis=1) * k, "oc_share_8_10": oc["08"] / t * 100,
                      "oc_share_16_18": oc["16"] / t * 100, "oc_share_14_16": oc["14"] / t * 100, "n_oc": t})
    o["calls"] = c * k; o["contacts"] = o.oc_all + o.calls; o["calls_share_8_10"] = cam
    o["appts"] = ap.total * k; o["gp_appts"] = ap.gp * k
    o["sameday_pct"] = ap.same / ap.total * 100
    o["over7d_pct"] = ap.o7 / ap.known * 100; o["over14d_pct"] = ap.o14 / ap.known * 100
    return o


MEAS = ["oc_all", "oc_before4", "oc_after4", "oc_share_8_10", "calls", "contacts", "calls_share_8_10",
        "appts", "gp_appts", "sameday_pct", "over7d_pct", "over14d_pct"]
rng = np.random.default_rng(1)


def wmean(v, axis=-1):
    lo, hi = np.percentile(v, [2, 98], axis=axis, keepdims=True)
    return np.clip(v, lo, hi).mean(axis=axis)


def boot(v, B=2000):
    return wmean(v[rng.integers(0, len(v), (B, len(v)))])


o0 = outcomes("2025-01", oc_old())
rows, funnel = [], []
for m in ["2026-09", "2026-01"]:
    o1 = outcomes(m, oc_new(m))
    sup1 = pm[pm.month == m].set_index("gp_code").supplier if m != "2026-09" else oc_timefix.supplier_lookup(m)
    for lab, th, wider, same_only in (("all", 300, False, False), ("same supplier", 300, False, True),
                                      ("any time before 4pm, 300+", 300, True, False), ("any time before 4pm, 100+", 100, True, False)):
        i = o0.index[o0.n_oc >= th].intersection(o1.index[o1.n_oc >= th])
        b, n = o0.loc[i], o1.loc[i]
        early, late_now = b.oc_share_16_18 < 1, n.oc_share_16_18 >= 4
        s4 = early & (b.oc_share_14_16 >= 3)
        g = pd.Series(None, index=i, dtype=object)
        g[(early if wider else s4) & late_now] = "shut4"
        g[(b.oc_share_16_18 >= 4) & late_now] = "open"
        keep = pd.Series(True, index=i)
        if same_only:
            keep = base.supplier.reindex(i).str.upper() == sup1.reindex(i).str.upper()
        if not same_only and not (wider and th == 300):
            funnel.append(dict(month=m, min_oc=th, enough_jan25=(o0.n_oc >= th).sum(), enough_now=(o1.n_oc >= th).sum(), enough_both=len(i),
                               under1pct_after4_jan25=early.sum(), under1pct_after4_now=(n.oc_share_16_18 < 1).sum(),
                               stopped_about_4pm=s4.sum(), stopped_about_4pm_now_later=(s4 & late_now).sum(),
                               stopped_earlier=(early & ~s4).sum(), stopped_earlier_now_later=(early & ~s4 & late_now).sum(),
                               after4_1to4pct_jan25=b.oc_share_16_18.between(1, 4, inclusive="left").sum(), open_both=(g == "open").sum()))
        for c in MEAS:
            d = (n[c] - b[c]).replace([np.inf, -np.inf], np.nan)
            Tr, Co = d[(g == "shut4") & keep].dropna(), d[(g == "open") & keep].dropna()
            q = np.percentile(boot(Tr.values) - boot(Co.values), [2.5, 97.5])
            r = pd.DataFrame({"d": d, "boc": b.oc_all, "T": (g == "shut4") * 1, "imd": base.imd_score, "lls": np.log(ls), "reg": base.region}).loc[i][g.notna() & keep].dropna()
            r["d"] = r.d.clip(*r.d.quantile([.01, .99]))
            f = smf.ols("d~T+boc+imd+lls+C(reg)", r).fit(cov_type="HC1"); ci = f.conf_int().loc["T"]
            rows.append(dict(month=m, sample=lab, measure=c, n_shut4=len(Tr), n_open=len(Co),
                             shut4_before=wmean(b[c].reindex(Tr.index).values), shut4_now=wmean(n[c].reindex(Tr.index).values),
                             open_before=wmean(b[c].reindex(Co.index).values), open_now=wmean(n[c].reindex(Co.index).values),
                             change_shut4=wmean(Tr.values), change_open=wmean(Co.values), diff=wmean(Tr.values) - wmean(Co.values), lo=q[0], hi=q[1],
                             adj=f.params["T"], adj_lo=ci[0], adj_hi=ci[1]))
res = pd.DataFrame(rows).round(3)
res.to_csv(f"{a.out}/four_pm_changers.csv", index=False)
pd.DataFrame(funnel).to_csv(f"{a.out}/four_pm_funnel.csv", index=False)
print(pd.DataFrame(funnel).T.to_string())
pd.set_option("display.width", 250, "display.max_columns", 30)
print(res.round(2).to_string(index=False))
