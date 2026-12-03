"""Submission byte limits and standalone packaging, without winner execution."""
import ast
import importlib.util
import sys
from pathlib import Path

import pytest

PRIVATE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PRIVATE))
import prepare_miners as build


@pytest.mark.parametrize("family", list(build.FAMILIES))
def test_standalone_bundle_is_small_parseable_and_has_one_entry(family):
    source = build.bundle(family)
    report = build.preflight_source(source)
    assert report["bytes"] < 120_000
    assert report["headroom_bytes"] > 700_000
    tree = ast.parse(source)
    assert sum(isinstance(n, ast.FunctionDef) and n.name == "agent_main" for n in tree.body) == 1
    assert not any(isinstance(n, ast.ImportFrom) and n.module in {"profile_support", "strategy_engine", "mining_runtime"} for n in tree.body)
    assignment = next(n for n in tree.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "BUILD_FAMILY" for t in n.targets))
    assert ast.literal_eval(assignment.value) == family
    assert b"KNOWN_COLOURS" not in source and b"_DOMAINS" not in source


def test_utf8_bytes_not_character_count_determine_rejection():
    source = ('# ' + '\uac00' * 40 + '\ndef agent_main(data): return []\n').encode()
    assert len(source.decode()) < 100 < len(source)
    with pytest.raises(ValueError, match="bytes"):
        build.preflight_source(source, limit=100)


def test_limit_is_strict_and_invalid_encoding_cannot_pass():
    source = b"def agent_main(data): return []\n"
    with pytest.raises(ValueError):
        build.preflight_source(source, limit=len(source))
    with pytest.raises(UnicodeDecodeError):
        build.preflight_source(b"\xff\xfe")


@pytest.mark.parametrize("prefix", ["import os\n", "import requests\n", "import zlib\n", "from strategy_engine import StrategyEngine\n", "exec('bad')\n"])
def test_bundle_rejects_unsupported_imports_or_execution(prefix):
    with pytest.raises(ValueError):
        build.preflight_source((prefix + "def agent_main(data): return []\n").encode())


def test_build_family_changes_actual_queue_order_without_changing_invariants():
    from strategy_engine import StrategyEngine, Constraint
    tasks = [{"kind": "verify", "required": False}, {"kind": "compare", "required": False}, {"kind": "refresh", "required": False}]
    assert [StrategyEngine(family).prioritize_work(tasks)[0]["kind"] for family in build.FAMILIES] == ["verify", "compare", "refresh"]
    for family in build.FAMILIES:
        engine = StrategyEngine(family)
        engine.set_requirements([Constraint("runtime property", "wanted")])
        engine.upsert_candidate("dynamic-id", {"runtime property": "wrong"})
        assert engine.evaluate("dynamic-id").status == "fail"
