# Portal RPA Bots: browser automation for portals with no API

Showcase project (not client work). Bots work web portals through the browser, because the portals offer no usable API.

- **Flows:** download invoices, update CRM records, submit forms.
- **Reliability:** retries, a screenshot per step, an audit log, idempotent reruns.
- **Page drift:** an AI vision fallback when a page changes.
- **Targets:** self-hosted open-source portals (Invoice Ninja, EspoCRM).

![Prefect runs](docs/screenshots/01-prefect-runs.png)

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

## What testing found

The audit trail caught these during development; each was fixed from one screenshot:

1. **The portal's list "Download" opens a second page** instead of a file.
2. **The CRM phone widget adds its own `+1`.**
3. **7-digit test numbers fail the CRM's phone validation.**

## How it works

Stack: Python 3.12, Playwright 1.66, Prefect 3.9.8, Postgres 17, psycopg 3, anthropic SDK 2.20 (Claude Opus 5.5, computer use), Invoice Ninja 5.14.1, EspoCRM 9.3.12, MySQL 8.4, MariaDB 11.4, Docker Compose, GitHub Actions, uv, ruff. Power Automate Desktop and UiPath Studio flow files.

How a step works:

- `Bot.step`: 3 attempts, backoff 1 s then 2 s, a screenshot after every attempt, one audit row per attempt.
- A retry is a whole business action (open, edit, save one contact) from a known page, never a half-finished form.
- `ItemRejected`: the portal marked a field invalid. No retry; the item fails at once with the field names.
- `done_items (flow, item_key)`: invoice number, CSV row hash, case reference. Reruns skip finished items;
  the case flow also searches the CRM before creating.

AI vision fallback ([ADR 3](docs/adr/0003-ai-vision-fallback.md))

- Each target has ordered selectors and a plain description, for example "the blue Login button under the password field".
- When every selector misses: one 1280x800 screenshot to Claude Opus 5.5 with the computer toolset
  (`computer_toolset_20260801`). Only one `left_click` is executed; any other action is refused. At most 3 turns.
- Every fallback writes an audit row with the point clicked, so changed pages show up in reports before they break flows.
- Billed, so it runs only with `ANTHROPIC_API_KEY` set. CI uses a test-only stub that answers from the changed page.

Power Automate Desktop and UiPath:

The invoice flow also exists as a PAD script and a UiPath project in [rpa-tools](rpa-tools/README.md), with a comparison
of the three approaches. Formats checked against vendor docs and real exported files; selectors checked against the live portal.
**Not run here:** both need Windows and the user's sign-in.

## Screenshots

Local stack after `scripts/e2e.sh` (every flow twice).

<!-- gallery:screenshots:start -->
7 screenshots from local runs (showcase, not client data).

<table>
<tr><td width="50%" valign="top"><a href="docs/screenshots/01-prefect-runs.png"><img src="docs/screenshots/01-prefect-runs.png" alt="Prefect: each flow run twice, all completed"></a><br><sub>Prefect: each flow run twice, all completed</sub></td><td width="50%" valign="top"><a href="docs/screenshots/02-prefect-run-invoices.png"><img src="docs/screenshots/02-prefect-run-invoices.png" alt="Invoices run 1: 6 downloaded, 0 skipped, 0 failed"></a><br><sub>Invoices run 1: 6 downloaded, 0 skipped, 0 failed</sub></td></tr>
<tr><td width="50%" valign="top"><a href="docs/screenshots/03-invoice-ninja-portal.png"><img src="docs/screenshots/03-invoice-ninja-portal.png" alt="Invoice Ninja client portal the bot works through (6 invoices)"></a><br><sub>Invoice Ninja client portal the bot works through (6 invoices)</sub></td><td width="50%" valign="top"><a href="docs/screenshots/04-crm-contacts.png"><img src="docs/screenshots/04-crm-contacts.png" alt="EspoCRM after crm_update: the 10 contacts in the CSV have new numbers, the others are untouched"></a><br><sub>EspoCRM after crm_update: the 10 contacts in the CSV have new numbers, the others are untouched</sub></td></tr>
<tr><td width="50%" valign="top"><a href="docs/screenshots/05-crm-contact-updated.png"><img src="docs/screenshots/05-crm-contact-updated.png" alt="One updated contact: phone and description written by the bot"></a><br><sub>One updated contact: phone and description written by the bot</sub></td><td width="50%" valign="top"><a href="docs/screenshots/06-bot-steps-invoices.png"><img src="docs/screenshots/06-bot-steps-invoices.png" alt="The bot's own step screenshots, one per audited step"></a><br><sub>The bot's own step screenshots, one per audited step</sub></td></tr>
<tr><td width="50%" valign="top"><a href="docs/screenshots/07-bot-steps-drift.png"><img src="docs/screenshots/07-bot-steps-drift.png" alt="Page drift test: selectors miss, step 004 is the fallback click (test stub standing in for the vision model, as in CI)"></a><br><sub>Page drift test: selectors miss, step 004 is the fallback click (test stub standing in for the vision model, as in CI)</sub></td></tr>
</table>
<!-- gallery:screenshots:end -->

