#!/usr/bin/env bash
# End to end on the running stack: every flow twice. First run must do all items, second run must skip all.
# Assertions read the audit database, not log lines.
set -euo pipefail
cd "$(dirname "$0")/.."
export MSYS_NO_PATHCONV=1
# The bot container runs as uid 10001; on Linux hosts the bind-mounted artifacts folder must be writable for it.
mkdir -p artifacts && chmod a+rwx artifacts 2>/dev/null || true
q() { docker compose exec -T audit-db psql -U rpa -d rpa -tAc "$1"; }
run() { docker compose --profile bots run --rm -T bots python -m "flows.$1" > /dev/null; }
check() {  # flow, key in stats, expected on run 1
  local flow=$1 key=$2 want=$3
  run "$flow"
  local first; first=$(q "select stats->>'$key' from runs where flow='$flow' and finished_at is not null order by started_at desc limit 1")
  run "$flow"
  local second skipped; second=$(q "select stats->>'$key' from runs where flow='$flow' and finished_at is not null order by started_at desc limit 1")
  skipped=$(q "select stats->>'skipped' from runs where flow='$flow' and finished_at is not null order by started_at desc limit 1")
  echo "$flow: run 1 $key=$first (want $want), run 2 $key=$second skipped=$skipped"
  [ "$first" = "$want" ] && [ "$second" = "0" ] && [ "$skipped" = "$want" ]
}
q "truncate done_items, steps, runs cascade" > /dev/null
uv run --with requests python scripts/seed_portals.py --reset-cases
check invoices downloaded 6
check crm_update updated 10
check case_form created 5
echo "e2e ok: $(q "select count(*) from steps") audited steps, $(q "select count(*) from steps where screenshot <> ''") with screenshots"
