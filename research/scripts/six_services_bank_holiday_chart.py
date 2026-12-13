"""Phone-sized chart: A&E, NHS 111, out of hours and general practice on a bank holiday Monday and the Tuesday after, as % of a normal
Monday / Tuesday. 2025 Monday bank holidays (Easter, early May, spring, August), except online
consultations (2026: Easter, early May, spring; no daily OC data for 2025).
Inputs: data/ed_icb/ooh_111_bank_holidays_2025.csv, ed_gp_bank_holidays.csv, gp_oc_bank_holidays_2526.csv.
Run from research/: PYTHONPATH=scripts python scripts/six_services_bank_holiday_chart.py
-> figures/six_services_bank_holiday.html (render to PNG with the dataviz render.js)"""
import pandas as pd
from ed_gp_hour_charts import W, H, INK, INK2, GRID, C1, C2, page

M25 = ["2025-04-21", "2025-05-05", "2025-05-26", "2025-08-25"]
M26 = ["2026-04-06", "2026-05-04", "2026-05-25"]
# (label, file, column, Mondays, group)
SERVICES = [("A&amp;E (Type 1)", "ooh_111_bank_holidays_2025.csv", "ed_ratio", M25, "urgent"),
            ("NHS 111 calls", "ooh_111_bank_holidays_2025.csv", "nhs111_calls_ratio", M25, "urgent"),
            ("GP out of hours", "ooh_111_bank_holidays_2025.csv", "ooh_ratio", M25, "urgent"),
            ("Practice phone calls", "ed_gp_bank_holidays.csv", "calls_ratio", M25, "gp"),
            ("Online consultations", "gp_oc_bank_holidays_2526.csv", "oc_ratio", M26, "gp"),
            ("Same-day appts", "ed_gp_bank_holidays.csv", "gp_sameday_ratio", M25, "gp")]
COL = {"urgent": C1, "gp": C2}


def values():
    rows = []
    for lab, f, c, mons, grp in SERVICES:
        d = pd.read_csv("data/ed_icb/" + f, parse_dates=["date"]).set_index("date")[c]
        mon = d.reindex(pd.to_datetime(mons)) * 100
        tue = d.reindex(pd.to_datetime(mons) + pd.Timedelta(days=1)) * 100
        rows.append(dict(label=lab, group=grp, mon=mon.mean(), mon_lo=mon.min(), mon_hi=mon.max(),
                         tue=tue.mean(), tue_lo=tue.min(), tue_hi=tue.max()))
    return pd.DataFrame(rows)


def main():
    v = values()
    LBL, GAPX, PWID = 112, 14, 130          # label column, gap between panels, panel width
    top, rh, bh = 84, 26, 14                # first row y, row height, bar height
    xmax = 150
    body = []
    panels = [("mon", "Bank holiday Monday", LBL), ("tue", "Tuesday after", LBL + PWID + GAPX)]
    bottom = top + rh * len(v)
    for key, head, x0 in panels:
        xs = lambda p: x0 + PWID * p / xmax
        body.append(f'<text class="lab" x="{x0}" y="{top - 12}">{head}</text>')
        for t in [0, 50, 100, 150]:
            body.append(f'<line x1="{xs(t):.1f}" x2="{xs(t):.1f}" y1="{top - 4}" y2="{bottom}" stroke="{GRID}"/>')
        for t in [0, 100]:
            body.append(f'<text class="ax" x="{xs(t):.1f}" y="{bottom + 13}" text-anchor="middle">{t}%</text>')
        body.append(f'<line x1="{xs(100):.1f}" x2="{xs(100):.1f}" y1="{top - 4}" y2="{bottom}" stroke="{INK}" '
                    f'stroke-dasharray="3 3"/>')
        for i, r in v.iterrows():
            y = top + rh * i + (rh - bh) / 2
            val = r[key]; w = PWID * min(val, xmax) / xmax
            c = COL[r.group]
            if w >= 1:
                rr = min(4, w)
                body.append(f'<path d="M{x0},{y:.1f} H{x0 + w - rr:.1f} Q{x0 + w:.1f},{y:.1f} {x0 + w:.1f},{y + rr:.1f} '
                            f'V{y + bh - rr:.1f} Q{x0 + w:.1f},{y + bh:.1f} {x0 + w - rr:.1f},{y + bh:.1f} H{x0} Z" fill="{c}"/>')
            lo, hi = r[key + "_lo"], r[key + "_hi"]
            tx = x0 + w + 3
            body.append(f'<text class="ax" x="{tx:.1f}" y="{y + bh - 3:.1f}" style="fill:{INK};paint-order:stroke;stroke:#fff;stroke-width:3px">{val:.0f}</text>')
            body.append(f'<rect class="hit" x="{x0}" y="{top + rh * i}" width="{PWID}" height="{rh}">'
                        f'<title>{r.label}, {head}: {val:.0f}% of normal (range {lo:.0f}–{hi:.0f}%)</title></rect>')
    for i, r in v.iterrows():
        body.append(f'<text class="ax" x="{LBL - 8}" y="{top + rh * i + rh / 2 + 3.5:.1f}" text-anchor="end" '
                    f'style="fill:{INK};font-size:10.5px">{r.label}</text>')
    body.append(f'<line x1="8" x2="{W - 8}" y1="{top + rh * 3:.1f}" y2="{top + rh * 3:.1f}" stroke="{INK2}" '
                f'stroke-width="0.5"/>')
    lx = 8
    for name, c, wd in [("Urgent care", C1, 82), ("General practice", C2, 110)]:
        body.append(f'<rect x="{lx}" y="44" width="10" height="10" rx="2" fill="{c}"/>')
        body.append(f'<text class="ax" x="{lx + 14}" y="53">{name}</text>')
        lx += wd
    body.append(f'<text class="ax" x="{W - 8}" y="53" text-anchor="end">dashed line = normal day</text>')
    trs = "".join(f"<tr><td>{r.label}</td><td>{r.mon:.1f}%</td><td>{r.tue:.1f}%</td></tr>" for _, r in v.iterrows())
    table = f"<table><tr><th>Service</th><th>BH Monday</th><th>Tuesday after</th></tr>{trs}</table>"
    html = page("A&amp;E, NHS 111, out of hours and general practice",
                "Bank holiday Monday and the Tuesday after, as % of a normal day", "\n".join(body),
                "Mean of 4 Monday bank hols 2025 (online consults: 3 in 2026).", table)
    open("figures/six_services_bank_holiday.html", "w").write(html)
    print(v.round(1).to_string())


if __name__ == "__main__":
    main()
