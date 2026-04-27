from app.json_utils import extract_json


def test_extract_json_from_plain_object():
    data = extract_json('{"status": "approved"}')
    assert data["status"] == "approved"


def test_extract_json_from_markdown_fence():
    data = extract_json(
        """```json
        {"risks": [{"id": "R1", "category": "technical"}]}
        ```"""
    )
    assert data["risks"][0]["id"] == "R1"


def test_extract_json_from_text_with_array():
    data = extract_json('Ответ модели: [{"id": "R1"}]')
    assert data[0]["id"] == "R1"


def test_extract_json_recovers_completed_items_from_truncated_array():
    data = extract_json(
        """[
          {"id": "R1", "category": "technical"},
          {"id": "R2", "category": "schedule"},
          {"id": "R3", "category": "organizational"
        """
    )

    assert [item["id"] for item in data] == ["R1", "R2"]
