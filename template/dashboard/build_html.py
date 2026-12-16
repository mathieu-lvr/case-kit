#!/usr/bin/env python3
"""Plan A dashboard: annotated SQL -> one self-contained, Metabase-style HTML page.

No server, no CDN, no install beyond duckdb: charts are inline SVG.
Styled with the visual charter (purple/brown section titles, blue = input,
orange = output/alert, green = ok).

    uv run --with duckdb python3 build_html.py [dashboard.sql] [warehouse.duckdb] [title] [subtitle]
"""
import datetime
import html
import re
import sys
from pathlib import Path

import duckdb

HERE = Path(__file__).resolve().parent
SQL_FILE = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "dashboard.sql"
WAREHOUSE = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "dbt" / "warehouse.duckdb"
TITLE = sys.argv[3] if len(sys.argv) > 3 else "Santé des imports catalogue"
SUBTITLE = sys.argv[4] if len(sys.argv) > 4 else (
    "Suivi quotidien des imports de données clients, avec alertes et action suggérée. "
    "Destiné à l'équipe ops et aux account managers.")
OUT = HERE / "dashboard.html"

SECTION_RE = re.compile(r"^-- ── (.+?) ─+\s*$")
HEAD_RE = re.compile(r"^-- (\d+(?:\.\d+)?[a-z]?) (.+?)\s*\[\s*(.+?)\s*\]\s*$")

# Notion palette, so the page matches the documentation guidelines
C = {
    "purple": "#9065B0", "purple_bg": "#F4F0F7", "brown": "#9F6B53", "brown_bg": "#F4EEEE",
    "blue": "#337EA9", "blue_bg": "#E7F3F8", "orange": "#D9730D", "orange_bg": "#FBECDD",
    "green": "#448361", "green_bg": "#EDF3EC", "red": "#D44C47", "gray": "#787774",
    "text": "#37352F", "border": "#E9E9E7",
}
SERIES = [C["blue"], C["orange"], C["purple"], C["green"], C["brown"]]


def parse(text):
    sections, current, block = [], None, None
    for line in text.splitlines():
        s = SECTION_RE.match(line)
        if s:
            if block:
                current["items"].append(block)
                block = None
            current = {"title": s.group(1).strip(), "items": []}
            sections.append(current)
            continue
        h = HEAD_RE.match(line)
        if h and current is not None:
            if block:
                current["items"].append(block)
            block = {"num": h.group(1), "name": h.group(2).strip(), "viz": h.group(3).lower(),
                     "desc": [], "sql": []}
            continue
        if block is None:
            continue
        if line.strip().startswith("--"):
            if not block["sql"]:
                block["desc"].append(line.strip()[2:].strip())
        else:
            block["sql"].append(line)
    if block:
        current["items"].append(block)
    for sec in sections:
        for b in sec["items"]:
            b["sql"] = "\n".join(b["sql"]).strip().rstrip(";").strip()
            b["desc"] = " ".join(x for x in b["desc"] if x)
    return sections


def esc(v):
    if v is None:
        return "—"
    if isinstance(v, float):
        return f"{v:,.1f}".replace(",", " ")
    return html.escape(str(v))


def scalar(b, cols, rows):
    tone = b["viz"].split(":")[1] if ":" in b["viz"] else ""
    color = {"alert": C["orange"], "ok": C["green"]}.get(tone, C["text"])
    val = rows[0][0] if rows else None
    return f'<div class="big" style="color:{color}">{esc(val)}</div>'


def table(cols, rows):
    head = "".join(f"<th>{esc(c)}</th>" for c in cols)
    body = ""
    for r in rows:
        cells = ""
        for c, v in zip(cols, r):
            style = ""
            if c.lower() in ("alerte", "alert", "alert_type", "status", "statut"):
                bad = str(v).lower() not in ("ok", "success")
                style = (f' style="background:{C["orange_bg"]};color:{C["orange"]};font-weight:600"'
                         if bad else f' style="background:{C["green_bg"]};color:{C["green"]}"')
            cells += f"<td{style}>{esc(v)}</td>"
        body += f"<tr>{cells}</tr>"
    return f'<div class="tablewrap"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def numeric_cols(cols, rows):
    idx = []
    for i in range(1, len(cols)):
        vals = [r[i] for r in rows if r[i] is not None]
        if vals and all(isinstance(v, (int, float)) for v in vals):
            idx.append(i)
    return idx


