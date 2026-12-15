"""EspoCRM login and helpers shared by the CRM flows."""
from __future__ import annotations

import os

from bots.runner import Bot, Target

URL = os.environ.get("ESPO_URL", "http://espo.test")
USER = os.environ.get("ESPO_USER", "admin")
PASSWORD = os.environ.get("ESPO_ADMIN_PASSWORD", "Espo-local-only1")

USERNAME = Target("username", "the Username input", ('role=textbox[name="Username"]', "#field-userName"))
PASS = Target("password", "the Password input", ('role=textbox[name="Password"]', "#field-password"))
LOGIN = Target("login", "the Log in button", ('role=button[name="Log in"]', "#btn-login"))
SAVE = Target("save", "the Save button at the top of the form", ('role=button[name="Save"]', 'button[data-action="save"]'))
EDIT = Target("edit", "the Edit button at the top of the record", ('role=button[name="Edit"]', 'button[data-action="edit"]'))


def login(bot: Bot) -> None:
    bot.step("open crm", lambda: bot.page.goto(URL, wait_until="domcontentloaded"))
    bot.step("type username", lambda: bot.fill(USERNAME, USER))
    bot.step("type password", lambda: bot.fill(PASS, PASSWORD))
    bot.step("submit login", lambda: bot.click(LOGIN))
    bot.step("reach home", lambda: bot.page.locator("input.global-search-input").wait_for(timeout=15000))


def choose(bot: Bot, name: str, label: str) -> None:
    """EspoCRM enum fields are a custom dropdown over a hidden select: type the label, press Enter, check the value."""
    box = bot.page.locator(f'.field[data-name="{name}"] input[type=text]').first
    box.click()
    box.fill(label)
    box.press("Enter")
    value = bot.page.locator(f'.field[data-name="{name}"] select').first.input_value()
    if value != label:
        raise AssertionError(f"{name}: wanted {label!r}, field has {value!r}")


def saved_or_rejected(bot: Bot, item: str) -> None:
    """After Save: the record view comes back, or the form marks fields invalid (then the data is rejected)."""
    from bots.runner import ItemRejected
    done = bot.page.locator('button[data-action="edit"]:visible, .field.has-error')
    done.first.wait_for(timeout=10000)
    bad = bot.page.locator(".field.has-error")
    if bad.count():
        names = [bad.nth(i).get_attribute("data-name") for i in range(bad.count())]
        raise ItemRejected(f"{item}: portal rejected fields {names}")


def field(name: str) -> str:
    """Edit-mode input of an EspoCRM field, located by its data-name container."""
    return f'.field[data-name="{name}"] input, .field[data-name="{name}"] textarea, .field[data-name="{name}"] select'
