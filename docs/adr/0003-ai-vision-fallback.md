# 3. AI vision fallback: Claude computer use, one click, only when every selector fails

Date: 2026-12-14. Status: accepted.

## Context
Portals change their markup. Selector lists cover renames we expect; they do not cover a redesigned button.

## Decision
- Each target has ordered selectors and a plain description ("the blue Login button under the password field").
- When all selectors miss, `ClaudeComputerUse` sends one 1280x800 screenshot (1,334 visual tokens, within limits,
  so coordinates map 1:1) to Claude Opus 5.5 with the computer toolset (`computer_toolset_20260801`).
- Only one `left_click` is executed. A `screenshot` request is answered; any other action gets an error result.
  At most 3 turns. A refusal or no click returns nothing and the step fails normally.
- Server-side fallbacks are on for refusals; the bot clamps coordinates to the viewport.
- Every fallback writes a `fallback` audit row with the point clicked, so changed pages show up in reports.
- The live fallback runs only with `ANTHROPIC_API_KEY` set (billed). CI uses `StubVision`, which answers from the
  drifted DOM and is labeled test-only. The request shape is tested against a fake client.

## Consequences
- The page-drift test proves the plumbing on the real portal; a live-model run needs the key and a yes for the cost.
- Selectors stay the primary path: the fallback buys time to fix them, it does not replace them.
