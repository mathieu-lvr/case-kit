#!/usr/bin/env bash
# One-shot setup of the case kit. Run from the cloned repo:  bash setup.sh
# Idempotent: safe to run twice. Target: < 1 min (plus Metabase in background).
#
# What it does, and why:
#   1. uv           -> one tool to get Python packages without touching the machine (no venv to manage)
#   2. dbt-duckdb   -> the convention staging -> intermediate -> marts, on a local file warehouse
#   3. sample data  -> a working pipeline ready to reuse or throw away
#   4. dashboard    -> plan A, a self-contained HTML page (always works)
#   5. Metabase     -> plan B, started in background only if the machine allows it
#   6. work/        -> the working folder of the case: CLAUDE.md, RAPPORT.md (the living report)
set -uo pipefail
KIT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ok()   { printf "  \033[32m✔\033[0m %s\n" "$1"; }
warn() { printf "  \033[33m!\033[0m %s\n" "$1"; }

echo "▶ 1/6 uv"
if ! command -v uv >/dev/null 2>&1; then
  curl -LsSf https://astral.sh/uv/install.sh | sh >/dev/null 2>&1
  export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
fi
command -v uv >/dev/null 2>&1 && ok "uv $(uv --version | cut -d' ' -f2)" || { warn "uv unavailable: fall back to plain python3 + HTML"; }

echo "▶ 2/6 dbt-duckdb (first run downloads it, ~20 s)"
DBT="uvx --from dbt-duckdb dbt"
$DBT --version >/dev/null 2>&1 && ok "dbt ready" || warn "dbt unavailable: write SQL directly in DuckDB"

echo "▶ 3/6 example pipeline on fake data"
cd "$KIT/template/dbt"
python3 generate_fake_data.py >/dev/null && ok "fake data generated (seeds/)"
if $DBT build --profiles-dir . > "$KIT/template/dbt/build.log" 2>&1; then
  ok "dbt build: $(grep -o 'PASS=[0-9]*' build.log | tail -1), see template/dbt/build.log"
else
  warn "dbt build failed, see template/dbt/build.log"
fi

echo "▶ 4/6 plan A dashboard (HTML)"
cd "$KIT/template/dashboard"
if uv run --with duckdb python3 build_html.py >/dev/null 2>&1; then
  ok "template/dashboard/dashboard.html"
  [ -z "${NO_OPEN:-}" ] && { (open dashboard.html 2>/dev/null || xdg-open dashboard.html 2>/dev/null) & }
else
  warn "dashboard build failed: run it by hand to see the error"
fi

echo "▶ 5/6 plan B Metabase (background)"
if [ -z "${NO_METABASE:-}" ]; then bash "$KIT/template/metabase/metabase_up.sh" | sed 's/^/    /'; else echo "    skipped (NO_METABASE)"; fi

echo "▶ 6/6 working folder"
mkdir -p "$KIT/work"
cp -n "$KIT/KIT.md" "$KIT/work/CLAUDE.md" 2>/dev/null || true
mkdir -p "$KIT/work/captures"
[ -f "$KIT/work/RAPPORT.md" ] || cp "$KIT/template/rapport/RAPPORT_modele.md" "$KIT/work/RAPPORT.md"
uv run -q --with markdown python3 "$KIT/template/rapport/build_rapport.py" "$KIT/work/RAPPORT.md" >/dev/null 2>&1 \
  || warn "rapport HTML: run build_rapport.py by hand"
ok "work/ (CLAUDE.md + RAPPORT.md + RAPPORT.html)"

echo
echo "✅ Prêt. Plan A : template/dashboard/dashboard.html · Plan B : http://localhost:3000 (si lancé)"
echo "   Ensuite : Claude lit CONTEXTE.md, me demande si j'ai des choses à ajouter, puis attend l'énoncé."
