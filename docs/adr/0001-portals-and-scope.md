# 1. Target portals: self-hosted open-source apps, worked through the UI only

Date: 2026-12-14. Status: accepted.

## Context
RPA is for systems without a usable API. A showcase must not log in to third-party sites, use real accounts or work
around bot protection.

## Decision
- Invoice Ninja 5.14.1 (client portal: download invoices) and EspoCRM 9.3.12 (update contacts, submit cases),
  both self-hosted in Docker Compose with their own databases.
- Bots use only the browser UI. The portals' APIs are used for two things only: seeding test data and
  checking results independently of the bot (for example, reading a contact back after the bot saved it).
- Test data only: example.test addresses, fictional 202-555-01xx numbers, local passwords.
- No CAPTCHA, no bot-detection workarounds.

## Consequences
- Every result can be reproduced from `docker compose up` plus `scripts/seed_portals.py`.
- Invoice Ninja generates PDFs only for `.test` domains: nginx answers as `ninja.test` inside the Docker network.
