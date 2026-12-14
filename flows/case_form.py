"""Flow 3: submit queued support requests as Cases through the EspoCRM create form; never create one twice."""
from __future__ import annotations

import json
import os
from pathlib import Path

from prefect import flow, get_run_logger

from bots.runner import Bot, StepFailed
from bots.session import bot_run

from .espo_common import SAVE, URL, choose, field, login

FLOW = "case_form"
INPUT = Path(os.environ.get("CASE_QUEUE", Path(__file__).resolve().parent.parent / "data" / "cases.json"))


def exists_in_crm(bot: Bot, ref: str) -> bool:
    """Second guard after the audit table: a case whose name starts with the ref is already there."""
    bot.page.goto(f"{URL}/#Case", wait_until="domcontentloaded")
    search = bot.page.locator('input[data-name="textFilter"]')
    search.wait_for(timeout=10000)
    search.fill(f"[{ref}]")
    search.press("Enter")
    bot.page.wait_for_timeout(800)
    return bot.page.locator("td[data-name='name'] a", has_text=f"[{ref}]").count() > 0


def submit(bot: Bot, case: dict) -> dict:
    ref = case["ref"]
    if bot.step(f"check {ref}", lambda: exists_in_crm(bot, ref), item=ref):
        return {"ref": ref, "created": False, "note": "found in CRM"}

    def fill_and_save():
        bot.page.goto(f"{URL}/#Case/create", wait_until="domcontentloaded")
        name = bot.page.locator(field("name")).first
        name.wait_for(timeout=10000)
        name.fill(f"[{ref}] {case['subject']}")
        choose(bot, "priority", case["priority"])
        bot.page.locator(field("description")).first.fill(case["description"])
        bot.click(SAVE, item=ref)
        bot.page.wait_for_url("**/#Case/view/**", timeout=15000)
        return bot.page.url.rsplit("/", 1)[-1]
    case_id = bot.step(f"submit {ref}", fill_and_save, item=ref)
    if not case_id:
        raise StepFailed(f"{ref}: no case id after save")
    return {"ref": ref, "created": True, "case_id": case_id}


@flow(name="case-form")
def case_form_flow(drift: dict | None = None) -> dict:
    log = get_run_logger()
    cases = json.loads(INPUT.read_text())
    with bot_run(FLOW, drift=drift) as bot:
        login(bot)
        created, skipped, failed = [], [], []
        for case in cases:
            if bot.audit.is_done(FLOW, case["ref"]):
                skipped.append(case["ref"])
                continue
            try:
                result = submit(bot, case)
                bot.audit.mark_done(FLOW, case["ref"], bot.run_id, result)
                (created if result["created"] else skipped).append(case["ref"])
            except StepFailed as e:
                failed.append(case["ref"])
                log.warning(str(e))
        bot.finish("failed" if failed and not created else "partial" if failed else "succeeded",
                   {"created": len(created), "skipped": len(skipped), "failed_items": len(failed)})
        return {"created": created, "skipped": skipped, "failed": failed, "fallbacks": bot.stats["fallbacks"]}


if __name__ == "__main__":
    print(case_form_flow())
