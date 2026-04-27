from __future__ import annotations

import os
import sys

import requests


def main() -> None:
    base_url = os.getenv("LLAMA_CPP_BASE_URL", "http://localhost:8080").rstrip("/")
    model = os.getenv("LLAMA_CPP_MODEL", "local-model")
    timeout = int(os.getenv("LLAMA_CPP_TIMEOUT", "30"))

    print(f"Checking llama.cpp server: {base_url}")

    try:
        response = requests.get(f"{base_url}/v1/models", timeout=timeout)
        if response.status_code == 200:
            print("GET /v1/models: OK")
        else:
            print(f"GET /v1/models: HTTP {response.status_code}")
    except requests.RequestException as error:
        print(f"GET /v1/models failed: {error}")

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "Ты кратко отвечаешь на русском языке."},
            {"role": "user", "content": "Ответь одним словом: готов"},
        ],
        "temperature": 0.0,
        "max_tokens": 16,
    }

    try:
        response = requests.post(f"{base_url}/v1/chat/completions", json=payload, timeout=timeout)
        response.raise_for_status()
        data = response.json()
        content = data["choices"][0]["message"]["content"]
        print("POST /v1/chat/completions: OK")
        print(f"Model response: {content.strip()}")
    except Exception as error:
        print(f"POST /v1/chat/completions failed: {error}")
        sys.exit(1)


if __name__ == "__main__":
    main()