def chart(kind, cols, rows):
    if not rows:
        return '<div class="empty">Aucune donnée</div>'
    series = numeric_cols(cols, rows)
    if not series:
        return table(cols, rows)
    W, H, L, B, T, R = 640, 260, 48, 46, 14, 14
    import math
    vals = [(r[i] or 0) for r in rows for i in series]
    vmax = max(vals) or 1
    vmin = 0
    if kind == "line" and min(vals) > 0.5 * vmax:
        # zoom on the variation instead of flattening it against zero
        vmin = math.floor(min(vals) * 0.95)
    if vmax <= 10:
        vmax = math.ceil(vmax) if vmax > 4 else 4
    pw, ph = W - L - R, H - T - B
    n = len(rows)
    svg = [f'<svg viewBox="0 0 {W} {H}" role="img">']
    for k in range(5):  # gridlines
        y = T + ph * k / 4
        val = vmax - (vmax - vmin) * k / 4
        svg.append(f'<line x1="{L}" y1="{y:.1f}" x2="{W-R}" y2="{y:.1f}" stroke="{C["border"]}"/>')
        lab = f"{val:,.0f}" if (vmax - vmin) >= 20 or float(val).is_integer() else f"{val:,.1f}"
        svg.append(f'<text x="{L-6}" y="{y+4:.1f}" text-anchor="end" class="ax">{lab}</text>')
    step = max(1, n // 8)
    if kind == "bar":
        bw = pw / n
        for j, r in enumerate(rows):
            for s_i, i in enumerate(series):
                w = bw * 0.7 / len(series)
                x = L + j * bw + bw * 0.15 + s_i * w
                h = ph * ((r[i] or 0) - vmin) / (vmax - vmin)
                svg.append(f'<rect x="{x:.1f}" y="{T+ph-h:.1f}" width="{w:.1f}" height="{h:.1f}" rx="3" '
                           f'fill="{SERIES[s_i % len(SERIES)]}"><title>{esc(r[0])}: {esc(r[i])}</title></rect>')
                svg.append(f'<text x="{x+w/2:.1f}" y="{T+ph-h-4:.1f}" text-anchor="middle" class="val">{esc(r[i])}</text>')
            if j % step == 0:
                svg.append(f'<text x="{L+j*bw+bw/2:.1f}" y="{H-B+16}" text-anchor="middle" class="ax">{esc(r[0])}</text>')
    else:
        for s_i, i in enumerate(series):
            pts = []
            for j, r in enumerate(rows):
                x = L + (pw * j / max(1, n - 1))
                y = T + ph - ph * ((r[i] or 0) - vmin) / (vmax - vmin)
                pts.append(f"{x:.1f},{y:.1f}")
            col = SERIES[s_i % len(SERIES)]
            svg.append(f'<polyline fill="none" stroke="{col}" stroke-width="2.5" points="{" ".join(pts)}"/>')
            for j, p in enumerate(pts):
                x, y = p.split(",")
                svg.append(f'<circle cx="{x}" cy="{y}" r="3" fill="{col}"><title>{esc(rows[j][0])}: {esc(rows[j][i])}</title></circle>')
        for j, r in enumerate(rows):
            if j % step == 0:
                x = L + (pw * j / max(1, n - 1))
                label = r[0].strftime("%d/%m") if hasattr(r[0], "strftime") else esc(r[0])
                svg.append(f'<text x="{x:.1f}" y="{H-B+16}" text-anchor="middle" class="ax">{label}</text>')
    svg.append("</svg>")
    legend = "".join(f'<span><i style="background:{SERIES[k % len(SERIES)]}"></i>{esc(cols[i])}</span>'
                     for k, i in enumerate(series))
    return "".join(svg) + f'<div class="legend">{legend}</div>'


def main():
    sections = parse(SQL_FILE.read_text(encoding="utf-8"))
    con = duckdb.connect(str(WAREHOUSE), read_only=True)
    parts, problems = [], []
    for s_i, sec in enumerate(sections):
        bg = C["purple_bg"] if s_i % 2 == 0 else C["brown_bg"]
        fg = C["purple"] if s_i % 2 == 0 else C["brown"]
        cards = []
        for b in sec["items"]:
            kind = b["viz"].split(":")[0]
            try:
                cur = con.execute(b["sql"])
                cols = [d[0] for d in cur.description]
                rows = cur.fetchall()
            except Exception as e:  # keep the page buildable, report the card
                problems.append(f"{b['num']}: {e}")
                cols, rows, kind = ["erreur"], [[str(e)[:200]]], "table"
            if kind == "scalar":
                inner, cls = scalar(b, cols, rows), "card small"
            elif kind in ("bar", "line"):
                inner, cls = chart(kind, cols, rows), "card half"
            else:
                inner, cls = table(cols, rows), "card full"
            desc = f'<div class="desc">{esc(b["desc"])}</div>' if b["desc"] else ""
            cards.append(f'<div class="{cls}"><div class="ct">{esc(b["name"])}</div>{desc}{inner}</div>')
        parts.append(f'<h2 style="background:{bg};color:{fg}">{esc(sec["title"])}</h2>'
                     f'<div class="grid">{"".join(cards)}</div>')

    now = datetime.datetime.now().strftime("%d/%m/%Y %H:%M")
    page = f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(TITLE)}</title>
