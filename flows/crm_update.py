"""Flow 2: apply a spreadsheet of contact changes (phone, description) in EspoCRM through the UI, then read them back."""
from __future__ import annotations

import csv
import hashlib
import os
import re
from pathlib import Path

from prefect import flow, get_run_logger

from bots.runner import Bot, StepFailed
from bots.session import bot_run

from .espo_common import EDIT, SAVE, URL, login, saved_or_rejected

FLOW = "crm_update"
INPUT = Path(os.environ.get("CRM_UPDATES", Path(__file__).resolve().parent.parent / "data" / "crm_updates.csv"))


def row_key(row: dict) -> str:
    # The same change applied twice is one item; a new value for the same contact is a new item.
    return hashlib.sha256(f"{row['email']}|{row['phone']}|{row['description']}".encode()).hexdigest()[:16]


def national(phone: str) -> str:
    """The phone widget shows the country code (+1) in front of the input; type only the national part."""
    return re.sub(r"^\+1[\s-]*", "", phone.strip())


def update(bot: Bot, row: dict) -> dict:
    key = row["email"]

    def apply():
        # One retried unit: every attempt starts from a fresh search, whatever state the last one left.
        bot.page.goto(f"{URL}/#Contact", wait_until="domcontentloaded")
        bot.page.reload(wait_until="domcontentloaded")
        search = bot.page.locator('input[data-name="textFilter"]')
        search.fill(row["email"], timeout=15000)
        search.press("Enter")
        links = bot.page.locator("td[data-name='name'] a.link")
        links.first.wait_for(timeout=10000)
        bot.page.wait_for_timeout(500)
        if links.count() != 1:
            raise StepFailed(f"{key}: expected exactly one contact, found {links.count()}")
        links.first.click()
        bot.click(EDIT, item=key)
        bot.page.locator('.field[data-name="phoneNumber"] input.phone-number').first.fill(national(row["phone"]))
        bot.page.locator('.field[data-name="description"] textarea').first.fill(row["description"])
        bot.click(SAVE, item=key)
        saved_or_rejected(bot, key)
    bot.step(f"update {key}", apply, item=key)

    def verify():
        # The form stores and shows numbers in its own format; compare the digits.
        digits = lambda v: re.sub(r"\D", "", v)
        phone = bot.page.locator('.field[data-name="phoneNumber"]').first.inner_text().strip()
        note = bot.page.locator('.field[data-name="description"]').first.inner_text().strip()
        if digits(national(row["phone"])) not in digits(phone) or note != row["description"]:
            raise StepFailed(f"{key}: read back phone={phone!r} description={note!r}")
        return {"phone": phone, "description": note}
    return bot.step(f"verify {key}", verify, item=key)


@flow(name="crm-update")
def crm_update_flow(drift: dict | None = None) -> dict:
    log = get_run_logger()
    rows = list(csv.DictReader(INPUT.open()))
    with bot_run(FLOW, drift=drift) as bot:
        login(bot)
        done, skipped, failed = [], [], []
        for row in rows:
            key = row_key(row)
            if bot.audit.is_done(FLOW, key):
                skipped.append(row["email"])
                continue
            try:
                bot.audit.mark_done(FLOW, key, bot.run_id, update(bot, row))
                done.append(row["email"])
            except StepFailed as e:
                failed.append(row["email"])
                log.warning(str(e))
        bot.finish("failed" if failed and not done else "partial" if failed else "succeeded",
                   {"updated": len(done), "skipped": len(skipped), "failed_items": len(failed)})
        return {"updated": done, "skipped": skipped, "failed": failed, "fallbacks": bot.stats["fallbacks"]}


if __name__ == "__main__":
    print(crm_update_flow())
