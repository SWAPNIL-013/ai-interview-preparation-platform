import pytest
from backend.services.llm_service import llm_json


def test_llm_json_parses_markdown_wrapped(monkeypatch):
    monkeypatch.setattr(
        "backend.services.llm_service.llm_call",
        lambda prompt, system="": "```json\n{\"value\": 123}\n```",
    )
    assert llm_json("ignored") == {"value": 123}


def test_llm_json_parses_raw_wrapped_text(monkeypatch):
    monkeypatch.setattr(
        "backend.services.llm_service.llm_call",
        lambda prompt, system="": "json\n{\"status\": \"ok\"}",
    )
    assert llm_json("ignored") == {"status": "ok"}


def test_llm_json_recovers_from_embedded_json(monkeypatch):
    monkeypatch.setattr(
        "backend.services.llm_service.llm_call",
        lambda prompt, system="": "Here is the output:\n{\"score\": 95, \"grade\": \"A\"}\nThank you.",
    )
    assert llm_json("ignored") == {"score": 95, "grade": "A"}