## Architecture

<!-- gallery:architecture:start -->
Nine draw.io diagrams; source in `docs/diagrams/architecture.drawio`. Click for full size.

<table>
<tr><td width="33%" valign="top"><a href="docs/diagrams/1-context.png"><img src="docs/diagrams/1-context.png" alt="1. System context"></a><br><sub>1. System context</sub></td><td width="33%" valign="top"><a href="docs/diagrams/2-containers.png"><img src="docs/diagrams/2-containers.png" alt="2. Containers"></a><br><sub>2. Containers</sub></td><td width="33%" valign="top"><a href="docs/diagrams/3-deployment.png"><img src="docs/diagrams/3-deployment.png" alt="3. Deployment"></a><br><sub>3. Deployment</sub></td></tr>
<tr><td width="33%" valign="top"><a href="docs/diagrams/4-data-flow.png"><img src="docs/diagrams/4-data-flow.png" alt="4. Data flow"></a><br><sub>4. Data flow</sub></td><td width="33%" valign="top"><a href="docs/diagrams/5-sequence.png"><img src="docs/diagrams/5-sequence.png" alt="5. Sequence"></a><br><sub>5. Sequence</sub></td><td width="33%" valign="top"><a href="docs/diagrams/6-use-cases.png"><img src="docs/diagrams/6-use-cases.png" alt="6. Use cases"></a><br><sub>6. Use cases</sub></td></tr>
<tr><td width="33%" valign="top"><a href="docs/diagrams/7-modules.png"><img src="docs/diagrams/7-modules.png" alt="7. Modules"></a><br><sub>7. Modules</sub></td><td width="33%" valign="top"><a href="docs/diagrams/8-data-model.png"><img src="docs/diagrams/8-data-model.png" alt="8. ERD"></a><br><sub>8. ERD</sub></td><td width="33%" valign="top"><a href="docs/diagrams/9-state-machines.png"><img src="docs/diagrams/9-state-machines.png" alt="9. State machines"></a><br><sub>9. State machines</sub></td></tr>
</table>
<!-- gallery:architecture:end -->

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

## Cloud version

No cloud deployment. Local: free. CI: two GitHub-hosted jobs, about 15 runner-minutes per push. Production: one 4 vCPU / 8 GB VM
(about $30/month) runs the bots and Prefect. The vision fallback costs one Claude request per broken selector,
only when it happens.

## Decisions

<!-- gallery:decisions:start -->
- [1. Target portals: self-hosted open-source apps, worked through the UI only](docs/adr/0001-portals-and-scope.md)
- [2. One step runner: retries, screenshots, an audit row per attempt, idempotent items](docs/adr/0002-bot-runner-and-audit.md)
- [3. AI vision fallback: Claude computer use, one click, only when every selector fails](docs/adr/0003-ai-vision-fallback.md)
- [4. Orchestration with Prefect 3; audit data in Postgres](docs/adr/0004-orchestration.md)
- [5. Power Automate Desktop and UiPath versions as committed flow files](docs/adr/0005-pad-and-uipath.md)
<!-- gallery:decisions:end -->

## Limits

- Power Automate Desktop and UiPath flows are not run here: both need Windows and the user's sign-in.
- The live-model vision test runs only with `ANTHROPIC_API_KEY` set; CI uses a test-only stub.
