# 2. One step runner: retries, screenshots, an audit row per attempt, idempotent items

Date: 2026-12-14. Status: accepted.

## Context
Portal automation fails in small ways: slow pages, re-rendered tables, validation errors. Operators need to see
what the bot did, and a rerun must not repeat finished work.

## Decision
- `Bot.step(name, fn)`: up to 3 attempts, backoff 1 s then 2 s, a screenshot after every attempt,
  one `steps` row per attempt (status ok, retry, failed, fallback or skipped).
- Retry units are whole business actions (open, edit, save one contact) that start from a known page,
  so a retry never depends on where the last attempt stopped.
- `ItemRejected`: the portal refused the data (field marked invalid). Not retried; the item fails at once with the field name.
- Idempotency: `done_items (flow, item_key)` with an insert that ignores duplicates. Item keys are business keys:
  invoice number, hash of the CSV row, case reference. The case flow also searches the CRM before creating.
- "Leave page?" dialogs are accepted, so an aborted edit cannot trap the next item.

## Consequences
- A second run of any flow skips every finished item (asserted in CI from the audit tables).
- Screenshots and audit rows made each real failure in development a one-look diagnosis
  (a list "Download" that opens a page, a phone widget that adds its own country code).
