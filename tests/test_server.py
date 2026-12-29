import pytest
from fastapi.testclient import TestClient

from server.app import Limiter, create_app


class Fake:
    name, free = "fake", True

    def __init__(self, answer):
        self.answer, self.prompts = answer, []

    async def ask(self, rules, prompt, shape):
        self.prompts.append(prompt)
        return self.answer


def client(answer, **k):
    m = Fake(answer)
    return TestClient(create_app(m, **k), base_url="https://atlas.test"), m


FACT = "Problem 1: Locked out. 58% of 1,261 journeys got stuck, against 24% usually."


def test_a_statement_needs_a_real_quote_and_known_numbers():
    c, _ = client({"statements": [
        {"text": "58% of journeys got stuck.", "source": 1, "quote": "58% of 1,261 journeys got stuck"},
        {"text": "It costs $900.", "source": 1, "quote": "58% of 1,261 journeys got stuck"},
        {"text": "Staff are lazy.", "source": 1, "quote": "the staff are lazy"},
        {"text": "x", "source": 999, "quote": "58% of"}], "next": ["What does it cost?"]})
    r = c.post("/api/ask", json={"question": "How bad is it?", "facts": [FACT]}).json()
    assert [p["text"] for p in r["parts"]] == ["58% of journeys got stuck."]
    assert r["removed"] == 3


def test_voices_are_quoted_and_masked():
    c, m = client({"themes": [{"text": "The reset fails.", "message": 1, "quote": "reset does not work"}, {"text": "80 people wait.", "message": 2, "quote": "still waiting"}], "ask": ["Who can unlock an account?"]})
    r = c.post("/api/voices", json={"title": "Locked out", "texts": ["The reset does not work, I am Maria Lopez", "still waiting", "call 713-555-0123"]}).json()
    assert r["themes"] == [{"text": "The reset fails.", "quote": "reset does not work"}]
    assert "Maria" not in m.prompts[0]
    assert "0123" not in m.prompts[0]


def test_guards():
    c, _ = client({"statements": [], "next": []}, limiter=Limiter(2))
    body = {"question": "hello there", "facts": []}
    assert c.post("/api/ask", json=body, headers={"origin": "https://evil.test"}).status_code == 403
    assert c.post("/api/ask", content="x", headers={"content-type": "text/plain"}).status_code == 415
    assert c.post("/api/ask", json={"question": "x" * 200_000}).status_code == 413
    assert c.post("/api/ask", json={"question": ""}).status_code == 400
    assert c.post("/api/ask", json=body).status_code == 200
    assert c.post("/api/ask", json=body).status_code == 429


def test_without_a_key_the_site_says_so():
    c = TestClient(create_app(None))
    assert c.get("/api/health").json()["ai"] is False
    assert c.post("/api/ask", json={"question": "hello"}).status_code == 503


@pytest.mark.parametrize("path", ["/docs", "/openapi.json"])
def test_no_public_docs(path):
    assert TestClient(create_app(None)).get(path).status_code == 404
