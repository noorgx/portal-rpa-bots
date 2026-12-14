"""Browser session and run lifecycle shared by all flows."""
from __future__ import annotations

import json
import os
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from playwright.sync_api import sync_playwright

from .audit import Audit, PgAudit
from .runner import VIEWPORT, Bot
from .vision import Vision, from_env

ARTIFACTS = Path(os.environ.get("ARTIFACTS_DIR", Path(__file__).resolve().parent.parent / "artifacts"))

# Page drift for demos and tests: after load, rename the targeted control so every listed selector misses.
DRIFT_JS = """
(spec) => {
  const apply = () => document.querySelectorAll(spec.css).forEach(el => {
    if (el.dataset.drifted) return;
    el.dataset.drifted = '1';
    el.textContent = spec.text; el.removeAttribute('id'); el.removeAttribute('name');
    for (const a of ['data-action', 'data-name', 'aria-label', 'type']) el.removeAttribute(a);
    el.setAttribute('data-test', 'drifted');
  });
  apply(); new MutationObserver(apply).observe(document.documentElement, {subtree: true, childList: true});
}
"""


@contextmanager
def bot_run(flow: str, *, audit: Audit | None = None, vision: Vision | None = None, drift: dict | None = None,
            headless: bool = True) -> Iterator[Bot]:
    audit = audit or PgAudit(os.environ.get("AUDIT_DSN", "postgresql://rpa:rpa-local-only@localhost:5433/rpa"))
    run_id = audit.start_run(flow)
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        context = browser.new_context(viewport=VIEWPORT, accept_downloads=True, locale="en-US")
        page = context.new_page()
        # "Leave page with unsaved changes?" after a failed attempt must not trap the next one.
        page.on("dialog", lambda dialog: dialog.accept())
        if drift:
            page.add_init_script(f"window.addEventListener('DOMContentLoaded', () => ({DRIFT_JS})({json.dumps(drift)}))")
        bot = Bot(page=page, audit=audit, run_id=run_id, artifacts=ARTIFACTS, vision=vision if vision is not None else from_env())
        try:
            yield bot
        except Exception:
            bot.finish("failed")
            raise
        finally:
            context.close()
            browser.close()
