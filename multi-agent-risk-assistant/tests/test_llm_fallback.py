import pytest

from app.main import run_workflow


def test_llama_cpp_mode_falls_back_when_server_unavailable(monkeypatch):
    monkeypatch.setenv("LLM_MODE", "llama_cpp")
    monkeypatch.setenv("LLM_STRICT", "false")
    monkeypatch.setenv("LLAMA_CPP_BASE_URL", "http://127.0.0.1:9")
    monkeypatch.setenv("LLAMA_CPP_TIMEOUT", "1")

    result = run_workflow(
        "Команда делает локальный AI-проект за 2 недели. Нужны риски, отчёт и проверка.",
        max_revisions=1,
    )

    assert result["validation"]["status"] == "approved"
    assert result["final_report"]
    assert result["requirements"]["llm_mode"] == "llama_cpp"
    assert "llm_fallback_reason" in result["requirements"]


def test_llama_cpp_mode_strict_raises_when_server_unavailable(monkeypatch):
    monkeypatch.setenv("LLM_MODE", "llama_cpp")
    monkeypatch.setenv("LLM_STRICT", "true")
    monkeypatch.setenv("LLAMA_CPP_BASE_URL", "http://127.0.0.1:9")
    monkeypatch.setenv("LLAMA_CPP_TIMEOUT", "1")

    with pytest.raises(RuntimeError, match="LLM call failed in strict mode"):
        run_workflow(
            "Команда делает локальный AI-проект за 2 недели. Нужны риски, отчёт и проверка.",
            max_revisions=1,
        )
