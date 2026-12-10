"""ICB-level ecological analysis: GP access failure vs A&E attendance (Jan-May 2025).

Question: do ICBs where patients report more difficulty getting GP care have
higher A&E attendance rates per registered patient?

Inputs (all under research/data/):
  ed_icb/ae_monthly/ae_2025_0[1-5].csv   NHS England Monthly A&E Attendances, provider level
  ed_icb/fingertips_icb_to_acute_trust.json  OHID Fingertips acute trust -> ICB (area types 221/118)
  ed_icb/fingertips_icb_names.json
  xsec_master_2026.parquet               practice-level access, GPPS 2025, list size, IMD, etc.

Outcome is attributed to the ICB the TRUST sits in, not the patient's ICB, so
cross-boundary flows (notably London) add noise. Type 1 is the main outcome;
Type 3 ("Other A&E") is only partly mapped because many Type 3 providers are
non-trust organisations without a lookup here.

Run from research/:  python scripts/ed_icb_access.py
Outputs: data/ed_icb/icb_ed_access.csv, data/ed_icb/results.csv, printed summary.
"""
import glob
import json
import re

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats

D = "data/ed_icb"

# Fingertips' trust->ICB lookup has no trusts for the 8 ICBs below (codes that
# changed in 2022). Added by hand: host ICB of each acute trust.
MANUAL = {
    "E54000057": ["R0A", "RM3", "RMC", "RMP", "RRF", "RWJ"],          # Greater Manchester
    "E54000061": ["RCU", "RFF", "RFR", "RHQ", "RP5"],                 # South Yorkshire
    "E54000062": ["RBK", "RL4", "RNA", "RXK"],                        # Black Country
    "E54000055": ["RQ3", "RRK"],                                      # Birmingham and Solihull
    "E54000060": ["RK5", "RX1"],                                      # Nottingham and Notts
    "E54000058": ["RFS", "RTG"],                                      # Derby and Derbyshire
    "E54000059": ["RNQ", "RNS"],                                      # Northamptonshire
    "E54000056": ["RGN", "RGT"],                                      # Cambs and Peterborough
}

T1, T2, T3 = ("A&E attendances Type 1", "A&E attendances Type 2",
              "A&E attendances Other A&E Department")


def norm(name):
    s = re.sub(r"\s+-\s+Q\w\w$", "", name.upper())
    s = s.replace("INTEGRATED CARE BOARD", "ICB")
    return re.sub(r"\s+", " ", s).strip()


def load_ed():
    m = json.load(open(f"{D}/fingertips_icb_to_acute_trust.json"))
    for k, v in MANUAL.items():
        m[k] = sorted(set(m.get(k, [])) | set(v))
    t2i = {t: i for i, ts in m.items() for t in ts}
    names = {a["Code"]: a["Name"] for a in json.load(open(f"{D}/fingertips_icb_names.json"))}

    files = sorted(glob.glob(f"{D}/ae_monthly/ae_2025_*.csv"))
    ae = pd.concat(pd.read_csv(f) for f in files)
    ae = ae[ae["Org Code"] != "TOTAL"]
    nmonths = ae["Period"].nunique()
    by_org = ae.groupby("Org Code")[[T1, T2, T3]].sum()
    by_org["icb"] = by_org.index.map(t2i)

    cov = {c: by_org.loc[by_org.icb.notna(), c].sum() / by_org[c].sum() for c in (T1, T2, T3)}
    unmapped_t1 = by_org[by_org.icb.isna() & (by_org[T1] > 0)]

    icb = by_org.dropna(subset=["icb"]).groupby("icb")[[T1, T2, T3]].sum() / nmonths
    icb.columns = ["t1_month", "t2_month", "t3_mapped_month"]
    icb["icb_code"] = [re.search(r"Q\w\w$", names[i]).group(0) for i in icb.index]
    icb["icb_key"] = [norm(names[i]) for i in icb.index]
    return icb.reset_index(names="icb_ons"), nmonths, files, cov, unmapped_t1


