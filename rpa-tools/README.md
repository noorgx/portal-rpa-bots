# The invoice flow in Power Automate Desktop and UiPath

Same job as `flows/invoices.py`: log in to the Invoice Ninja client portal, select the invoices, download the PDFs.

| Tool | File | How to open |
|---|---|---|
| Power Automate Desktop | `power-automate-desktop/invoices.robin` | New desktop flow, click in the designer, Ctrl+V |
| UiPath Studio | `uipath-invoices/` (`project.json`, `Main.xaml`) | Open project; set `in_PortalUrl`, `in_Email`, `in_Password` |

Status: written against the documented action and activity formats and checked against real exported files;
**not run in this repo** (both need Windows and the user's Microsoft / UiPath sign-in). Selectors match the live portal
(`#email`, `#password`, `#loginBtn`, checked in the browser).

Compared with the Python bot:

| | Python + Playwright | PAD | UiPath |
|---|---|---|---|
| Runs in CI / Linux container | yes | no (Windows) | no (Windows, Robot) |
| Retries per step, audit rows, screenshots | built in (`bots/runner.py`) | per action "On error" settings | Retry Scope, logs in Orchestrator |
| Skip already-downloaded invoices | yes (`done_items`) | needs a list or Excel lookup | needs a queue or data table |
| Vision fallback when a selector breaks | Claude computer use | AI-based selectors (Copilot) | UiPath semantic / AI targeting |
| License | open source | included with Windows 11; cloud features need a Microsoft account | Community edition free; Orchestrator needs an account |
