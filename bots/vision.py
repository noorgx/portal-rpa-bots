"""AI vision fallback: when every selector for a target fails, ask a vision model where to click.

ClaudeComputerUse uses the computer toolset (computer_toolset_20260801) on Claude Opus 5.5: one screenshot,
one requested left_click, nothing else is executed. StubVision is for tests only and is labeled as such.
"""
from __future__ import annotations

import base64
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Protocol

MODEL = "claude-opus-5-5"
MAX_TURNS = 3
PROMPT = (
    "You are helping a browser automation bot whose selector stopped matching after a page change.\n"
    "The screenshot shows the current page ({width}x{height} pixels). Click once on: {description}.\n"
    "Use only one left_click at that element's center. Do not type, scroll or click anything else. "
    "If the element is not visible, do not click and say NOT_FOUND."
)


class Vision(Protocol):
    def locate(self, screenshot_png: bytes, description: str, width: int, height: int) -> tuple[int, int] | None: ...


def _image_block(png: bytes) -> dict[str, Any]:
    return {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": base64.b64encode(png).decode()}}


@dataclass
class ClaudeComputerUse:
    """Returns the click point Claude chooses, in screenshot pixels. Viewport 1280x800 fits the model's
    image limits (1,334 visual tokens), so no resize happens and coordinates map 1:1 to the page."""
    client: Any  # anthropic.Anthropic

    def locate(self, screenshot_png, description, width, height):
        messages: list[dict[str, Any]] = [{"role": "user", "content": [
            {"type": "text", "text": PROMPT.format(description=description, width=width, height=height)},
            _image_block(screenshot_png)]}]
        for _ in range(MAX_TURNS):
            response = self.client.beta.messages.create(
                model=MODEL,
                max_tokens=4096,
                tools=[{"type": "computer_toolset_20260801"}],
                output_config={"effort": "low"},
                messages=messages,
                # Opus 5.5 can decline (stop_reason "refusal"); route those to another model server-side.
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
            )
            if response.stop_reason == "refusal":
                return None
            calls = [b for b in response.content if b.type == "tool_use"]
            if not calls:
                return None  # answered in text, e.g. NOT_FOUND
            results = []
            for call in calls:
                if call.name == "left_click" and "coordinate" in call.input:
                    x, y = call.input["coordinate"]
                    return int(min(max(x, 0), width - 1)), int(min(max(y, 0), height - 1))
                if call.name == "screenshot":
                    results.append({"type": "tool_result", "tool_use_id": call.id, "toolset_name": "computer",
                                    "content": [_image_block(screenshot_png)]})
                else:
                    results.append({"type": "tool_result", "tool_use_id": call.id, "toolset_name": "computer",
                                    "is_error": True, "content": "Not allowed: only one left_click is permitted."})
            messages += [{"role": "assistant", "content": [b.model_dump(exclude_none=True) for b in response.content]},
                         {"role": "user", "content": results}]
        return None


@dataclass
class StubVision:
    """TEST ONLY. Stands in for the model with a function that returns a point, e.g. from the new DOM."""
    finder: Callable[[str], tuple[int, int] | None]
    calls: int = 0

    def locate(self, screenshot_png, description, width, height):
        self.calls += 1
        return self.finder(description)


def from_env() -> Vision | None:
    """The live fallback only when ANTHROPIC_API_KEY is set (it is billed)."""
    import os
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return None
    import anthropic
    return ClaudeComputerUse(anthropic.Anthropic())
