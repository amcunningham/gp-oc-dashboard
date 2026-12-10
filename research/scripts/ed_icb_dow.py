"""ICB-level: does the GP 'Monday squeeze' show up as a Monday peak in A&E, and do
ICBs with worse GP access have more self-referred A&E attendances?

ED side: ECDS Provider Level Analysis 2025-26 (Hospital A&E Activity 2025-26, NHS England),
  day of arrival and attendance source by provider, all department types. Extract in
  data/ed_icb/ecds_2526_provider_dow_source.csv. Providers mapped to ICB with the same
  trust->ICB lookup as ed_icb_access.py (acute trusts only; non-trust providers dropped).
GP side: monday/appts_subicb_jun26.csv (GPAD daily + CBT, June 2026, sub-ICB) -> ICB,
  weighted by Tue-Fri call volume; access measures from xsec_master_2026 as in ed_icb_access.py.

Caveat: ED year (Apr 2025-Mar 2026) and GP Monday month (June 2026) differ; day-of-week
shapes are structural, but a matched 2025-26 GP build is the next step.

Run from research/:  python scripts/ed_icb_dow.py
"""
import json
import re

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats

from ed_icb_access import MANUAL, load_gp, norm

D = "data/ed_icb"
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def trust_to_icb():
    m = json.load(open(f"{D}/fingertips_icb_to_acute_trust.json"))
    for k, v in MANUAL.items():
        m[k] = sorted(set(m.get(k, [])) | set(v))
    names = {a["Code"]: a["Name"] for a in json.load(open(f"{D}/fingertips_icb_names.json"))}
    return {t: i for i, ts in m.items() for t in ts}, names


def ed_side():
    t2i, names = trust_to_icb()
    e = pd.read_csv(f"{D}/ecds_2526_provider_dow_source.csv", dtype={"MEASURE_VALUE": float}, na_values=["*"])
    e = e[e.GEOGRAPHY_LEVEL == "Provider"].copy()
    e["icb"] = e.ORG_CODE.map(t2i)
    tot = e[e.MEASURE_TYPE == "Total"]
    cov = tot.loc[tot.icb.notna(), "MEASURE_VALUE"].sum() / tot.MEASURE_VALUE.sum()
    e = e.dropna(subset=["icb"])

    dow = e[e.MEASURE_TYPE == "Day of Arrival"].pivot_table(
        index="icb", columns="MEASURE", values="MEASURE_VALUE", aggfunc="sum")[DAYS]
    out = pd.DataFrame(index=dow.index)
    tf = dow[["Tuesday", "Wednesday", "Thursday", "Friday"]].mean(axis=1)
    out["ed_mon_idx"] = dow.Monday / tf
    out["ed_wkend_idx"] = dow[["Saturday", "Sunday"]].mean(axis=1) / tf
    out["ed_total"] = dow.sum(axis=1)

    src = e[e.MEASURE_TYPE == "Attendance Source"].pivot_table(
        index="icb", columns="MEASURE", values="MEASURE_VALUE", aggfunc="sum").fillna(0)
    selfc = [c for c in src.columns if c.startswith(("Referred by self", "Self-referral"))]
    out["ed_self"] = src[selfc].sum(axis=1)
    out["ed_pc_ref"] = src.get("Referred by member of Primary Health Care Team (finding)", 0)
    out["ed_111"] = src.get("Referred by National Health Service 111 service (finding)", 0)
    known = src.drop(columns=[c for c in src.columns if c == "Not Known"]).sum(axis=1)
    out["ed_self_share"] = 100 * out.ed_self / known
    out["ed_pc_share"] = 100 * out.ed_pc_ref / known
    out["icb_key"] = [norm(names[i]) for i in out.index]
    out["icb_code"] = [re.search(r"Q\w\w$", names[i]).group(0) for i in out.index]
    return out.reset_index(names="icb_ons"), cov


