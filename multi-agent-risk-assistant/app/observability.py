import json
import time
from pathlib import Path
from typing import Any


ROOT_DIR = Path(__file__).resolve().parents[1]
LOG_DIR = ROOT_DIR / "logs"
EVENTS_FILE = LOG_DIR / "events.jsonl"


def now_ms() -> int:
    return int(time.time() * 1000)


def append_event(event: dict[str, Any]) -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    record = {
        "timestamp_ms": now_ms(),
        **event,
    }
    with EVENTS_FILE.open("a", encoding="utf-8") as file:
        file.write(json.dumps(record, ensure_ascii=False) + "\n")


class AgentTimer:
    def __init__(self, agent_name: str, run_id: str, input_text: str = "") -> None:
        self.agent_name = agent_name
        self.run_id = run_id
        self.input_text = input_text
        self.started_at = now_ms()

    def __enter__(self) -> "AgentTimer":
        append_event(
            {
                "run_id": self.run_id,
                "event_type": "agent_start",
                "agent": self.agent_name,
                "input_length": len(self.input_text),
            }
        )
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        if exc_value is not None:
            append_event(
                {
                    "run_id": self.run_id,
                    "event_type": "agent_error",
                    "agent": self.agent_name,
                    "latency_ms": now_ms() - self.started_at,
                    "error": str(exc_value),
                }
            )

    def finish(self, output: Any, validation_status: str | None = None) -> None:
        output_text = output if isinstance(output, str) else json.dumps(output, ensure_ascii=False)
        append_event(
            {
                "run_id": self.run_id,
                "event_type": "agent_finish",
                "agent": self.agent_name,
                "latency_ms": now_ms() - self.started_at,
                "input_length": len(self.input_text),
                "output_length": len(output_text),
                "validation_status": validation_status,
            }
        )
