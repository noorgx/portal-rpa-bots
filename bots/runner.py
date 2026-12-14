"""Step runner: retries with backoff, a screenshot per attempt, an audit row per step, vision fallback for clicks."""
from __future__ import annotations

import re
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, TypeVar

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import Page

from .audit import Audit
from .vision import Vision

T = TypeVar("T")
VIEWPORT = {"width": 1280, "height": 800}


@dataclass(frozen=True)
class Target:
    """A thing to click or fill, with selectors tried in order and a plain description for the vision fallback."""
    name: str
    description: str
    selectors: tuple[str, ...]


class StepFailed(Exception):
    pass


class ItemRejected(StepFailed):
    """The portal refused the data (validation error). Retrying the same input cannot help, so no retry."""


@dataclass
class Bot:
    page: Page
    audit: Audit
    run_id: uuid.UUID
    artifacts: Path
    vision: Vision | None = None
    retries: int = 3
    backoff_s: float = 1.0
    timeout_ms: int = 5000
    sleep: Callable[[float], None] = time.sleep
    counter: int = 0
    stats: dict[str, int] = field(default_factory=lambda: {"steps": 0, "retries": 0, "fallbacks": 0, "failed": 0})

    def _shot(self, name: str) -> str:
        self.counter += 1
        path = self.artifacts / str(self.run_id) / f"{self.counter:03d}-{re.sub(r'[^a-z0-9]+', '-', name.lower())}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            self.page.screenshot(path=str(path))
        except PlaywrightError:
            return ""
        return str(path.relative_to(self.artifacts))

    def step(self, name: str, fn: Callable[[], T], *, item: str | None = None, retries: int | None = None) -> T:
        """Run fn; on failure wait backoff * 2^n and try again. Every attempt is audited with a screenshot."""
        tries = retries if retries is not None else self.retries
        for attempt in range(1, tries + 1):
            started = time.monotonic()
            try:
                result = fn()
                self.stats["steps"] += 1
                self.audit.step(self.run_id, name, "ok", item_key=item, attempt=attempt, screenshot=self._shot(name),
                                duration_ms=int((time.monotonic() - started) * 1000))
                return result
            except (PlaywrightError, StepFailed, AssertionError) as e:
                last = attempt == tries or isinstance(e, ItemRejected)
                self.stats["failed" if last else "retries"] += 1
                self.audit.step(self.run_id, name, "failed" if last else "retry", item_key=item, attempt=attempt,
                                detail=f"{type(e).__name__}: {e}", screenshot=self._shot(f"{name}-error"),
                                duration_ms=int((time.monotonic() - started) * 1000))
                if last:
                    if isinstance(e, ItemRejected):
                        raise
                    raise StepFailed(f"{name} failed after {tries} attempts: {e}") from e
                self.sleep(self.backoff_s * 2 ** (attempt - 1))
        raise AssertionError("unreachable")

    def _first_match(self, target: Target):
        for selector in target.selectors:
            loc = self.page.locator(selector).first
            try:
                loc.wait_for(state="visible", timeout=self.timeout_ms // len(target.selectors))
                return selector, loc
            except PlaywrightError:
                continue
        return None, None

    def click(self, target: Target, *, item: str | None = None) -> str:
        """Click via the first selector that matches; if none does, the vision fallback picks a point."""
        selector, loc = self._first_match(target)
        if loc is not None:
            loc.click(timeout=self.timeout_ms)
            return selector
        if self.vision is None:
            raise StepFailed(f"no selector matched for {target.name} and no vision fallback configured")
        png = self.page.screenshot()
        point = self.vision.locate(png, target.description, VIEWPORT["width"], VIEWPORT["height"])
        if point is None:
            raise StepFailed(f"vision fallback could not find {target.name}")
        self.page.mouse.click(*point)
        self.stats["fallbacks"] += 1
        self.audit.step(self.run_id, f"fallback:{target.name}", "fallback", item_key=item, locator=f"vision@{point}",
                        detail=f"selectors {list(target.selectors)} failed; clicked '{target.description}'",
                        screenshot=self._shot(f"fallback-{target.name}"))
        return f"vision@{point}"

    def fill(self, target: Target, value: str) -> str:
        selector, loc = self._first_match(target)
        if loc is None:
            # Text entry needs a real field: click it by vision, then type into whatever has focus.
            used = self.click(target)
            self.page.keyboard.press("Control+A")
            self.page.keyboard.type(value)
            return used
        loc.fill(value, timeout=self.timeout_ms)
        return selector

    def finish(self, status: str, extra: dict[str, Any] | None = None) -> None:
        self.audit.finish(self.run_id, status, {**self.stats, **(extra or {})})
