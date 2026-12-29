"""The AI service is often busy for a few seconds. No network is used here."""

import asyncio

import httpx
import pytest

from server.gemini import Gemini, ModelError

GOOD = {"candidates": [{"content": {"parts": [{"text": '{"ok": true}'}]}}]}


def ask(*statuses: int, pauses: tuple[float, ...] = (0, 0), limit: float = 5) -> tuple[object, int]:
    """Answer with these statuses in turn. Returns the result or the error, and the number of tries."""
    seen = 0

    def reply(_: httpx.Request) -> httpx.Response:
        nonlocal seen
        seen += 1
        status = statuses[min(seen, len(statuses)) - 1]
        return httpx.Response(status, json=GOOD if status == 200 else {})

    async def run() -> object:
        async with httpx.AsyncClient(transport=httpx.MockTransport(reply)) as client:
            model = Gemini("test", "test-model", True, client)
            model.pauses, model.limit = pauses, limit  # type: ignore[assignment]
            try:
                return await model.ask("rules", "prompt", {})
            except ModelError as e:
                return e

    return asyncio.run(run()), seen


def test_two_busy_answers_do_not_reach_the_user() -> None:
    assert ask(503, 503, 200) == ({"ok": True}, 3)


def test_gives_up_after_three_tries() -> None:
    result, tries = ask(503)
    assert "busy" in str(result) and tries == 3


@pytest.mark.parametrize("status", [400, 403, 404, 429])
def test_does_not_repeat_what_cannot_work(status: int) -> None:
    result, tries = ask(status)
    assert isinstance(result, ModelError) and tries == 1


def test_stops_in_time() -> None:
    result, tries = ask(503, pauses=(5, 5), limit=0.05)
    assert "too long" in str(result) and tries == 1
