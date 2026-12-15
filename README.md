# Portal RPA Bots

Showcase project (not client work). Bots that work web portals through the browser, because the portals offer no
usable API: download invoices, update CRM records, submit forms. Retries, a screenshot per step, an audit log,
idempotent reruns, and an AI vision fallback when a page changes.

![Containers](docs/diagrams/02-containers.png)

## Results

Portals are self-hosted open-source apps: Invoice Ninja 5.14.1 (client portal) and EspoCRM 9.3.12.

| Flow | What it does | Run 1 | Run 2 (rerun) |
|---|---|---|---|
| `invoices` | log in to the client portal, download each invoice PDF, check `%PDF` + SHA-256 | 6 downloaded (~78 KB each) | 0 downloaded, 6 skipped |
| `crm_update` | apply a CSV of contact changes in the CRM UI, read each back | 10 updated | 0 updated, 10 skipped |
| `case_form` | file queued support requests through the Case form, never twice | 5 created | 0 created, 5 skipped |

- End to end on the live portals: **74 audited steps, 68 with screenshots**, all asserted from the audit database (`scripts/e2e.sh`).
- Independent check: EspoCRM's API returns the bot's values (for example `+12025550900` and the new description).
- Page drift test: the login button is renamed after load, every selector misses, the vision fallback clicks it, the flow
  still logs in and reads 6 invoices; the audit log records one `fallback:login` step.
- Tests: 15 (runner, retries, backoff, rejection, vision request shape, live portal drift). The live-model test runs only with an API key.

## How a step works

![Sequence](docs/diagrams/05-sequence.png)

- `Bot.step`: 3 attempts, backoff 1 s then 2 s, a screenshot after every attempt, one audit row per attempt.
- A retry is a whole business action (open, edit, save one contact) from a known page, never a half-finished form.
- `ItemRejected`: the portal marked a field invalid. No retry; the item fails at once with the field names.
- `done_items (flow, item_key)`: invoice number, CSV row hash, case reference. Reruns skip finished items;
  the case flow also searches the CRM before creating.

Real failures the audit trail caught during development, each fixed from one screenshot:
the portal's list "Download" opens a second page instead of a file; the CRM phone widget adds its own `+1`;
7-digit test numbers fail the CRM's phone validation.

## Screenshots
Local stack after `scripts/e2e.sh` (every flow twice).

| | |
|---|---|
| ![Runs](docs/screenshots/01-prefect-runs.png) **Prefect:** each flow run twice, all completed | ![Run](docs/screenshots/02-prefect-run-invoices.png) **Invoices run 1:** 6 downloaded, 0 skipped, 0 failed |
| ![Portal](docs/screenshots/03-invoice-ninja-portal.png) **Invoice Ninja client portal** the bot works through (6 invoices) | ![Contacts](docs/screenshots/04-crm-contacts.png) **EspoCRM after `crm_update`:** the 10 contacts in the CSV have new numbers, the others are untouched |
| ![Contact](docs/screenshots/05-crm-contact-updated.png) **One updated contact:** phone and description written by the bot | ![Steps](docs/screenshots/06-bot-steps-invoices.png) **The bot's own step screenshots**, one per audited step |
| ![Drift](docs/screenshots/07-bot-steps-drift.png) **Page drift test:** selectors miss, step 004 is the fallback click (test stub standing in for the vision model, as in CI) | |

## AI vision fallback ([ADR 3](docs/adr/0003-ai-vision-fallback.md))

- Each target has ordered selectors and a plain description, for example "the blue Login button under the password field".
- When every selector misses: one 1280x800 screenshot to Claude Opus 5.5 with the computer toolset
  (`computer_toolset_20260801`). Only one `left_click` is executed; any other action is refused. At most 3 turns.
- Every fallback writes an audit row with the point clicked, so changed pages show up in reports before they break flows.
- Billed, so it runs only with `ANTHROPIC_API_KEY` set. CI uses a test-only stub that answers from the changed page.

## Power Automate Desktop and UiPath

The invoice flow also exists as a PAD script and a UiPath project in [rpa-tools](rpa-tools/README.md), with a comparison
of the three approaches. Formats checked against vendor docs and real exported files; selectors checked against the live portal.
**Not run here:** both need Windows and the user's sign-in.

## Run it

```
scripts/init-env.sh                                   # .env with a fresh Invoice Ninja key
docker compose up -d && scripts/wait-ready.sh         # portals, audit DB, Prefect (http://localhost:4200)
uv run --with requests python scripts/seed_portals.py
docker compose --profile bots build bots
scripts/e2e.sh                                        # every flow twice, asserted from the audit DB
docker compose --profile bots up -d                   # serve the schedules (invoices hourly, CRM and cases every 15 min)
```

Audit queries: `docker compose exec audit-db psql -U rpa -d rpa -c "select * from steps order by id desc limit 20"`.

## Cost

Local: free. CI: two GitHub-hosted jobs, about 15 runner-minutes per push. Production: one 4 vCPU / 8 GB VM
(about $30/month) runs the bots and Prefect. The vision fallback costs one Claude request per broken selector,
only when it happens.

## Design docs

- ADRs: [docs/adr](docs/adr): portals and scope, runner and audit, AI fallback, orchestration, PAD and UiPath.
- Diagrams: [docs/diagrams/architecture.drawio](docs/diagrams/architecture.drawio), 9 pages: context, containers,
  deployment, data flow, sequence with failure paths, use cases, modules, ERD, state machines.

## Stack

Python 3.12, Playwright 1.66, Prefect 3.9.8, Postgres 17, psycopg 3, anthropic SDK 2.20 (Claude Opus 5.5, computer use),
Invoice Ninja 5.14.1, EspoCRM 9.3.12, MySQL 8.4, MariaDB 11.4, Docker Compose, GitHub Actions, uv, ruff.
Power Automate Desktop and UiPath Studio flow files.
