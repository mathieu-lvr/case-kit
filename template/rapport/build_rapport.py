#!/usr/bin/env python3
"""RAPPORT.md -> rapport.html, styled with the documentation guidelines.

  - H2 sections alternate purple / brown full-width backgrounds
  - a blockquote starting with an emoji becomes a coloured callout:
      🟢 green · 🔴 red · 🟠 orange · 🔵 blue · ⚡ green · anything else grey
  - ```mermaid blocks are rendered as diagrams (needs internet for mermaid.js)
  - the first line in italics stays as the intro sentence

    uv run --with markdown python3 build_rapport.py [../../work/RAPPORT.md]
"""
import re
import sys
from pathlib import Path

import markdown

HERE = Path(__file__).resolve().parent
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent.parent / "work" / "RAPPORT.md"
OUT = SRC.with_suffix(".html")

CALLOUT = {"🟢": ("#EDF3EC", "#448361"), "⚡": ("#EDF3EC", "#448361"), "🔴": ("#FDEBEC", "#D44C47"),
           "🟠": ("#FBECDD", "#D9730D"), "🔵": ("#E7F3F8", "#337EA9")}
GREY = ("#F1F1EF", "#787774")

text = SRC.read_text(encoding="utf-8")
# keep mermaid blocks away from the markdown engine
mermaids = []
def stash(m):
    mermaids.append(m.group(1))
    return f"\n\nMERMAID{len(mermaids) - 1}\n\n"
text = re.sub(r"```mermaid\n(.*?)```", stash, text, flags=re.S)

html = markdown.markdown(text, extensions=["tables", "fenced_code", "sane_lists", "md_in_html"])

for i, code in enumerate(mermaids):
    html = html.replace(f"<p>MERMAID{i}</p>", f'<pre class="mermaid">{code}</pre>')

EMOJI_START = re.compile(r"^\s*[\u2600-\u27BF\U0001F300-\U0001FAFF]")

def one_callout(inner):
    plain = re.sub(r"<[^>]+>", "", inner).strip()
    bg, fg = next((v for k, v in CALLOUT.items() if plain.startswith(k)), GREY)
    return f'<div class="callout" style="background:{bg};border-left:4px solid {fg}">{inner}</div>'

def callout(m):
    # consecutive "> ..." blocks get merged by markdown: split them again,
    # a new callout starts at every paragraph that begins with an emoji
    paras = re.findall(r"<p>.*?</p>", m.group(1), flags=re.S) or [m.group(1)]
    groups = []
    for para in paras:
        text_only = re.sub(r"<[^>]+>", "", para)
        if not groups or EMOJI_START.match(text_only):
            groups.append([para])
        else:
            groups[-1].append(para)
    return "".join(one_callout("".join(g)) for g in groups)
html = re.sub(r"<blockquote>(.*?)</blockquote>", callout, html, flags=re.S)

count = {"n": 0}
def h2(m):
    count["n"] += 1
    bg, fg = (("#F4F0F7", "#9065B0") if count["n"] % 2 else ("#F4EEEE", "#9F6B53"))
    return f'<h2 style="background:{bg};color:{fg}">{m.group(1)}</h2>'
html = re.sub(r"<h2>(.*?)</h2>", h2, html)
html = re.sub(r"<h3>(.*?)</h3>", r'<h3 style="color:#9065B0">\1</h3>', html)

title = re.search(r"<h1>(.*?)</h1>", html)
page = f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{re.sub(r'<[^>]+>', '', title.group(1)) if title else 'Rapport'}</title>
<style>
 body {{ margin:0; background:#FBFBFA; color:#37352F;
        font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Inter,sans-serif; line-height:1.55; }}
 main {{ max-width:1200px; margin:0 auto; padding:32px 40px 80px; }}
 h1 {{ font-size:32px; margin:0 0 6px; }}
 h1 + p em {{ color:#787774; }}
 h2 {{ font-size:20px; padding:8px 12px; border-radius:6px; margin:34px 0 14px; }}
 h3 {{ font-size:16px; margin:22px 0 8px; }}
 hr {{ border:none; border-top:1px solid #E9E9E7; margin:28px 0; }}
 table {{ width:100%; border-collapse:collapse; font-size:14px; margin:10px 0; }}
 th {{ background:#E7F3F8; color:#337EA9; text-align:left; padding:8px; }}
 td {{ border-top:1px solid #E9E9E7; padding:8px; vertical-align:top; }}
 .callout {{ border-radius:6px; padding:12px 16px; margin:12px 0; }}
 .callout p {{ margin:4px 0; }}
 code {{ background:#F1F1EF; color:#D44C47; padding:1px 5px; border-radius:4px; font-size:90%; }}
 pre:not(.mermaid) {{ background:#F7F6F3; padding:14px; border-radius:6px; overflow:auto; }}
 pre code {{ background:none; color:#37352F; }}
 details {{ margin:8px 0; }} summary {{ cursor:pointer; color:#787774; }}
 details img {{ max-width:100%; border:1px solid #E9E9E7; border-radius:6px; }}
 a {{ color:#337EA9; }}
 pre.mermaid {{ background:#fff; border:1px solid #E9E9E7; border-radius:6px; padding:14px; text-align:center; }}
</style></head>
<body><main>
{html}
</main>
<script type="module">
 import mermaid from "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs";
 mermaid.initialize({{ startOnLoad: true, theme: "neutral" }});
</script>
</body></html>"""
OUT.write_text(page, encoding="utf-8")
print(OUT)