<style>
  :root {{ color-scheme: light; }}
  body {{ margin:0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Inter, sans-serif;
         color:{C["text"]}; background:#FBFBFA; }}
  main {{ max-width: 1280px; margin: 0 auto; padding: 28px 32px 60px; }}
  h1 {{ font-size: 28px; margin: 0 0 6px; }}
  .intro {{ font-style: italic; color:{C["gray"]}; margin: 0 0 8px; }}
  .meta {{ font-size: 12px; color:{C["gray"]}; margin-bottom: 18px; }}
  .meta b.in {{ color:{C["blue"]}; }} .meta b.out {{ color:{C["orange"]}; }}
  h2 {{ font-size: 17px; padding: 8px 12px; border-radius: 6px; margin: 26px 0 12px; }}
  .grid {{ display:grid; grid-template-columns: repeat(4, 1fr); gap: 14px; }}
  .card {{ background:#fff; border:1px solid {C["border"]}; border-radius: 10px; padding: 14px 16px;
          box-shadow: 0 1px 2px rgba(15,15,15,.04); min-width:0; }}
  .small {{ grid-column: span 1; }} .half {{ grid-column: span 2; }} .full {{ grid-column: span 4; }}
  .ct {{ font-weight: 600; font-size: 14px; }}
  .desc {{ font-size: 12px; color:{C["gray"]}; margin: 2px 0 8px; }}
  .big {{ font-size: 36px; font-weight: 700; margin-top: 6px; font-variant-numeric: tabular-nums; }}
  svg {{ width:100%; height:auto; }} .ax {{ font-size: 11px; fill:{C["gray"]}; }}
  .val {{ font-size: 11px; fill:{C["text"]}; font-weight:600; }}
  .legend {{ font-size: 12px; color:{C["gray"]}; display:flex; gap:14px; }}
  .legend i {{ display:inline-block; width:10px; height:10px; border-radius:2px; margin-right:5px; }}
  .tablewrap {{ overflow-x:auto; }}
  table {{ width:100%; border-collapse: collapse; font-size: 13px; }}
  th {{ text-align:left; background:{C["blue_bg"]}; color:{C["blue"]}; padding: 7px 8px; font-weight:600; }}
  td {{ border-top: 1px solid {C["border"]}; padding: 7px 8px; vertical-align: top; }}
  .empty {{ color:{C["gray"]}; font-size: 13px; }}
  @media (max-width: 900px) {{ .grid {{ grid-template-columns: 1fr 1fr; }} .full, .half {{ grid-column: span 2; }} }}
</style></head>
<body><main>
<h1>{esc(TITLE)}</h1>
<p class="intro">{esc(SUBTITLE)}</p>
<div class="meta"><b class="in">● entrée</b> données brutes des imports &nbsp;·&nbsp; <b class="out">● sortie</b> alertes et actions &nbsp;·&nbsp; généré le {now}</div>
{"".join(parts)}
</main></body></html>"""
    OUT.write_text(page, encoding="utf-8")
    n_cards = sum(len(s["items"]) for s in sections)
    print(f"{OUT}  ({n_cards} cartes, {len(sections)} sections)")
    if problems:
        print("PROBLÈMES :", *problems, sep="\n  ")
        sys.exit(1)


if __name__ == "__main__":
    main()
