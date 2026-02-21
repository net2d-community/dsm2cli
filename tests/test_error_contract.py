import json

import pytest

from dsm2cli.engine import Dsm2CliEngine
from dsm2cli.judge.stub_judge import StubJudge
from dsm2cli.translator.llm_translator import LLMTranslator


@pytest.mark.usefixtures("monkeypatch")
def test_translation_error_is_json_serializable_when_provider_missing(monkeypatch) -> None:
    # Ensure we don't have any provider keys configured in the environment.
    for k in [
        "OPENAI_API_KEY",
        "DEEPSEEK_API_KEY",
        "GEMINI_API_KEY",
        "XAI_API_KEY",
    ]:
        monkeypatch.delenv(k, raising=False)

    engine = Dsm2CliEngine(translator=LLMTranslator(), judge=StubJudge())

    req = {
        "device": {
            "manufacturer": "Cisco",
            "model": "2960G-48TC-L",
            "platform": "IOS 15.2(1)E2",
            "name": "sw-cisco-01",
        },
        "dsm": {
            "interface": {
                "name": "GigabitEthernet1/0/2",
                "description": "host-access experimento",
                "mode": "access",
                "enabled": True,
                "untagged_vlan": {"vid": 20, "name": "experimento"},
            }
        },
        # Use any provider/model; since no API keys exist, the client should return a structured error.
        "translator": {"provider": "openai", "model": "gpt-4.1-mini", "params": {"temperature": 0.2}},
        "judges": [],
    }

    resp = engine.run(req)
    assert resp.translation.status == "unsupported"
    assert resp.translation.error is not None
    assert resp.translation.error.type in {
        "provider_not_configured",
        "transport",
        "response_error",
        "json_parse",
        "schema_validation",
        "contract",
        "unknown",
    }

    # Must still be JSON-serializable.
    json.dumps(resp.model_dump(mode="json"))