"""Two phone-sized charts (HTML/SVG, rendered to PNG with the dataviz render script):
  1. Monday vs average Tue-Fri, by hour: GP calls (cloud telephony, June 2026, 2-hour bands)
     and A&E walk-in arrivals (ECDS 2025-26, hourly).
  2. A&E walk-in arrivals per day by hour: Monday, average Tue-Fri, average Sat/Sun.
Inputs: data/ed_icb/ed_hour_dow_2526.csv (ed_time_of_week.py), monday/tod_calls.csv.
Run from research/:  python scripts/ed_gp_hour_charts.py  -> figures/ed_gp_monday_hour.html,
figures/ed_walkin_hour_week.html
"""
import pandas as pd

W, H = 400, 300
L, R, T, B = 44, 92, 58, 52  # plot margins (right margin holds direct labels)
PW, PH = W - L - R, H - T - B
INK, INK2, GRID, SURF = "#191919", "#666666", "#e6e6e6", "#ffffff"
C1, C2, C3 = "#257de0", "#f47230", "#00b894"
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def xs(h):
    return L + PW * h / 24


def page(title, sub, svg_body, caveat, table_html):
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{title}</title>
<style>
body{{margin:0;background:{SURF};font-family:system-ui,-apple-system,"Segoe UI",sans-serif;color:{INK}}}
.viz-root{{width:{W}px}} svg text{{font-family:inherit}}
.t{{font-size:14px;font-weight:600;fill:{INK}}} .s{{font-size:11px;fill:{INK2}}}
.ax{{font-size:10px;fill:{INK2}}} .lab{{font-size:10.5px;font-weight:600;fill:{INK}}}
.hit{{fill:transparent}} .hit:hover+.tip,.tipg:hover .tip{{display:block}}
details{{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}} table{{border-collapse:collapse}}
td,th{{padding:1px 6px;text-align:right}}
</style></head><body><div class="viz-root">
<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{title}">
<text class="t" x="8" y="20">{title}</text>
<text class="s" x="8" y="36">{sub}</text>
{svg_body}
<text class="s" x="8" y="{H - 8}" style="font-size:9.5px">{caveat}</text>
</svg>
<details><summary>Data table</summary>{table_html}</details>
</div></body></html>"""


def axes(ymin, ymax, ticks, fmt, xlab="Hour of arrival / call"):
    ys = lambda v: T + PH * (ymax - v) / (ymax - ymin)
    g = []
    for v in ticks:
        y = ys(v)
        g.append(f'<line x1="{L}" x2="{L + PW}" y1="{y:.1f}" y2="{y:.1f}" stroke="{GRID}" stroke-width="1"/>')
        g.append(f'<text class="ax" x="{L - 5}" y="{y + 3:.1f}" text-anchor="end">{fmt(v)}</text>')
    for h in [0, 6, 12, 18, 24]:
        g.append(f'<text class="ax" x="{xs(h):.1f}" y="{T + PH + 14}" text-anchor="middle">{h:02d}:00</text>')
    g.append(f'<text class="ax" x="{L + PW / 2:.1f}" y="{T + PH + 28}" text-anchor="middle">{xlab}</text>')
    return "\n".join(g), ys


def chart_monday(ed, gp):
    w = ed.pivot(index="hour", columns="day", values="walkin")
    tf = w[DAYS[1:5]].mean(axis=1)
    ed_pct = (w.Monday / tf - 1) * 100
    bands = [(0, 6), (6, 8), (8, 10), (10, 12), (12, 14), (14, 16), (16, 18), (18, 18.5), (18.5, 24)]
    gp_pct = list((gp.Mon / gp.Tue_Fri - 1) * 100)
    g, ys = axes(0, 70, [0, 20, 40, 60], lambda v: f"+{v:.0f}%" if v else "0%")
    body = [g, f'<line x1="{L}" x2="{L + PW}" y1="{ys(0):.1f}" y2="{ys(0):.1f}" stroke="{INK2}" stroke-width="1"/>']
    # GP calls: step line over 2-hour bands
    pts = []
    for (a, b), v in zip(bands, gp_pct):
        pts += [(xs(a), ys(v)), (xs(b), ys(v))]
    body.append(f'<polyline fill="none" stroke="{C2}" stroke-width="2" stroke-linejoin="round" '
                f'points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}"/>')
    # A&E walk-ins: hourly, plotted at mid-hour
    pe = [(xs(h + 0.5), ys(v)) for h, v in ed_pct.items()]
    body.append(f'<polyline fill="none" stroke="{C1}" stroke-width="2" stroke-linejoin="round" '
                f'points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pe)}"/>')
    # hover targets
    for (a, b), v in zip(bands, gp_pct):
        body.append(f'<rect class="hit" x="{xs(a):.1f}" y="{ys(v) - 8:.1f}" width="{xs(b) - xs(a):.1f}" height="16">'
                    f'<title>GP calls {a:g}-{b:g}h: +{v:.0f}% on Monday</title></rect>')
    for h, v in ed_pct.items():
        body.append(f'<circle class="hit" cx="{xs(h + 0.5):.1f}" cy="{ys(v):.1f}" r="7">'
                    f'<title>A&amp;E walk-ins {h:02d}:00: {v:+.0f}% on Monday</title></circle>')
    # direct labels at right end + peak callouts
    body.append(f'<text class="lab" x="{L + PW + 6}" y="{ys(gp_pct[-1]) - 4:.1f}">GP phone</text>')
    body.append(f'<text class="lab" x="{L + PW + 6}" y="{ys(gp_pct[-1]) + 8:.1f}">calls</text>')
    body.append(f'<text class="lab" x="{L + PW + 6}" y="{ys(ed_pct.iloc[-1]) + 4:.1f}">A&amp;E walk-ins</text>')
    body.append(f'<rect x="{L + PW + 2}" y="{ys(gp_pct[-1]) - 12:.1f}" width="2" height="22" fill="{C2}"/>')
    body.append(f'<rect x="{L + PW + 2}" y="{ys(ed_pct.iloc[-1]) - 6:.1f}" width="2" height="12" fill="{C1}"/>')
    body.append(f'<text class="ax" x="{xs(9):.1f}" y="{ys(gp_pct[2]) - 6:.1f}" text-anchor="middle">+{gp_pct[2]:.0f}%</text>')
    body.append(f'<text class="ax" x="{xs(10.5):.1f}" y="{ys(ed_pct[10]) - 7:.1f}" text-anchor="middle">+{ed_pct[10]:.0f}%</text>')
    rows = "".join(f"<tr><td>{h:02d}:00</td><td>{v:+.1f}%</td></tr>" for h, v in ed_pct.items())
    grows = "".join(f"<tr><td>{a:g}-{b:g}h</td><td>{v:+.1f}%</td></tr>" for (a, b), v in zip(bands, gp_pct))
    table = (f"<table><tr><th>A&amp;E hour</th><th>Mon vs Tue-Fri</th></tr>{rows}</table>"
             f"<table><tr><th>GP calls band</th><th>Mon vs Tue-Fri</th></tr>{grows}</table>")
    return page("Monday vs average Tue–Fri, by hour",
                "% more on Monday than an average Tuesday–Friday", "\n".join(body),
                "A&amp;E: ECDS 2025-26, all A&amp;E types. GP: cloud telephony, Jun 2026.", table)


def chart_week(ed):
    w = ed.pivot(index="hour", columns="day", values="walkin") / 52  # per day (52 of each weekday/yr)
    series = [("Monday", w.Monday, C1), ("Tue–Fri", w[DAYS[1:5]].mean(axis=1), C2),
              ("Sat–Sun", w[["Saturday", "Sunday"]].mean(axis=1), C3)]
    g, ys = axes(0, 6500, [0, 2000, 4000, 6000], lambda v: f"{v / 1000:.0f}k" if v else "0", xlab="Hour of arrival")
    body = [g, f'<line x1="{L}" x2="{L + PW}" y1="{ys(0):.1f}" y2="{ys(0):.1f}" stroke="{INK2}" stroke-width="1"/>']
    for name, s, c in series:
        pts = " ".join(f"{xs(h + 0.5):.1f},{ys(v):.1f}" for h, v in s.items())
        body.append(f'<polyline fill="none" stroke="{c}" stroke-width="2" stroke-linejoin="round" points="{pts}"/>')
        for h, v in s.items():
            body.append(f'<circle class="hit" cx="{xs(h + 0.5):.1f}" cy="{ys(v):.1f}" r="7">'
                        f'<title>{name} {h:02d}:00: {v:,.0f} walk-ins per day</title></circle>')
    # direct labels near the 10:00-11:00 peak region, stacked to the right
    # Direct labels: Monday above its peak; Sat-Sun under its line (open area below the curve);
    # Tue-Fri in the clear space above the evening tail, with a leader to its line.
    tf_s, we_s = series[1][1], series[2][1]
    lab = {"Monday": (xs(10.5), ys(series[0][1][10]) - 8),
           "Sat–Sun": (xs(9.6), ys(we_s[11]) + 36),
           "Tue–Fri": (xs(20.3), ys(3900))}
    body.append(f'<line x1="{xs(19.5):.1f}" y1="{ys(tf_s[19]) - 3:.1f}" x2="{xs(20.3) - 1:.1f}" '
                f'y2="{ys(3900) + 2:.1f}" stroke="{INK2}" stroke-width="1"/>')
    for name, s_, c in series:
        x, y = lab[name]
        body.append(f'<rect x="{x - 2:.1f}" y="{y - 9:.1f}" width="2" height="11" fill="{c}"/>')
        body.append(f'<text class="lab" x="{x + 3:.1f}" y="{y:.1f}">{name}</text>')
    # legend row
    lx = 8
    for name, _, c in series:
        body.append(f'<line x1="{lx}" x2="{lx + 14}" y1="49" y2="49" stroke="{c}" stroke-width="2"/>')
        body.append(f'<text class="ax" x="{lx + 18}" y="52">{name}</text>')
        lx += 72
    rows = "".join(f"<tr><td>{h:02d}:00</td>" + "".join(f"<td>{s[h]:,.0f}</td>" for _, s, _ in series) + "</tr>"
                   for h in range(24))
    table = ("<table><tr><th>Hour</th>" + "".join(f"<th>{n}</th>" for n, _, _ in series) + f"</tr>{rows}</table>")
    return page("A&amp;E walk-in arrivals per day, by hour",
                "England, average per day, 2025-26 (excludes ambulance arrivals)", "\n".join(body),
                "ECDS 2025-26, all A&amp;E types incl. UTC/MIU. Per day = yearly total ÷ 52.", table)


def main():
    ed = pd.read_csv("data/ed_icb/ed_hour_dow_2526.csv")
    gp = pd.read_csv("monday/tod_calls.csv")
    open("figures/ed_gp_monday_hour.html", "w").write(chart_monday(ed, gp))
    open("figures/ed_walkin_hour_week.html", "w").write(chart_week(ed))


if __name__ == "__main__":
    main()
