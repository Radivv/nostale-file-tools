"""The assistant without a window and without the internet."""
import io
import urllib.error

import pytest

from nostale_tools import assistant


def test_a_failed_exchange_leaves_nothing():
    def bad(key, body):
        raise assistant.Trouble("no")
    t = assistant.Talk("k", "m", lambda n, x: "", send=bad)
    with pytest.raises(assistant.Trouble):
        t.ask("hello")
    assert t.messages == []


def test_it_does_not_run_for_ever():
    def again(key, body):
        return {"stop_reason": "tool_use", "content": [{"type": "tool_use", "id": "x", "name": "find", "input": {}}]}
    t = assistant.Talk("k", "m", lambda n, x: "ok", send=again)
    with pytest.raises(assistant.Trouble):
        t.ask("hello")


def test_the_reason_reaches_the_user():
    def refuse(req, timeout):
        assert req.headers["X-api-key"] == "k"
        raise urllib.error.HTTPError(req.full_url, 401, "no", {}, io.BytesIO(b'{"error": {"message": "invalid x-api-key"}}'))
    with pytest.raises(assistant.Trouble, match="not accepted.*invalid"):
        assistant.post("k", {}, refuse)


def test_every_tool_is_described():
    for t in assistant.TOOLS:
        assert t["description"] and t["input_schema"]["type"] == "object"
