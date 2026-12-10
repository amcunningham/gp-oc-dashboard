"""Phone-sized chart: A&E vs same-day GP appointments in the four Monday bank-holiday weeks of 2025,
each day as % of a normal day for that weekday. Input: data/ed_icb/ed_gp_bank_holidays.csv
(ed_bank_holidays.py). Run from research/: python scripts/ed_gp_bank_holiday_chart.py
-> figures/ed_gp_bank_holiday_week.html (render to PNG with the dataviz render.js)"""
import pandas as pd
from ed_gp_hour_charts import W, H, INK, INK2, GRID, C1, C2, C3, page
C4 = "#6c5ce7"

L, R, T, B = 44, 10, 62, 46
PW, PH = W - L - R, H - T - B
MONS = ["2025-04-21", "2025-05-05", "2025-05-26", "2025-08-25", "2026-04-06", "2026-05-04", "2026-05-25"]
COLS = ["ed_ratio", "gp_sameday_ratio", "calls_ratio", "oc_ratio"]
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri"]


def main():
    # 2025 weeks: calls from the Apr 2025-Jan 2026 practice panel; 2026 weeks: calls and OC from the
    # Dec 2025-Jun 2026 panels (gp_oc_bank_holidays_2526.csv). OC daily data exists only for 2026 weeks.
    d1 = pd.read_csv("data/ed_icb/ed_gp_bank_holidays.csv", parse_dates=["date"]).set_index("date")
    d2 = pd.read_csv("data/ed_icb/gp_oc_bank_holidays_2526.csv", parse_dates=["date"]).set_index("date")
    rows = []
    for m in MONS:
        src = d1 if m < "2026" else d2
        wk = src.loc[pd.date_range(m, periods=5)].reindex(columns=COLS)
        rows.append(wk.reset_index(drop=True))
    allw = pd.concat(rows, keys=MONS)
    avg = allw.groupby(level=1).mean() * 100
    lo, hi = allw.groupby(level=1).min() * 100, allw.groupby(level=1).max() * 100
    ymax = 150
    ys = lambda v: T + PH * (ymax - v) / ymax
    slot = PW / 5; bw = 11; gap = 1.5
    body = []
    for v in [0, 25, 50, 75, 100, 125, 150]:
        body.append(f'<line x1="{L}" x2="{L + PW}" y1="{ys(v):.1f}" y2="{ys(v):.1f}" stroke="{GRID}"/>')
        body.append(f'<text class="ax" x="{L - 5}" y="{ys(v) + 3:.1f}" text-anchor="end">{v}%</text>')
    for i, day in enumerate(DAYS):
        cx = L + slot * (i + 0.5)
        lab = "Mon (bank hol)" if i == 0 else day
        body.append(f'<text class="ax" x="{cx:.1f}" y="{T + PH + 14}" text-anchor="middle">{lab}</text>')
        SER = [("ed_ratio", C1, "A&amp;E"), ("gp_sameday_ratio", C2, "Same-day GP appts"), ("calls_ratio", C3, "GP phone calls"),
               ("oc_ratio", C4, "Online consultations")]
        for j, (col, c, name) in enumerate(SER):
            v = avg[col][i]
            x = cx - 2 * bw - 1.5 * gap + j * (bw + gap)
            h = max(ys(0) - ys(v), 0)
            if h > 0:
                r = min(4, h)
                body.append(f'<path d="M{x:.1f},{ys(0):.1f} V{ys(v) + r:.1f} Q{x:.1f},{ys(v):.1f} {x + r:.1f},{ys(v):.1f} '
                            f'H{x + bw - r:.1f} Q{x + bw:.1f},{ys(v):.1f} {x + bw:.1f},{ys(v) + r:.1f} V{ys(0):.1f} Z" fill="{c}"/>')
            body.append(f'<rect class="hit" x="{x - 2:.1f}" y="{T}" width="{bw + 4}" height="{PH}">'
                        f'<title>{name}, {day}: {v:.0f}% of normal (range {lo[col][i]:.0f}–{hi[col][i]:.0f}%)</title></rect>')
            if i < 2:
                ty = ys(v) - 4 if v > 1 else ys(0) - 4
                body.append(f'<text class="lab" x="{x + bw / 2:.1f}" y="{ty:.1f}" text-anchor="middle" '
                            f'style="font-size:8.5px">{v:.0f}</text>')
    body.append(f'<line x1="{L}" x2="{L + PW}" y1="{ys(100):.1f}" y2="{ys(100):.1f}" stroke="{INK}" '
                f'stroke-width="1" stroke-dasharray="3 3"/>')
    body.append(f'<text class="ax" x="{L + PW}" y="{ys(100) - 4:.1f}" text-anchor="end">normal day = 100%</text>')
    body.append(f'<line x1="{L}" x2="{L + PW}" y1="{ys(0):.1f}" y2="{ys(0):.1f}" stroke="{INK2}"/>')
    lx = 8
    for name, c, w_ in [("A&amp;E", C1, 50), ("Same-day appts", C2, 102), ("Phone calls", C3, 84), ("Online consults", C4, 90)]:
        body.append(f'<rect x="{lx}" y="44" width="10" height="10" rx="2" fill="{c}"/>')
        body.append(f'<text class="ax" x="{lx + 14}" y="53">{name}</text>')
        lx += w_
    trs = "".join(f"<tr><td>{dd}</td><td>{avg.ed_ratio[i]:.1f}%</td><td>{avg.gp_sameday_ratio[i]:.1f}%</td><td>{avg.calls_ratio[i]:.1f}%</td><td>{avg.oc_ratio[i]:.1f}%</td></tr>"
                  for i, dd in enumerate(DAYS))
    table = f"<table><tr><th>Day</th><th>A&amp;E</th><th>Same-day GP</th><th>GP calls</th><th>OC</th></tr>{trs}</table>"
    html = page("Bank holiday weeks: A&amp;E vs general practice",
                "Each day as % of a normal day for that weekday (labels on Mon, Tue)", "\n".join(body),
                "7 Monday bank hols 2025-26 (online consults: 3, 2026 only). A&amp;E: UKHSA.",
                table)
    open("figures/ed_gp_bank_holiday_week.html", "w").write(html)
    print(avg.round(1)); print(lo.round(0)); print(hi.round(0))


if __name__ == "__main__":
    main()
