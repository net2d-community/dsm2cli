import json

from dsm2cli.engine import Dsm2CliEngine
from dsm2cli.judge.stub_judge import StubJudge
from dsm2cli.translator.llm_translator import LLMTranslator


def test_translation_error_is_consolidated_and_json_serializable(monkeypatch) -> None:
    # Ensure we don't have any provider keys configured in the environment.
    for k in ["OPENAI_API_KEY", "DEEPSEEK_API_KEY", "GEMINI_API_KEY", "XAI_API_KEY"]:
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
        # Provider exists in code, but key is missing => provider_not_configured
        "translator": {"provider": "gemini", "model": "gemini-2.5-flash", "params": {"temperature": 0.2}},
        "judges": [],
    }

    resp = engine.run(req)

    assert resp.translation.status == "unsupported"
    assert resp.translation.error is not None
    assert resp.translation.error.type == "provider_not_configured"

    # Consolidated errors
    assert resp.errors is not None
    assert len(resp.errors) >= 1
    assert resp.errors[0].type == "provider_not_configured"

    # Still JSON-serializable
    json.dumps(resp.model_dump(mode="json"))