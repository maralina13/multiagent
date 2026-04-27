import os

from app.main import main


def test_cli_sets_llm_environment(monkeypatch, tmp_path):
    project_file = tmp_path / "project.md"
    project_file.write_text("Команда делает учебный проект за 2 недели.", encoding="utf-8")

    monkeypatch.setattr(
        "sys.argv",
        [
            "app.main",
            "--project-file",
            str(project_file),
            "--llm-mode",
            "mock",
            "--llama-base-url",
            "http://localhost:9999",
            "--llama-model",
            "test-model",
            "--llama-timeout",
            "3",
            "--llama-temperature",
            "0.1",
        ],
    )

    main()

    assert os.environ["LLM_MODE"] == "mock"
    assert os.environ["LLAMA_CPP_BASE_URL"] == "http://localhost:9999"
    assert os.environ["LLAMA_CPP_MODEL"] == "test-model"
    assert os.environ["LLAMA_CPP_TIMEOUT"] == "3"
    assert os.environ["LLAMA_CPP_TEMPERATURE"] == "0.1"

