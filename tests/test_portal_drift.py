"""Page drift on the real Invoice Ninja portal: the login button is renamed after load, every selector misses,
the fallback clicks it, the flow still logs in. StubVision in CI; the live model with ANTHROPIC_API_KEY."""
import os

import pytest

from bots.audit import MemoryAudit
from bots.session import bot_run
from bots.vision import StubVision, from_env
from flows import invoices

pytestmark = pytest.mark.portal
DRIFT = {"css": "#loginBtn", "text": "Sign in now"}


def _login_with(vision_factory):
    audit = MemoryAudit()
    with bot_run("drift-test", audit=audit, drift=DRIFT, vision=None) as bot:
        bot.vision = vision_factory(bot)
        invoices.login(bot)
        numbers = invoices.invoice_numbers(bot)
    return audit, bot, numbers


def test_login_survives_drift_with_stub_vision():
    def factory(bot):
        def where(description):  # TEST ONLY: answers from the drifted DOM
            box = bot.page.locator('[data-test="drifted"]').bounding_box()
            return int(box["x"] + box["width"] / 2), int(box["y"] + box["height"] / 2)
        return StubVision(where)
    audit, bot, numbers = _login_with(factory)
    assert len(numbers) >= 6
    assert bot.stats["fallbacks"] == 1
    assert any(s["status"] == "fallback" and s["name"] == "fallback:login" for s in audit.steps)


@pytest.mark.live_ai
@pytest.mark.skipif(not os.environ.get("ANTHROPIC_API_KEY"), reason="live AI fallback is billed; set ANTHROPIC_API_KEY")
def test_login_survives_drift_with_claude_computer_use():
    _audit, bot, numbers = _login_with(lambda bot: from_env())
    assert len(numbers) >= 6 and bot.stats["fallbacks"] == 1
