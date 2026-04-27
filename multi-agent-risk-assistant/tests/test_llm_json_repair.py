from app.agents import _generate_json
from app.llm_client import LLMResponse


class DirtyThenJsonClient:
    def __init__(self) -> None:
        self.calls = 0

    def generate(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        self.calls += 1
        if self.calls == 1:
            return LLMResponse(text="Конечно. status: approved")
        return LLMResponse(text='{"status": "approved"}')


def test_generate_json_repairs_invalid_first_response(monkeypatch):
    client = DirtyThenJsonClient()
    monkeypatch.setattr("app.agents.get_llm_client", lambda: client)

    data = _generate_json("system", "Верни JSON")

    assert data == {"status": "approved"}
    assert client.calls == 2
