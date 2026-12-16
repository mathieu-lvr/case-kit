#!/usr/bin/env python3
"""Plan B dashboard: the SAME dashboard.sql as the HTML page, provisioned into Metabase.

Fully automatic, no click in the UI:
  1. waits for Metabase to be up
  2. creates the admin account on first run (or logs in)
  3. connects a read-only SNAPSHOT of the DuckDB warehouse
     (DuckDB allows one writer OR several readers: a snapshot lets dbt keep building)
  4. creates one card per question, lays them out under section headers
  5. runs every card through Metabase and reports any empty or broken one

    uv run --with duckdb python3 metabase_dashboard.py [dashboard.sql] [warehouse.duckdb] [title]
"""
import json

import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "dashboard"))
from build_html import parse  # same parser = same dashboard  # noqa: E402

SQL_FILE = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "dashboard" / "dashboard.sql"
WAREHOUSE = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "dbt" / "warehouse.duckdb"
TITLE = sys.argv[3] if len(sys.argv) > 3 else "Santé des imports catalogue"
BASE = "http://localhost:3000/api"
ADMIN = {"email": "admin@case.local", "password": "Case-kit-2026!", "first_name": "Case", "last_name": "Kit"}
SESSION = {"id": None}

# Notion palette (documentation guidelines)
BLUE, ORANGE, GREEN, PURPLE = "#337EA9", "#D9730D", "#448361", "#9065B0"


