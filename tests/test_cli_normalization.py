import json

from dsm2cli.translator.llm_translator import _normalize_cli_lines


def test_cli_normalization_strips_and_drops_empty_lines() -> None:
    raw = [" vlan 20  ", "", "   ", "interface Gi1/0/1", "  no shutdown   ", None]
    out = _normalize_cli_lines(raw)

    assert out == ["vlan 20", "interface Gi1/0/1", "no shutdown"]

    # still JSON friendly (sanity)
    json.dumps(out)