def load_gp():
    x = pd.read_parquet("data/xsec_master_2026.parquet")
    x = x[x.list_size > 0]
    x["icb_key"] = x.icb_name.map(norm)
    x["london"] = (x.region == "LONDON").astype(float)
    # GP partners (workforce, March 2025): partners per 10,000 and partners' share of qualified GP FTE
    comp = pd.read_csv("data/gp_composition_mar25.csv")
    comp["qual_fte"] = comp[["partner_fte", "salaried_fte", "locum_fte"]].sum(axis=1)
    x = x.merge(comp[["gp_code", "partner_fte", "qual_fte"]], on="gp_code", how="left")
    x["partners_per10k"] = x.partner_fte / x.list_size * 10000
    x["partner_share"] = np.where(x.qual_fte > 0, x.partner_fte / x.qual_fte * 100, np.nan)
    # Cloud telephony, Jan-May 2025 (same months as A&E): practices reporting in all five months only
    cbt = pd.concat(pd.read_parquet(f"data/panel/cbt_daytime_2025-0{m}.parquet",
                                    columns=["gp_code", "month", "inbound", "CBT004"]) for m in range(1, 6))
    cbt = cbt.groupby(["gp_code", "month"])[["inbound", "CBT004"]].sum().reset_index()
    full = cbt.groupby("gp_code").month.nunique().pipe(lambda s: s[s == 5].index)
    cbt = cbt[cbt.gp_code.isin(full)].groupby("gp_code")[["inbound", "CBT004"]].sum() / 5
    x = x.merge(cbt, left_on="gp_code", right_index=True, how="left")
    x["calls_per1k"] = x.inbound / x.list_size * 1000
    x["abandoned_per1k"] = x.CBT004 / x.list_size * 1000
    x["abandon_pct"] = np.where(x.inbound > 0, x.CBT004 / x.inbound * 100, np.nan)
    wvars = ["access_satisfaction", "phone_easy", "contact_fail", "ae_after_fail", "ae_pop",
             "appts_percap", "sd_share", "gp_per10k", "oc_rate_12m", "continuity",
             "partners_per10k", "partner_share",
             "calls_per1k", "abandoned_per1k", "abandon_pct",
             "imd_score", "pct65plus", "rural", "london"]

    def wmean(g):
        out = {"list_size": g.list_size.sum(), "n_practices": len(g)}
        for v in wvars:
            ok = g[v].notna()
            out[v] = np.average(g.loc[ok, v], weights=g.loc[ok, "list_size"]) if ok.any() else np.nan
        return pd.Series(out)

    return x.groupby("icb_key").apply(wmean, include_groups=False).reset_index()


LABELS = {
    "access_satisfaction": "GPPS: good experience contacting practice (%)",
    "phone_easy": "GPPS: easy to get through by phone (%)",
    "contact_fail": "GPPS: contact failed / told to call back (%)",
    "ae_after_fail": "GPPS: went to A&E after failing to get help (% of those failing)",
    "ae_pop": "GPPS: went to A&E after failing (% of all respondents)",
    "appts_percap": "GPAD: appointments per 1,000 per month",
    "sd_share": "GPAD: same-day share of appointments (%)",
    "gp_per10k": "Workforce: GP FTE per 10,000",
    "oc_rate_12m": "OC submissions per 1,000 per month",
    "continuity": "GPPS: sees preferred clinician (%)",
    "partners_per10k": "Workforce: GP partner FTE per 10,000",
    "partner_share": "Workforce: partners' share of qualified GP FTE (%)",
    "calls_per1k": "Telephony: inbound calls per 1,000 per month (cloud telephony practices)",
    "abandoned_per1k": "Telephony: calls abandoned in queue per 1,000 per month",
    "abandon_pct": "Telephony: abandoned in queue (% of inbound calls)",
}