def gp_monday():
    m = json.load(open(f"{D}/fingertips_icb_to_subicb.json"))
    n = {a["Code"]: a["Name"].strip() for a in json.load(open(f"{D}/fingertips_subicb_names.json"))}
    ods2ons = {re.search(r"- (\w+)$", v).group(1): k for k, v in n.items() if re.search(r"- (\w+)$", v)}
    s2i = {s: i for i, ss in m.items() for s in ss}
    s = pd.read_csv("monday/appts_subicb_jun26.csv")
    s["icb_ons"] = s.SUB_ICB_LOCATION_CODE.map(ods2ons).map(s2i)
    miss = s[s.icb_ons.isna()].SUB_ICB_LOCATION_CODE.tolist()
    s = s.dropna(subset=["icb_ons"])
    cols = ["calls_idx", "ans_gap_pp", "sameday_idx", "appts_idx", "flex_gap"]
    g = s.groupby("icb_ons").apply(
        lambda d: pd.Series({c: np.average(d[c], weights=d.calls_tf) for c in cols}), include_groups=False)
    return g.reset_index(), miss


GP2526 = ["all_mon_idx", "sameday_mon_idx", "gp_sameday_mon_idx", "mon_sameday_share", "sameday_share"]
GPWKEND = ["sat_share", "wkend_idx"]


def gp_monday_2526():
    """Matched-year GP measures (gp_dow_2526.py), sub-ICB -> the 42 2025 ICBs.
    The Oct 2026 GPAD edition labels all history with April 2026 geography; U2G6B
    (Thames Valley ICB in 2026) is the former Frimley sub-ICB D4U1Y (absent from the file),
    so it is mapped to Frimley - approximate where 2026 boundary changes moved practices."""
    m = json.load(open(f"{D}/fingertips_icb_to_subicb.json"))
    n = {a["Code"]: a["Name"].strip() for a in json.load(open(f"{D}/fingertips_subicb_names.json"))}
    ods2ons = {re.search(r"- (\w+)$", v).group(1): k for k, v in n.items() if re.search(r"- (\w+)$", v)}
    s2i = {s: i for i, ss in m.items() for s in ss}
    s = pd.read_csv(f"{D}/gp_dow_2526_subicb.csv")
    s["icb_ons"] = s.SUB_ICB_LOCATION_CODE.map(ods2ons).map(s2i)
    s.loc[s.SUB_ICB_LOCATION_CODE == "U2G6B", "icb_ons"] = "E54000034"
    assert s.icb_ons.notna().all(), s[s.icb_ons.isna()]
    g = s.groupby("icb_ons").apply(
        lambda d: pd.Series({c: np.average(d[c], weights=d.appts_year) for c in GP2526 + GPWKEND}), include_groups=False)
    return g.reset_index()


def fit(df, y, x, covs="imd_score + pct65plus + rural"):
    d = df.dropna(subset=[x, y])
    z = d.assign(yy=(d[y] - d[y].mean()) / d[y].std(), xz=(d[x] - d[x].mean()) / d[x].std())
    f = smf.ols(f"yy ~ xz + {covs}", data=z).fit(cov_type="HC1")
    r, p = stats.pearsonr(d[x], d[y])
    return dict(outcome=y, measure=x, n=len(d), r=r, p=p, beta_adj=f.params["xz"],
                ci_lo=f.conf_int().loc["xz", 0], ci_hi=f.conf_int().loc["xz", 1], p_adj=f.pvalues["xz"])