def api(method, path, payload=None, auth=True):
    data = json.dumps(payload).encode() if payload is not None else None
    headers = {"Content-Type": "application/json"}
    if auth and SESSION["id"]:
        headers["X-Metabase-Session"] = SESSION["id"]
    req = urllib.request.Request(BASE + path, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            body = r.read()
            return json.loads(body) if body else {}
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{method} {path} -> {e.code}: {e.read()[:400].decode()}") from None


def wait_up(timeout=240):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            if api("GET", "/health", auth=False).get("status") == "ok":
                return
        except Exception:
            pass
        time.sleep(3)
    sys.exit("Metabase is not up after 4 min: stay on plan A (dashboard.html).")


def login():
    props = api("GET", "/session/properties", auth=False)
    token = props.get("setup-token")
    if token and not props.get("has-user-setup"):
        res = api("POST", "/setup", {"token": token, "user": {**ADMIN, "site_name": "Case kit"},
                                      "prefs": {"site_name": "Case kit", "allow_tracking": False}},
                  auth=False)
        SESSION["id"] = res["id"]
        print("Admin created:", ADMIN["email"], "/", ADMIN["password"])
    else:
        SESSION["id"] = api("POST", "/session", {"username": ADMIN["email"], "password": ADMIN["password"]},
                            auth=False)["id"]


def connect_warehouse():
    # The Metabase DuckDB driver embeds an older DuckDB than dbt: a plain copy can be
    # unreadable ("database file with version number ..."). So the snapshot is rewritten
    # in an older storage format, with every table AND view materialized as a table.
    import duckdb
    snap = HERE / f"warehouse_snapshot_{int(time.time())}.duckdb"
    con = duckdb.connect()
    con.execute(f"ATTACH '{WAREHOUSE}' AS src (READ_ONLY)")
    for version in ("v1.0.0", None):
        try:
            opt = f" (STORAGE_VERSION '{version}')" if version else ""
            con.execute(f"ATTACH '{snap}' AS dst{opt}")
            break
        except Exception:
            if snap.exists():
                snap.unlink()
    rels = con.execute("select table_name from information_schema.tables "
                       "where table_catalog = 'src' and table_schema = 'main'").fetchall()
    for (name,) in rels:
        con.execute(f'create table dst.main."{name}" as select * from src.main."{name}"')
    con.close()
    details = {"database_file": str(snap), "read_only": True}
    existing = [d for d in api("GET", "/database")["data"] if d["engine"] == "duckdb"]
    if existing:
        db_id = existing[0]["id"]
        api("PUT", f"/database/{db_id}", {"details": details})
    else:
        db_id = api("POST", "/database", {"engine": "duckdb", "name": "warehouse", "details": details})["id"]
    api("POST", f"/database/{db_id}/sync_schema")
    return db_id


def card_spec(viz, cols, types):
    kind = viz.split(":")[0]
    tone = viz.split(":")[1] if ":" in viz else ""
    numeric = [c for c, t in zip(cols, types) if any(k in t for k in ("INT", "DOUBLE", "DECIMAL", "FLOAT"))]
    if kind == "scalar":
        vs = {}
        if tone == "alert":
            vs = {"scalar.field": cols[0], "column_settings": {}, "card.title": None}
        return "scalar", vs
    if kind in ("bar", "line") and numeric:
        dim = cols[0]
        mets = [m for m in numeric if m != dim][:3]
        colors = [BLUE, ORANGE, PURPLE]
        return kind, {"graph.dimensions": [dim], "graph.metrics": mets,
                      "series_settings": {m: {"color": colors[i % 3]} for i, m in enumerate(mets)}}
    return "table", {}


def main():
    import duckdb
    wait_up()
    login()
    db_id = connect_warehouse()
    con = duckdb.connect(str(WAREHOUSE), read_only=True)
    sections = parse(SQL_FILE.read_text(encoding="utf-8"))

    coll = api("POST", "/collection", {"name": TITLE, "parent_id": None})["id"]
    for sec in sections:
        for b in sec["items"]:
            cur = con.execute(f"select * from ({b['sql']}) limit 0")
            cols = [d[0] for d in cur.description]
            types = [str(d[1]).upper() for d in cur.description]
            display, vs = card_spec(b["viz"], cols, types)
            b["display"] = display
            b["card_id"] = api("POST", "/card", {
                "name": b["name"], "description": b["desc"] or None, "collection_id": coll,
                "display": display, "visualization_settings": vs,
                "dataset_query": {"type": "native", "database": db_id,
                                  "native": {"query": b["sql"], "template-tags": {}}},
            })["id"]
    con.close()

    dash = api("POST", "/dashboard", {"name": TITLE, "collection_id": coll,
                                      "description": "Généré depuis dashboard.sql (même source que dashboard.html)."})["id"]
    dashcards, row, neg = [], 0, -1
    for s_i, sec in enumerate(sections):
        dashcards.append({"id": neg, "card_id": None, "row": row, "col": 0, "size_x": 24, "size_y": 1,
                          "visualization_settings": {
                              "virtual_card": {"name": None, "display": "heading", "visualization_settings": {},
                                               "dataset_query": {}, "archived": False},
                              "text": sec["title"], "dashcard.background": False}})
        neg, row, col, line_h = neg - 1, row + 1, 0, 0
        for b in sec["items"]:
            w, h = {"scalar": (6, 3), "table": (24, 7)}.get(b["display"], (12, 6))
            if col + w > 24:
                row, col, line_h = row + line_h, 0, 0
            dashcards.append({"id": neg, "card_id": b["card_id"], "row": row, "col": col,
                              "size_x": w, "size_y": h, "visualization_settings": {}})
            neg, col, line_h = neg - 1, col + w, max(line_h, h)
        row += line_h
    api("PUT", f"/dashboard/{dash}", {"dashcards": dashcards})

    bad = []
    for sec in sections:
        for b in sec["items"]:
            res = api("POST", f"/card/{b['card_id']}/query")
            n = len(res.get("data", {}).get("rows", []))
            if res.get("status") != "completed" or n == 0:
                bad.append(f"{b['num']} {b['name']}: status={res.get('status')} rows={n}")
    print("Cartes en erreur :", *bad, sep="\n  ") if bad else print("Toutes les cartes renvoient des données.")
    print(f"http://localhost:3000/dashboard/{dash}   (login {ADMIN['email']} / {ADMIN['password']})")


if __name__ == "__main__":
    main()
