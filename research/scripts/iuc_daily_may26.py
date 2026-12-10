"""NHS 111 (IUC ADC) daily volumes and dispositions, May 2026, England.

Source: NHS England, IUC ADC provisional raw weekly file for May 2026
(data/iuc/Provisional-IUCADC-Raw-May26.csv): daily counts for each of 28 IUC
contract areas. Item definitions from IUC ADC Specification 2026-27.

Compares weekdays, weekends and the two bank holidays (Mon 4 and Mon 25 May)
with the Tue-Fri mean and with the other Mondays (11 and 18 May).
"""
import pandas as pd

ITEMS = {
    "A01": "calls received",
    "A03": "calls answered",
    "C01": "calls triaged",
    "D01": "clinician assessed",
    "E02": "ambulance disposition",
    "E03": "recommended ETC (any emergency treatment centre)",
    "E04": "recommended Type 1/2 ED",
    "E05": "recommended SDEC",
    "E12": "dental",
    "E13": "pharmacist",
    "E14": "repeat prescription",
    "E15": "other service",
    "E16": "self-care",
    "E18": "other outcome",
    "E34": "recommended contact primary care",
    "G03": "booked into GP practice or GP access hub",
    "G05": "booked into IUC treatment service",
    "G09": "booked slot at Type 1/2 ED",
}
DISP = ["E02", "E03", "E05", "E12", "E13", "E14", "E15", "E16", "E18", "E34"]  # sum = E01
BH = pd.to_datetime(["2026-05-04", "2026-05-25"])

d = pd.read_csv("data/iuc/Provisional-IUCADC-Raw-May26.csv")
d["date"] = pd.to_datetime(d.DATE, dayfirst=True)
w = d.pivot_table(index="date", columns="ITEM_NUMBER", values="VALUE", aggfunc="sum")
w["E01"] = w[DISP].sum(axis=1)
w["dow"] = w.index.day_name().str[:3]
w["type"] = w.dow.where(~w.index.isin(BH), "BankHol")
w.loc[w.dow.isin(["Tue", "Wed", "Thu", "Fri"]) & ~w.index.isin(BH), "type"] = "Tue-Fri"
w.loc[(w.dow == "Mon") & ~w.index.isin(BH), "type"] = "Mon"

cols = list(ITEMS) + ["E01"]
mean = w.groupby("type")[cols].mean().reindex(["Mon", "Tue-Fri", "Sat", "Sun", "BankHol"])
idx = (mean / mean.loc["Tue-Fri"] * 100).round(0)

share = w[DISP + ["E04"]].div(w.E01, axis=0) * 100
share["type"] = w.type
shm = share.groupby("type").mean().reindex(mean.index).round(1)
per_call = pd.DataFrame({
    "ED (E04) per 100 triaged": w.E04 / w.C01 * 100,
    "ETC (E03) per 100 triaged": w.E03 / w.C01 * 100,
    "primary care (E34) per 100 triaged": w.E34 / w.C01 * 100,
    "booked GP (G03) per 100 triaged": w.G03 / w.C01 * 100,
    "type": w.type}).groupby("type").mean().reindex(mean.index).round(1)

pd.set_option("display.width", 200)
with open("data/iuc/run_output_iuc_may26.txt", "w") as f:
    for title, t in [("Mean daily count, England (28 contract areas)", mean.round(0).T),
                     ("Index, Tue-Fri mean = 100", idx.T),
                     ("Share of all dispositions (E01), %", shm.T),
                     ("Per 100 calls triaged", per_call.T)]:
        f.write(f"\n== {title}\n{t.to_string()}\n")
    f.write("\n== Days\n" + w[["dow", "type", "A01", "C01", "E04", "E34", "G03"]].to_string() + "\n")
w.drop(columns=["dow"]).to_csv("data/iuc/iuc_daily_may26_england.csv")
print(open("data/iuc/run_output_iuc_may26.txt").read())
