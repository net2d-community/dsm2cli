from __future__ import annotations

import argparse
import json
from pathlib import Path

from dsm2cli.schemas import Dsm2CliRequest, ModelSpec
from dsm2cli.service import run_dsm2cli
from dsm2cli.translator.llm_translator import LLMTranslator
from dsm2cli.judge.llm_judge import LLMJudge
from dsm2cli.llm.openai_compatible import OpenAICompatibleClient

from dotenv import load_dotenv
load_dotenv()

def load_example(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if "device" not in data or "dsm" not in data:
        raise ValueError("Example JSON must contain top-level keys: 'device' and 'dsm'.")
    return data


def main() -> int:
    parser = argparse.ArgumentParser(description="Run dsm2cli flow using real LLM providers.")
    parser.add_argument("example_path", type=str, help="Path to example JSON (e.g., examples/cisco/uc1_access.json)")
    parser.add_argument("--translator-provider", default="openai", help="Translator provider (default: openai)")
    parser.add_argument("--translator-model", default="gpt-5", help="Translator model name (default: gpt-5)")
    parser.add_argument("--judge-provider", default="deepseek", help="Judge provider (default: deepseek)")
    parser.add_argument("--judge-model", default="deepseek-chat", help="Judge model name (default: deepseek-chat)")
    parser.add_argument("--judges", type=int, default=1, help="Number of judges to run (default: 1)")
    parser.add_argument("--translator-temperature", type=float, default=0.2, help="Translator temperature (default: 0.2)")
    parser.add_argument("--judge-temperature", type=float, default=0.0, help="Judge temperature (default: 0.0)")
    parser.add_argument("--max-tokens", type=int, default=None, help="Optional max_tokens for both roles")

    args = parser.parse_args()

    example_path = Path(args.example_path)
    data = load_example(example_path)

    llm_client = OpenAICompatibleClient()

    translator = LLMTranslator(llm_client=llm_client, max_tokens=args.max_tokens)
    judge = LLMJudge(llm_client=llm_client, max_tokens=args.max_tokens)

    req = Dsm2CliRequest(
        device=data["device"],
        dsm=data["dsm"],
        translator=ModelSpec(
            role="translator",
            provider=args.translator_provider,
            model=args.translator_model,
            params={"temperature": args.translator_temperature},
        ),
        judges=[
            ModelSpec(
                role=f"judge{i}",
                provider=args.judge_provider,
                model=args.judge_model,
                params={"temperature": args.judge_temperature},
            )
            for i in range(1, args.judges + 1)
        ],
    )

    resp = run_dsm2cli(req, translator=translator, judge=judge)
    print(resp.model_dump_json(indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
