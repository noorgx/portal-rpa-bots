"""Runner behavior on local HTML: no portal needed."""
import pytest

from bots.runner import ItemRejected, StepFailed, Target
from bots.vision import StubVision

FORM = """<form onsubmit="event.preventDefault(); document.body.dataset.sent = 'yes'">
  <input id="q" aria-label="Query"><button id="go" type="submit">Send</button></form>"""
SEND = Target("send", "the Send button", ("#go", 'role=button[name="Send"]'))


def test_click_uses_first_matching_selector(bot):
    bot.page.set_content(FORM)
    assert bot.click(SEND) == "#go"
    assert bot.page.evaluate("document.body.dataset.sent") == "yes"


def test_step_retries_then_succeeds_and_audits_each_attempt(bot):
    calls = {"n": 0}

    def flaky():
        calls["n"] += 1
        if calls["n"] < 3:
            raise StepFailed("not yet")
        return "ok"
    bot.page.set_content("<p>x</p>")
    assert bot.step("flaky", flaky) == "ok"
    assert [s["status"] for s in bot.audit.steps] == ["retry", "retry", "ok"]
    assert all(s["screenshot"] for s in bot.audit.steps)
    assert bot.stats["retries"] == 2


def test_backoff_doubles(bot):
    waits = []
    bot.sleep = waits.append
    bot.page.set_content("<p>x</p>")
    with pytest.raises(StepFailed):
        bot.step("always", lambda: (_ for _ in ()).throw(StepFailed("no")))
    assert waits == [1.0, 2.0]


def test_rejected_data_is_not_retried(bot):
    bot.page.set_content("<p>x</p>")
    with pytest.raises(ItemRejected):
        bot.step("save", lambda: (_ for _ in ()).throw(ItemRejected("phone invalid")))
    assert [s["status"] for s in bot.audit.steps] == ["failed"]


def test_drifted_button_without_vision_fails_clearly(bot):
    bot.page.set_content(FORM.replace('id="go" type="submit">Send', 'data-x="1" type="submit">Submit request'))
    with pytest.raises(StepFailed, match="no vision fallback"):
        bot.click(SEND)


def test_drifted_button_is_clicked_by_vision_fallback_and_audited(bot):
    bot.page.set_content(FORM.replace('id="go" type="submit">Send', 'data-x="1" type="submit">Submit request'))

    def where(description):  # TEST ONLY: stands in for the model, answers from the new DOM
        box = bot.page.locator("[data-x]").bounding_box()
        return int(box["x"] + box["width"] / 2), int(box["y"] + box["height"] / 2)
    bot.vision = StubVision(where)
    used = bot.click(SEND)
    assert used.startswith("vision@")
    assert bot.page.evaluate("document.body.dataset.sent") == "yes"
    fb = [s for s in bot.audit.steps if s["status"] == "fallback"]
    assert len(fb) == 1 and "the Send button" in fb[0]["detail"]
    assert bot.stats["fallbacks"] == 1


def test_vision_that_finds_nothing_fails_the_step(bot):
    bot.page.set_content("<p>no buttons here</p>")
    bot.vision = StubVision(lambda d: None)
    with pytest.raises(StepFailed, match="could not find"):
        bot.click(SEND)
