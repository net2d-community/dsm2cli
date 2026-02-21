import json

from dsm2cli.engine import Dsm2CliEngine
from dsm2cli.judge.stub_judge import StubJudge
from dsm2cli.translator.stub_translator import StubTranslator


def test_response_is_json_serializable_with_stubs() -> None:
    engine = Dsm2CliEngine(translator=StubTranslator(), judge=StubJudge())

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
        "translator": {"provider": "stub", "model": "stub", "params": {}},
        "judges": [
            {"role": "judge1", "provider": "stub", "model": "stub", "params": {"temperature": 0.0}}
        ],
    }

    resp = engine.run(req)
    as_json = resp.model_dump(mode="json")

    # The key regression check: must be JSON-serializable (datetime already converted).
    json.dumps(as_json)