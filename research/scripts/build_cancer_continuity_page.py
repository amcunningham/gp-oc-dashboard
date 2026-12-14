"""Wrap the 'Continuity, trust and emergency presentation of cancer' doc's HTML export
in a standalone page for the GitHub Pages site (same styling as build_gp_access_page.py)."""
import re
import sys

src, out = sys.argv[1], sys.argv[2]
body = open(src, encoding="utf-8").read()

REPO = "https://github.com/amcunningham/gp-oc-dashboard"

# Byline: the export shows the author mention as a user id.
body = re.sub(
    r'<p><time data-atom="date" datetime="([^"]+)">[^<]*</time> · <span data-atom="mention"[^>]*>[^<]*</span></p>',
    lambda m: '<p class="sub">Anne Marie Cunningham · '
    + __import__("datetime").date.fromisoformat(m.group(1)).strftime("%-d %B %Y") + '</p>',
    body,
)
# Code links: point to main, and link the script.
body = body.replace(REPO + "/tree/ccr-f1bd8f97-xtli6z/research", REPO + "/tree/main/research")
body = body.replace(
    "<code>research/scripts/cancer_emergency_presentation_continuity.py</code>",
    f'<a href="{REPO}/blob/main/research/scripts/cancer_emergency_presentation_continuity.py">'
    "<code>research/scripts/cancer_emergency_presentation_continuity.py</code></a>",
)
assert "ccr-f1bd8f97" not in body, "branch reference left in page"
assert 'data-atom="mention"' not in body, "author id left in page"

page = f"""<!DOCTYPE html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Continuity, trust and emergency presentation of cancer</title>
<meta name="description" content="Practice-level analysis for England of GP continuity, trust and waiting time against the share of cancers diagnosed through an emergency presentation, 2024/25.">
<style>
  :root {{ --ink:#1a1a1a; --mut:#667; --line:#ddd; --bg:#fafafa; --card:#fff; --acc:#155fa0; }}
  body {{ font-family: system-ui, -apple-system, "Segoe UI", sans-serif; color:var(--ink); background:var(--bg);
         margin:0; padding:1.2rem; line-height:1.55; }}
  .wrap {{ max-width: 880px; margin:0 auto; background:var(--card); border:1px solid var(--line);
          border-radius:8px; padding:1.2rem 1.6rem 2rem; }}
  h1 {{ font-size:1.6rem; margin:.2rem 0 .3rem; line-height:1.25; }}
  h2 {{ font-size:1.2rem; margin:2rem 0 .5rem; border-bottom:1px solid var(--line); padding-bottom:.2rem; }}
  .sub {{ color:var(--mut); font-size:.92rem; margin:0 0 1rem; }}
  a {{ color:var(--acc); }}
  table {{ border-collapse:collapse; width:100%; margin:.8rem 0 1rem; font-size:.9rem; display:block; overflow-x:auto; }}
  th, td {{ border:1px solid var(--line); padding:.35rem .5rem; text-align:left; vertical-align:top; }}
  th {{ background:#f1f3f5; }}
  td p, th p, li p {{ margin:0; }}
  code {{ overflow-wrap:anywhere; font-size:.85em; background:#f1f3f5; padding:0 .2rem; border-radius:3px; }}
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
