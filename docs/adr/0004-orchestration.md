# 4. Orchestration with Prefect 3; audit data in Postgres

Date: 2026-12-14. Status: accepted.

## Decision
- Prefect 3.9 server in Compose, its database on the same Postgres as the audit tables (separate database).
- `flows/serve.py` serves three deployments: invoices hourly, CRM updates and cases every 15 minutes.
  Flow-level retry for invoices (1 retry after 30 s) on top of step retries.
- The bot worker is one image (Playwright's Chromium base, uv, non-root user).

## Consequences
- Prefect shows runs and logs; the audit tables answer business questions (which invoice, which contact, which screenshot).
