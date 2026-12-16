#!/usr/bin/env bash
# Plan B: start Metabase in the background, self-contained in this folder.
# Needs either the `metabase` command (Homebrew) or Java 21+. Otherwise it exits
# cleanly and you stay on plan A (dashboard.html), which always works.
#
#   bash metabase_up.sh        -> http://localhost:3000  (log: metabase/metabase.log)
#
# Then: uv run --with duckdb python3 metabase_dashboard.py
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
mkdir -p "$HERE/plugins" "$HERE/tmp"

# Versions are PINNED: the DuckDB driver is built for one Metabase major version,
# and "latest" of each can drift apart (Metabase 65 + driver 2.x has no Intel-Mac library).
MB_JAR_VERSION="0.63.5"
DRIVER_FOR_63="1.5.6.0"      # Metabase 63 + DuckDB 1.5.6, macOS universal library
DRIVER_FOR_65="2.0.1.0"      # Metabase 65 + DuckDB 2.0.1

# 1. Metabase itself: Homebrew install if present, else a pinned jar (needs Java 21+)
if command -v metabase >/dev/null 2>&1; then
  CMD=(metabase)
  MB_MAJOR=$(brew list --versions metabase 2>/dev/null | awk '{print $2}' | cut -d. -f2)
else
  JAVA_MAJOR=$(java -version 2>&1 | awk -F'"' '/version/ {split($2,a,"."); print a[1]}')
  if [ -z "${JAVA_MAJOR:-}" ] || [ "$JAVA_MAJOR" -lt 21 ]; then
    echo "No Metabase and no Java 21+: stay on plan A (dashboard.html)."
    exit 0
  fi
  if [ ! -f "$HERE/metabase.jar" ]; then
    echo "Downloading metabase.jar $MB_JAR_VERSION (~750 MB)..."
    curl -fsSL -o "$HERE/metabase.jar" "https://downloads.metabase.com/v$MB_JAR_VERSION/metabase.jar" \
      || { rm -f "$HERE/metabase.jar"; echo "Download failed: stay on plan A."; exit 0; }
  fi
  CMD=(java -jar "$HERE/metabase.jar")
  MB_MAJOR=63
fi

# 2. The DuckDB driver matching that Metabase version
if [ "${MB_MAJOR:-63}" -ge 65 ]; then DRIVER="$DRIVER_FOR_65"; else DRIVER="$DRIVER_FOR_63"; fi
if [ ! -f "$HERE/plugins/duckdb.metabase-driver.jar" ]; then
  echo "Downloading the DuckDB driver $DRIVER..."
  curl -fsSL -o "$HERE/plugins/duckdb.metabase-driver.jar" \
    "https://github.com/motherduckdb/metabase_duckdb_driver/releases/download/$DRIVER/duckdb.metabase-driver.jar" \
    || { rm -f "$HERE/plugins/duckdb.metabase-driver.jar"; echo "Driver download failed: stay on plan A."; exit 0; }
fi

export MB_PLUGINS_DIR="$HERE/plugins"
export MB_DB_TYPE=h2
export MB_DB_FILE="$HERE/metabase-app-db"
export MB_JETTY_PORT="${MB_JETTY_PORT:-3000}"
# The DuckDB driver unpacks a ~100 MB native library on first connection (~8 s);
# Metabase gives up at 10 s by default, so raise the ceiling.
export MB_DB_CONNECTION_TIMEOUT_MS=60000
export JAVA_TOOL_OPTIONS="-Djava.io.tmpdir=$HERE/tmp"

nohup "${CMD[@]}" > "$HERE/metabase.log" 2>&1 &
echo $! > "$HERE/metabase.pid"
echo "Metabase starting (pid $(cat "$HERE/metabase.pid")) on http://localhost:$MB_JETTY_PORT : ~1-2 min."
