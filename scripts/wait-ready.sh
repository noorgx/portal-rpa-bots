#!/usr/bin/env bash
# Waits until both portals answer (Invoice Ninja installs itself on first start; EspoCRM too).
set -euo pipefail
for url in http://localhost:8012/client/login http://localhost:8013/; do
  curl -sf -o /dev/null --retry 60 --retry-delay 5 --retry-all-errors --max-time 10 "$url" && echo "ready: $url"
done