def main():
    ed, cov = ed_side()
    mon, miss = gp_monday()
    gp = load_gp()
    df = (ed.merge(mon, on="icb_ons", how="left").merge(gp_monday_2526(), on="icb_ons", how="left")
          .merge(gp, on="icb_key", how="left"))
    assert df.list_size.notna().all(), df[df.list_size.isna()].icb_key.tolist()
    df["ed_self_per1k"] = df.ed_self / df.list_size * 1000
    df["ed_total_per1k"] = df.ed_total / df.list_size * 1000
    df.to_csv(f"{D}/icb_ed_dow.csv", index=False)

    print(f"ECDS 2025-26: {cov:.1%} of provider attendances at acute trusts mapped to ICB; ICBs {len(df)}")
    print(f"Sub-ICBs unmapped for GP Monday measures: {miss}")
    print(f"ED Monday index (Mon / mean Tue-Fri): mean {df.ed_mon_idx.mean():.3f}, "
          f"range {df.ed_mon_idx.min():.3f}-{df.ed_mon_idx.max():.3f}")
    print(f"GP calls Monday index mean {df.calls_idx.mean():.3f}; appointments {df.appts_idx.mean():.3f}; "
          f"flex gap {df.flex_gap.mean():.3f}")
    print(f"Self-referred ED per 1,000/yr: mean {df.ed_self_per1k.mean():.0f}, "
          f"range {df.ed_self_per1k.min():.0f}-{df.ed_self_per1k.max():.0f}; "
          f"self share {df.ed_self_share.mean():.1f}%\n")

    print(f"GP 2025-26 (matched year): appointments Monday index mean {df.all_mon_idx.mean():.3f}, "
          f"same-day {df.sameday_mon_idx.mean():.3f}, GP same-day {df.gp_sameday_mon_idx.mean():.3f}\n")

    rows = []
    for x in GP2526:
        rows.append({**fit(df, "ed_mon_idx", x), "gp_period": "2025-26"})
        rows.append({**fit(df[df.icb_code != "QT1"], "ed_mon_idx", x), "outcome": "ed_mon_idx_exQT1",
                     "gp_period": "2025-26"})
        nl = df[(df.london < 0.5) & (df.icb_code != "QT1")]
        rows.append({**fit(nl, "ed_mon_idx", x), "outcome": "ed_mon_idx_exQT1_exLondon",
                     "gp_period": "2025-26"})
    # Weekend: is A&E's weekend share lower where practices offer more weekend appointments?
    for x in GPWKEND:
        rows.append({**fit(df, "ed_wkend_idx", x), "gp_period": "2025-26"})
        rows.append({**fit(df[df.london < 0.5], "ed_wkend_idx", x), "outcome": "ed_wkend_idx_exLondon",
                     "gp_period": "2025-26"})
    # QT1 (Nottingham & Notts): Sherwood Forest (RK5) records fewer Monday than Tuesday
    # arrivals, unlike every other trust -> likely recording artefact; sensitivity excludes it.
    for x in ["calls_idx", "appts_idx", "sameday_idx", "flex_gap", "ans_gap_pp"]:
        rows.append(fit(df, "ed_mon_idx", x))
        rows.append({**fit(df[df.icb_code != "QT1"], "ed_mon_idx", x), "outcome": "ed_mon_idx_exQT1"})
    # Self-referral outcomes are shown for completeness only: trusts code attendance source
    # very differently ("Referred by self" 0% at many trusts, who use the procedure code
    # instead; "Not known" varies), so rates are not comparable between ICBs.
    for x in ["access_satisfaction", "phone_easy", "contact_fail", "ae_pop", "appts_percap", "sd_share",
              "gp_per10k", "oc_rate_12m"]:
        rows.append(fit(df, "ed_self_per1k", x))
        rows.append(fit(df, "ed_self_share", x))
    res = pd.DataFrame(rows)
    res.to_csv(f"{D}/results_dow_selfref.csv", index=False)
    pd.set_option("display.width", 200)
    print(res.round(3).to_string(index=False))
    base = smf.ols("ed_self_per1k ~ imd_score + pct65plus + rural", data=df).fit()
    print(f"\nContext only explains R2 = {base.rsquared:.2f} of self-referral rate")
    print("\nICBs by ED Monday index:")
    print(df.sort_values("ed_mon_idx", ascending=False)[
        ["icb_code", "icb_key", "ed_mon_idx", "calls_idx", "appts_idx", "flex_gap", "ans_gap_pp",
         "ed_self_per1k", "ed_self_share", "access_satisfaction"]].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
