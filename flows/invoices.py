"""Flow 1: log in to the Invoice Ninja client portal and download every invoice PDF not downloaded yet."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path

from prefect import flow, get_run_logger

from bots.runner import Bot, StepFailed, Target
from bots.session import ARTIFACTS, bot_run

FLOW = "invoices"
URL = os.environ.get("NINJA_URL", "http://ninja.test:8012")
EMAIL = os.environ.get("PORTAL_EMAIL", "portal@acme.example.test")
PASSWORD = os.environ.get("PORTAL_PASSWORD", "Portal-local-only1")

EMAIL_FIELD = Target("email", "the Email address input", ('role=textbox[name="Email address"]', 'input[name="email"]'))
PASSWORD_FIELD = Target("password", "the Password input", ('role=textbox[name="Password"]', 'input[name="password"]'))
LOGIN = Target("login", "the blue Login button under the password field", ('#loginBtn', 'role=button[name="Login"]'))
DOWNLOAD = Target("download", "the Download button above the invoice table", ('role=button[name="Download"]',))


def login(bot: Bot) -> None:
    bot.step("open portal", lambda: bot.page.goto(f"{URL}/client/login", wait_until="domcontentloaded"))
    bot.step("type email", lambda: bot.fill(EMAIL_FIELD, EMAIL))
    bot.step("type password", lambda: bot.fill(PASSWORD_FIELD, PASSWORD))
    bot.step("submit login", lambda: bot.click(LOGIN))

    def landed():
        bot.page.wait_for_url("**/client/invoices**", timeout=10000)
    bot.step("reach invoice list", landed)


def invoice_numbers(bot: Bot) -> list[str]:
    def read():
        bot.page.locator("table tbody tr").first.wait_for(timeout=10000)
        rows = bot.page.locator("table tbody tr")
        return [rows.nth(i).locator("td").nth(1).inner_text().strip() for i in range(rows.count())]
    return bot.step("read invoice table", read)


def download(bot: Bot, number: str, out_dir: Path) -> dict:
    """The list's Download opens a 'View Invoice' page for the selected rows; its own Download sends the file.
    Every attempt starts from the list, so a retry never depends on where the last attempt stopped."""
    def fetch():
        bot.page.goto(f"{URL}/client/invoices", wait_until="domcontentloaded")
        row = bot.page.locator("table tbody tr", has=bot.page.locator("td", has_text=number))
        row.locator("input[type=checkbox]").check(timeout=10000)
        bot.click(DOWNLOAD, item=number)
        bot.page.get_by_text("View Invoice").first.wait_for(timeout=15000)
        with bot.page.expect_download(timeout=90000) as info:
            bot.click(DOWNLOAD, item=number)
        target = out_dir / f"invoice-{number}.pdf"
        info.value.save_as(target)
        data = target.read_bytes()
        if not data.startswith(b"%PDF"):
            raise StepFailed(f"invoice {number}: download is not a PDF ({data[:8]!r})")
        return {"file": target.name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
    return bot.step(f"download {number}", fetch, item=number)


@flow(name="portal-invoices", retries=1, retry_delay_seconds=30)
def invoices_flow(drift: dict | None = None) -> dict:
    log = get_run_logger()
    out_dir = ARTIFACTS / "invoices"
    out_dir.mkdir(parents=True, exist_ok=True)
    with bot_run(FLOW, drift=drift) as bot:
        login(bot)
        numbers = invoice_numbers(bot)
        downloaded, skipped, failed = [], [], []
        for number in numbers:
            if bot.audit.is_done(FLOW, number):
                skipped.append(number)
                bot.audit.step(bot.run_id, f"download {number}", "skipped", item_key=number, detail="already downloaded")
                continue
            try:
                result = download(bot, number, out_dir)
                bot.audit.mark_done(FLOW, number, bot.run_id, result)
                downloaded.append(number)
            except StepFailed as e:
                failed.append(number)
                log.warning(str(e))
        status = "failed" if failed and not downloaded else "partial" if failed else "succeeded"
        bot.finish(status, {"downloaded": len(downloaded), "skipped": len(skipped), "failed_items": len(failed)})
        log.info(f"invoices: {len(downloaded)} downloaded, {len(skipped)} skipped, {len(failed)} failed")
        return {"downloaded": downloaded, "skipped": skipped, "failed": failed, "fallbacks": bot.stats["fallbacks"]}


if __name__ == "__main__":
    print(invoices_flow())
