# 5. Power Automate Desktop and UiPath versions as committed flow files

Date: 2026-12-14. Status: accepted.

## Context
Clients ask for PAD or UiPath. Both need Windows and the user's sign-in; neither runs in a Linux CI container.

## Decision
- The invoice flow is also written as a PAD script (`rpa-tools/power-automate-desktop/invoices.robin`, pasted into
  the designer) and a UiPath project (`rpa-tools/uipath-invoices`, classic browser activities, web selectors).
- Formats checked against Microsoft and UiPath documentation and real exported files; selectors checked against the
  live portal; UiPath package versions pinned to the current official feed releases.
- Marked "not run here" until opened with the user's accounts.

## Consequences
- The README compares the three on retries, idempotency, CI and licensing, which is the real choice a client makes.
