#!/usr/bin/env bash
# Writes .env from .env.example with a fresh Invoice Ninja APP_KEY. Run once.
set -euo pipefail
cd "$(dirname "$0")/.."
[ -f .env ] && { echo ".env exists"; exit 0; }
key=$(docker run --rm --entrypoint php invoiceninja/invoiceninja-debian:5.14.1 /var/www/html/artisan key:generate --show | tail -1)
sed "s#^NINJA_APP_KEY=.*#NINJA_APP_KEY=$key#" .env.example > .env
echo "wrote .env"
