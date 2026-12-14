"""Wrap the doc's HTML export in a standalone page for the GitHub Pages site."""
import datetime
import re
import sys

src, out = sys.argv[1], sys.argv[2]
body = open(src, encoding="utf-8").read()

REPO = "https://github.com/amcunningham/gp-oc-dashboard"
TREE = REPO + "/tree/main/research"

# Byline: the export shows the author mention as a user id. Replace it with the author's name, the date
# of first publication (the doc's date block) and, if later, the date of this build.
def _byline(m):
    first = datetime.date.fromisoformat(m.group(1))
    today = datetime.date.today()
    s = '<p class="sub">Anne Marie Cunningham · First published ' + first.strftime("%-d %B %Y")
    if today > first:
        s += ' · Updated ' + today.strftime("%-d %B %Y")
    return s + '</p>'


body = re.sub(
    r'<p><time data-atom="date" datetime="([0-9-]+)"[^>]*>[^<]*</time> · <span data-atom="mention"[^>]*>[^<]*</span></p>',
    _byline, body)

# Reproducibility: point to main, with links.
body = body.replace(
    'in the GitHub repository amcunningham/gp-oc-dashboard, branch <code>ccr-f1bd8f97-xtli6z</code>, under <code>research/</code>.',
    f'in the GitHub repository <a href="{REPO}">amcunningham/gp-oc-dashboard</a>, under '
    f'<a href="{TREE}"><code>research/</code></a>.',
)
assert "ccr-f1bd8f97" not in body, "branch reference left in page"
assert "data-atom=\"mention\"" not in body, "author id left in page"

# Chart: the export keeps only the caption. Draw the same chart as static SVG.
rows = [
    ("A&amp;E (Type 1)", "ae", "urgent", 85.2, 101.3),
    ("NHS 111 calls", "nhs111", "urgent", 129.6, 107.0),
    ("GP out of hours", "ooh", "urgent", 128.5, 107.5),
    ("Practice phone calls", "calls", "gp", 8.0, 132.6),
    ("Online consultations", "oc", "gp", 2.6, 136.6),
    ("Same-day appointments", "sameday", "gp", 0.2, 123.0),
]
W, y0, rh, bh, vmax = 230, 112, 34, 18, 150
ACC, MUTED, GRID, REF, INK, MUT = "#155fa0", "#aab2bd", "#e3e3e3", "#555", "#1a1a1a", "#667"


def xs(p, v):
    return p + W * min(v, vmax) / vmax


def yy(r, i):
    return y0 + i * rh + (14 if r[2] == "gp" else 0)


bottom = y0 + len(rows) * rh + 14
s = [
    '<svg viewBox="0 0 760 380" role="img" font-size="13" font-family="system-ui, sans-serif" '
    'aria-label="On bank holiday Mondays A and E fell to 85 per cent of normal while 111 and out of hours rose to about 130 per cent">',
    f'<text x="8" y="28" font-size="15" font-weight="600" fill="{INK}">On bank holiday Mondays A&amp;E fell to 85% of normal; 111 and out of hours rose to about 130%</text>',
    f'<text x="8" y="50" fill="{MUT}">Each service as % of a normal day of the same weekday; dashed line = a normal day</text>',
    f'<text x="210" y="92" font-weight="600" fill="{INK}">Bank holiday Monday</text>',
    f'<text x="490" y="92" font-weight="600" fill="{INK}">Tuesday after</text>',
]
for i, r in enumerate(rows):
    fw = "600" if r[1] == "ae" else "400"
    s.append(f'<text x="196" y="{yy(r, i) + bh / 2 + 4}" text-anchor="end" fill="{INK}" font-weight="{fw}">{r[0]}</text>')
