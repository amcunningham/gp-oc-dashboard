"""Year-on-year growth: GP appointments (GPAD daily, per working day) vs Type 1 A&E
attendances and emergency admissions (NHS England monthly A&E statistical commentaries,
per calendar day). Tests the claim that the ~6% rise in A&E in Sept 2026 relates to
better GP access."""
import pandas as pd

# From NHS England "A&E Attendances and Emergency Admissions ... Statistical Commentary"
AE = pd.DataFrame({
    "month": ["2026-02", "2026-03", "2026-04", "2026-08", "2026-09"],
    "type1_yoy": [2.1, 1.9, 3.0, 3.8, 6.0],
    "emerg_adm_yoy": [-0.6, 0.5, -0.5, -1.6, 0.1],
}).set_index("month")

d = pd.read_parquet("data/ed_icb/gpad_daily_subicb.parquet")
nat = d.groupby("date")[["all", "sameday", "gp_sameday"]].sum()
open_days = nat[(nat.index.dayofweek < 5) & (nat["all"] > 0.5 * nat["all"].median())]
m = nat.groupby(nat.index.to_period("M")).sum()
wd = open_days.groupby(open_days.index.to_period("M")).size()
per_wd = m.div(wd, axis=0)
yoy = ((per_wd / per_wd.shift(12) - 1) * 100).round(1)
yoy.index = yoy.index.astype(str)
yoy.columns = ["gp_all_yoy", "gp_sameday_yoy", "gp_gp_sameday_yoy"]
out = AE.join(yoy)
print(out.to_string())
print("\nGP appointment growth by month (per working day):")
print(yoy.loc["2025-06":].to_string())
out.to_csv("data/mackey/gp_vs_ae_yoy.csv")
