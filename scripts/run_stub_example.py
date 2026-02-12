from __future__ import annotations

import json
import sys
from pathlib import Path

from dsm2cli.schemas import Dsm2CliRequest, ModelSpec
from dsm2cli.service import run_dsm2cli
from dsm2cli.translator.stub_translator import StubTranslator
from dsm2cli.judge.stub_judge import StubJudge


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: python scripts/run_stub_example.py <path/to/example.json>")
        return 2

    path = Path(sys.argv[1])
    data = json.loads(path.read_text(encoding="utf-8"))

    req = Dsm2CliRequest(
        device=data["device"],
        dsm=data["dsm"],
        translator=ModelSpec(role="translator", provider="stub", model="stub-translator", params={}),
        judges=[
            ModelSpec(role="judge1", provider="stub", model="stub-judge", params={}),
            ModelSpec(role="judge2", provider="stub", model="stub-judge", params={}),
            ModelSpec(role="judge3", provider="stub", model="stub-judge", params={}),
        ],
    )

    resp = run_dsm2cli(req, translator=StubTranslator(), judge=StubJudge())
    print(resp.model_dump_json(indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