s.append(f'<line x1="8" x2="752" y1="{y0 + 3 * rh + 4}" y2="{y0 + 3 * rh + 4}" stroke="{GRID}"/>')
for key, px in (("mon", 210), ("tue", 490)):
    for t in (0, 50, 100, 150):
        s.append(f'<line x1="{xs(px, t)}" x2="{xs(px, t)}" y1="{y0 - 8}" y2="{bottom}" stroke="{GRID}"/>')
    for i, r in enumerate(rows):
        v = r[3] if key == "mon" else r[4]
        fill = ACC if r[1] == "ae" else MUTED
        w = max(xs(px, v) - px, 0.5)
        s.append(f'<rect x="{px}" y="{yy(r, i)}" width="{w:.1f}" height="{bh}" rx="3" fill="{fill}"><title>{r[0]}: {round(v)}% of normal</title></rect>')
        inside = 75 < v < 100
        tx = xs(px, v) - 6 if inside else xs(px, v) + 6
        anchor = "end" if inside else "start"
        col = "#ffffff" if inside else INK
        s.append(f'<text x="{tx:.1f}" y="{yy(r, i) + bh / 2 + 4}" text-anchor="{anchor}" fill="{col}">{round(v)}%</text>')
    s.append(f'<line x1="{xs(px, 100)}" x2="{xs(px, 100)}" y1="{y0 - 8}" y2="{bottom}" stroke="{REF}" stroke-dasharray="4 3"/>')
    s.append(f'<text x="{px}" y="{bottom + 18}" fill="{MUT}" font-size="12">0%</text>')
    s.append(f'<text x="{xs(px, 100)}" y="{bottom + 18}" text-anchor="middle" fill="{MUT}" font-size="12">100%</text>')
s.append("</svg>")
svg = "\n".join(s)
body, n = re.subn(r'(<figure data-embed="[^"]*">)', r"\1" + svg.replace("\\", "\\\\"), body)
assert n == 1, "chart figure not found"

# Contents list from the h2 headings.
toc = "".join(
    f'<li><a href="#{a}">{t}</a></li>' for a, t in re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', body)
)
body = body.replace('<h2 id="introduction">', f'<nav class="toc"><b>Contents</b><ol>{toc}</ol></nav>\n<h2 id="introduction">', 1)

page = f"""<!DOCTYPE html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Does better GP access reduce A&amp;E attendances or increase them?</title>
<meta name="description" content="Tests of two opposing claims about GP access and A&amp;E attendance in England, using public national data on NHS 111, general practice and A&amp;E.">
<style>
  :root {{ --ink:#1a1a1a; --mut:#667; --line:#ddd; --bg:#fafafa; --card:#fff; --acc:#155fa0; }}
  body {{ font-family: system-ui, -apple-system, "Segoe UI", sans-serif; color:var(--ink); background:var(--bg);
         margin:0; padding:1.2rem; line-height:1.55; }}
  .wrap {{ max-width: 880px; margin:0 auto; background:var(--card); border:1px solid var(--line);
          border-radius:8px; padding:1.2rem 1.6rem 2rem; }}
  h1 {{ font-size:1.6rem; margin:.2rem 0 .3rem; line-height:1.25; }}
  h2 {{ font-size:1.2rem; margin:2rem 0 .5rem; border-bottom:1px solid var(--line); padding-bottom:.2rem; }}
  h3 {{ font-size:1.02rem; margin:1.4rem 0 .4rem; }}
  .sub {{ color:var(--mut); font-size:.92rem; margin:0 0 1rem; }}
  a {{ color:var(--acc); }}
  table {{ border-collapse:collapse; width:100%; margin:.8rem 0 1rem; font-size:.9rem; display:block; overflow-x:auto; }}
  th, td {{ border:1px solid var(--line); padding:.35rem .5rem; text-align:left; vertical-align:top; }}
  th {{ background:#f1f3f5; }}
  td p, th p, li p {{ margin:0; }}
  code {{ font-size:.85em; background:#f1f3f5; padding:0 .2rem; border-radius:3px; }}
  figure {{ margin:1rem 0; }}
  figure svg {{ width:100%; height:auto; }}
  figcaption {{ color:var(--mut); font-size:.85rem; }}
  .toc {{ background:#f6f8fa; border:1px solid var(--line); border-radius:6px; padding:.6rem 1rem; font-size:.92rem; }}
  .toc ol {{ margin:.3rem 0 0 1.2rem; padding:0; columns:2; }}
  footer {{ color:var(--mut); font-size:.85rem; margin-top:2rem; border-top:1px solid var(--line); padding-top:.6rem; }}
</style>
</head>
<body>
<div class="wrap">
{body}
<footer>I write here in a personal capacity. This analysis is not produced, endorsed or reviewed by NHS England or any organisation I work with.</footer>
</div>
</body>
</html>
"""
open(out, "w", encoding="utf-8").write(page)
print("wrote", out, len(page))