def main():
    ed, nmonths, files, cov, unmapped = load_ed()
    gp = load_gp()
    df = gp.merge(ed, on="icb_key", how="outer", indicator=True)
    bad = df[df._merge != "both"]
    if len(bad):
        print("UNMATCHED ICBs:\n", bad[["icb_key", "_merge"]])
    df = df[df._merge == "both"].drop(columns="_merge")
    df["t1_per1k"] = df.t1_month / df.list_size * 1000
    df["t3_per1k"] = df.t3_mapped_month / df.list_size * 1000
    df["all_per1k"] = (df.t1_month + df.t2_month + df.t3_mapped_month) / df.list_size * 1000
    df.to_csv(f"{D}/icb_ed_access.csv", index=False)

    print(f"Months: {nmonths} ({', '.join(f.split('/')[-1] for f in files)})")
    print("Share of attendances mapped to an ICB: " +
          ", ".join(f"{k.split()[-1] if 'Type' in k else 'Type 3'} {v:.1%}" for k, v in cov.items()))
    if len(unmapped):
        print("Unmapped Type 1 providers:", list(unmapped.index))
    print(f"ICBs: {len(df)}; Type 1 per 1,000/month: mean {df.t1_per1k.mean():.1f}, "
          f"range {df.t1_per1k.min():.1f}-{df.t1_per1k.max():.1f}\n")

    rows = []
    for v, lab in LABELS.items():
        d = df.dropna(subset=[v, "t1_per1k"])
        r, p = stats.pearsonr(d[v], d.t1_per1k)
        rho, prho = stats.spearmanr(d[v], d.t1_per1k)
        z = d.assign(y=(d.t1_per1k - d.t1_per1k.mean()) / d.t1_per1k.std(),
                     xz=(d[v] - d[v].mean()) / d[v].std())
        adj = smf.ols("y ~ xz + imd_score + pct65plus + rural", data=z).fit(cov_type="HC1")
        nol = z[z.london < 0.5]
        adj_nl = smf.ols("y ~ xz + imd_score + pct65plus + rural", data=nol).fit(cov_type="HC1")
        rows.append(dict(measure=v, label=lab, n=len(d), r=r, p=p, spearman=rho, p_spearman=prho,
                         beta_adj=adj.params["xz"], p_adj=adj.pvalues["xz"],
                         ci_lo=adj.conf_int().loc["xz", 0], ci_hi=adj.conf_int().loc["xz", 1],
                         beta_adj_exLondon=adj_nl.params["xz"], p_adj_exLondon=adj_nl.pvalues["xz"],
                         n_exLondon=len(nol)))
    res = pd.DataFrame(rows)
    res.to_csv(f"{D}/results.csv", index=False)

    base = smf.ols("t1_per1k ~ imd_score + pct65plus + rural", data=df).fit()
    print(f"Context only (IMD + age 65+ + rural) explains R2 = {base.rsquared:.2f} of Type 1 variation\n")
    pd.set_option("display.width", 200)
    print("Correlation with Type 1 attendances per 1,000 (r), and adjusted SD change in Type 1 "
          "per 1 SD of measure (beta; IMD, %65+, rural adjusted):")
    print(res[["label", "n", "r", "p", "spearman", "beta_adj", "ci_lo", "ci_hi", "p_adj",
               "beta_adj_exLondon", "p_adj_exLondon"]].round(3).to_string(index=False))

    # Sensitivity: Cornwall (QT6) and Staffordshire (QNC) have low Type 1 rates driven by
    # cross-boundary flows / Type 3-heavy configuration; London has heavy cross-ICB flows.
    sens = {
        "B_excl_QT6_QNC": (df[~df.icb_code.isin(["QT6", "QNC"])], "t1_per1k"),
        "C_all_mapped_types": (df, "all_per1k"),
        "D_excl_London_QT6_QNC": (df[(df.london < 0.5) & ~df.icb_code.isin(["QT6", "QNC"])], "t1_per1k"),
    }
    srows = []
    for name, (d, y) in sens.items():
        for v in LABELS:
            z = d.assign(yy=(d[y] - d[y].mean()) / d[y].std(), xz=(d[v] - d[v].mean()) / d[v].std())
            f = smf.ols("yy ~ xz + imd_score + pct65plus + rural", data=z).fit(cov_type="HC1")
            srows.append(dict(spec=name, measure=v, n=len(d), r=stats.pearsonr(d[v], d[y])[0],
                              beta_adj=f.params["xz"], p_adj=f.pvalues["xz"]))
    sres = pd.DataFrame(srows)
    sres.to_csv(f"{D}/results_sensitivity.csv", index=False)
    print("\nSensitivity (adjusted beta, p):")
    print(sres.pivot(index="measure", columns="spec", values=["beta_adj", "p_adj"]).round(2).to_string())

    print("\nCovariates vs Type 1 (r): " + ", ".join(
        f"{c} {stats.pearsonr(df[c], df.t1_per1k)[0]:+.2f}" for c in ["imd_score", "pct65plus", "rural", "london"]))
    print("Type 3 (partly mapped) vs access_satisfaction r = "
          f"{stats.pearsonr(df.access_satisfaction, df.t3_per1k)[0]:+.2f}")
    print("\nICB table (sorted by Type 1 rate):")
    print(df.sort_values("t1_per1k", ascending=False)[
        ["icb_code", "icb_key", "t1_per1k", "access_satisfaction", "phone_easy", "contact_fail",
         "ae_pop", "appts_percap", "imd_score"]].round(1).to_string(index=False))


if __name__ == "__main__":
    main()
