"""ClaudeComputerUse request/response handling against a fake client (no network, no cost)."""
from types import SimpleNamespace as NS

from bots.vision import MODEL, ClaudeComputerUse


class Block(NS):
    def model_dump(self, exclude_none=True):
        return {k: v for k, v in vars(self).items() if v is not None}


def tool(name, id_="tu_1", **inp):
    return Block(type="tool_use", id=id_, name=name, input=inp, toolset_name="computer")


class FakeClient:
    def __init__(self, *responses):
        self.responses = list(responses)
        self.requests = []
        self.beta = NS(messages=NS(create=self._create))

    def _create(self, **kw):
        self.requests.append(kw)
        return self.responses.pop(0)


def reply(*content, stop="tool_use"):
    return NS(content=list(content), stop_reason=stop)


PNG = b"\x89PNG fake"


def test_request_shape_uses_computer_toolset_on_opus():
    client = FakeClient(reply(tool("left_click", coordinate=[640, 410])))
    assert ClaudeComputerUse(client).locate(PNG, "the Login button", 1280, 800) == (640, 410)
    req = client.requests[0]
    assert req["model"] == MODEL == "claude-opus-5-5"
    assert req["tools"] == [{"type": "computer_toolset_20260801"}]  # no name, no display size
    assert req["fallbacks"] == "default" and "server-side-fallback-2026-07-01" in req["betas"]
    assert "thinking" not in req  # cannot be disabled on Opus 5.5; effort is the control
    content = req["messages"][0]["content"]
    assert content[1]["type"] == "image" and "the Login button" in content[0]["text"]


def test_screenshot_request_is_answered_with_image_and_toolset_name():
    client = FakeClient(reply(tool("screenshot", id_="tu_s")), reply(tool("left_click", id_="tu_c", coordinate=[10, 20])))
    assert ClaudeComputerUse(client).locate(PNG, "x", 1280, 800) == (10, 20)
    result = client.requests[1]["messages"][-1]["content"][0]
    assert result["type"] == "tool_result" and result["tool_use_id"] == "tu_s"
    assert result["toolset_name"] == "computer" and result["content"][0]["type"] == "image"


def test_other_actions_are_refused_with_an_error_result():
    client = FakeClient(reply(tool("type", id_="tu_t", text="hello")), reply(Block(type="text", text="NOT_FOUND"), stop="end_turn"))
    assert ClaudeComputerUse(client).locate(PNG, "x", 1280, 800) is None
    result = client.requests[1]["messages"][-1]["content"][0]
    assert result["is_error"] is True and result["toolset_name"] == "computer"


def test_refusal_returns_none():
    client = FakeClient(reply(Block(type="text", text=""), stop="refusal"))
    assert ClaudeComputerUse(client).locate(PNG, "x", 1280, 800) is None


def test_coordinates_are_clamped_to_the_viewport():
    client = FakeClient(reply(tool("left_click", coordinate=[5000, -3])))
    assert ClaudeComputerUse(client).locate(PNG, "x", 1280, 800) == (1279, 0)


def test_gives_up_after_three_turns():
    client = FakeClient(*[reply(tool("screenshot", id_=f"s{i}")) for i in range(3)])
    assert ClaudeComputerUse(client).locate(PNG, "x", 1280, 800) is None
    assert len(client.requests) == 3
