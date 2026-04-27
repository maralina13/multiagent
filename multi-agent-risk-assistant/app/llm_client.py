from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

import requests


@dataclass
class LLMResponse:
    text: str
    raw: dict[str, Any] | None = None


class MockLLMClient:
    """Deterministic local stub used for the first working prototype."""

    def generate(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        return LLMResponse(text=f"MOCK_RESPONSE\nSystem: {system_prompt[:80]}\nInput: {user_prompt[:200]}")


class LlamaCppClient:
    """HTTP client for llama.cpp server OpenAI-compatible endpoint."""

    def __init__(self, base_url: str | None = None, model: str | None = None) -> None:
        self.base_url = (base_url or os.getenv("LLAMA_CPP_BASE_URL") or "http://localhost:8080").rstrip("/")
        self.model = model or os.getenv("LLAMA_CPP_MODEL") or "local-model"
        self.timeout = int(os.getenv("LLAMA_CPP_TIMEOUT", "300"))
        self.temperature = float(os.getenv("LLAMA_CPP_TEMPERATURE", "0.2"))
        self.max_tokens = int(os.getenv("LLAMA_CPP_MAX_TOKENS", "2000"))
        self.json_mode = os.getenv("LLAMA_CPP_JSON_MODE", "true").lower() in {"1", "true", "yes", "on"}

    def generate(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        url = f"{self.base_url}/v1/chat/completions"
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
        }
        if self.json_mode:
            payload["response_format"] = {"type": "json_object"}
        response = requests.post(url, json=payload, timeout=self.timeout)
        response.raise_for_status()
        data = response.json()
        text = data["choices"][0]["message"]["content"]
        return LLMResponse(text=text, raw=data)


def get_llm_mode() -> str:
    return os.getenv("LLM_MODE", "llama_cpp").lower()


def is_strict_llm() -> bool:
    return os.getenv("LLM_STRICT", "true").lower() in {"1", "true", "yes", "on"}


def get_llm_client() -> MockLLMClient | LlamaCppClient:
    mode = get_llm_mode()
    if mode == "llama_cpp":
        return LlamaCppClient()
    return MockLLMClient()
