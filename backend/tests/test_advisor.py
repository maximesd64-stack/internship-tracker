from types import SimpleNamespace

from tracker.advisor import ClaudeAdvisor
from tracker.matching import match


def test_claude_request_is_grounded_in_the_match():
    calls = []

    def create(**kwargs):
        calls.append(kwargs)
        return SimpleNamespace(
            stop_reason="end_turn", content=[SimpleNamespace(type="text", text=" Conseil. ")]
        )

    client = SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(create=create)))
    result = match("Python", "Python, SQL")
    assert ClaudeAdvisor(client=client).advise("Python", "Python, SQL", result) == "Conseil."
    (request,) = calls
    assert request["model"] == "claude-opus-5-5"
    assert request["fallbacks"] == "default"
    prompt = request["messages"][0]["content"]
    assert "missing: SQL" in prompt and "<cv>" in prompt
