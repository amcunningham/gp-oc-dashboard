"""
Practice-level headcount AND FTE by staff group, Sep 2024 - Mar 2026 quarterly, and Sep 2026 (workforce_panel_rebuilt has FTE only).

    python research/scripts/build_headcount_panel.py --src DIR     # DIR holds the GPWPracticeCSV.MMYYYY.zip files (gpw_sources.txt)

A person working in one practice counts once in that practice's headcount for a staff group. Staff employed by a
PCN are in a separate publication and are not counted. src_* = NHS England's flag for how the figure was obtained;
rows flagged "Fully estimated" are imputed by NHS England, and DPC "No data" rows are published as 0.
Output: research/data/workforce_headcount_panel.parquet
"""
import argparse, glob, os, re, zipfile
import pandas as pd
G = {"gp": "TOTAL_GP", "gpfq": "TOTAL_GP_EXTG", "gpreg": "TOTAL_GP_EXTGL", "nurse": "TOTAL_NURSES", "dpc": "TOTAL_DPC",
     "disp": "TOTAL_DPC_DISPENSER", "admin": "TOTAL_ADMIN", "recep": "TOTAL_ADMIN_RECEPT", "tel": "TOTAL_ADMIN_TELEPH",
     "estates": "TOTAL_ADMIN_ESTATES_ANC"}
S = {"GP_SOURCE": "src_gp", "NURSE_SOURCE": "src_nurse", "DPC_SOURCE": "src_dpc", "ADMIN_SOURCE": "src_admin"}
p = argparse.ArgumentParser(); p.add_argument("--src", required=True); a = p.parse_args()
fr = []
for z in sorted(glob.glob(os.path.join(a.src, "GPWPracticeCSV.*.zip"))):
    m = re.search(r"\.(\d{2})(\d{4})\.zip$", z)
    if not m or not "202409" <= m.group(2) + m.group(1) <= "202609": continue
    with zipfile.ZipFile(z) as f:
        n = next(x for x in f.namelist() if x.endswith("Detailed.csv"))
        ren = {f"{v}_{s}": f"{k}_{s.lower()}" for k, v in G.items() for s in ("HC", "FTE")}
        d = pd.read_csv(f.open(n), usecols=["PRAC_CODE", "PCN_CODE", "SUB_ICB_CODE", "TOTAL_PATIENTS", *S, *ren], encoding="utf-8-sig", low_memory=False)
    d = d.rename(columns={**ren, **S, "PRAC_CODE": "gp_code", "PCN_CODE": "pcn", "SUB_ICB_CODE": "sub_icb", "TOTAL_PATIENTS": "patients"})
    for c in list(ren.values()) + ["patients"]: d[c] = pd.to_numeric(d[c], errors="coerce")
    d.insert(0, "period", int(m.group(2) + m.group(1))); assert not d.gp_code.duplicated().any(); fr.append(d)
P = pd.concat(fr, ignore_index=True); P.to_parquet("research/data/workforce_headcount_panel.parquet", index=False)
print(P.groupby("period")[["gp_hc", "gp_fte", "nurse_hc", "nurse_fte", "dpc_hc", "dpc_fte", "admin_hc", "admin_fte"]].sum().round(0).to_string())
R = pd.read_parquet("research/data/workforce_panel_rebuilt.parquet"); R["period"] = R.period.astype(int)
j = P.merge(R, left_on=["period", "gp_code"], right_on=["period", "prac"], suffixes=("", "_r"))
print("max FTE difference from workforce_panel_rebuilt:", {c: round((j[c] - j[c + "_r"]).abs().max(), 4) for c in ["gp_fte", "nurse_fte", "dpc_fte", "admin_fte"]})
