from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List


def list_json_files(dir_path: Path) -> List[str]:
    if not dir_path.exists():
        return []
    return sorted([p.name for p in dir_path.glob("*.json") if p.is_file()])


def main() -> int:
    repo_root = Path(__file__).resolve().parents[1]
    examples = repo_root / "examples"

    catalog: Dict[str, List[str]] = {
        "vendors": list_json_files(examples / "vendors"),
        "dsms": list_json_files(examples / "dsms"),
        "llm_profiles": list_json_files(examples / "llm_profiles"),
        "pipelines": list_json_files(examples / "pipelines"),
    }

    out_path = examples / "catalog.json"
    out_path.write_text(json.dumps(catalog, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(
        f"[ok] wrote {out_path} with: "
        f"{len(catalog['vendors'])} vendors, "
        f"{len(catalog['dsms'])} dsms, "
        f"{len(catalog['llm_profiles'])} llm_profiles, "
        f"{len(catalog['pipelines'])} pipelines"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
