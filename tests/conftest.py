import pytest
from playwright.sync_api import sync_playwright

from bots.audit import MemoryAudit
from bots.runner import VIEWPORT, Bot


@pytest.fixture
def page():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        pg = browser.new_page(viewport=VIEWPORT)
        yield pg
        browser.close()


@pytest.fixture
def bot(page, tmp_path):
    audit = MemoryAudit()
    run_id = audit.start_run("test")
    return Bot(page=page, audit=audit, run_id=run_id, artifacts=tmp_path, timeout_ms=1500, sleep=lambda s: None)
