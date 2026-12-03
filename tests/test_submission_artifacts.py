"""Submission byte limits and standalone packaging, without winner execution."""
import ast
import importlib.util
import json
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
    assert report["bytes"] < build.MAX_SOURCE_BYTES
    assert report["headroom_bytes"] > 0
    tree = ast.parse(source)
    assert sum(isinstance(n, ast.FunctionDef) and n.name == "agent_main" for n in tree.body) == 1
    assert not any(isinstance(n, ast.ImportFrom) and n.module in {"profile_support", "strategy_engine", "clarification", "decision_support", "mining_runtime"} for n in tree.body)
    assignment = next(n for n in tree.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "BUILD_FAMILY" for t in n.targets))
    assert ast.literal_eval(assignment.value) == family
    assert b"KNOWN_COLOURS" not in source and b"_DOMAINS" not in source
    assert b"HN_W" not in source and b"HN_MU" not in source and b"HN_SD" not in source
    assert b"deepseek" not in source.lower() and b"chutes" not in source.lower()
    assert b"gpt-6-sol" not in source
    assert set(build.validate_model_contract(source)["roles"].values()) == set(build.APPROVED_MODEL_ROLES.values())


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


@pytest.fixture
def isolated_baseline_build(tmp_path, monkeypatch):
    """Use v1's stable bytes so future mining changes do not age this fixture.

    The builder parses this preserved development source as data. It neither
    imports nor executes the source, and no archived winner code is needed.
    """
    manifest_bytes = (PRIVATE / "miners/baselines.json").read_bytes()
    manifest = json.loads(manifest_bytes)

    def write(relative, payload):
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(payload)

    write("miners/baselines.json", manifest_bytes)
    for row in manifest["entries"]:
        payload = (PRIVATE / row["artifact"]).read_bytes()
        write(row["artifact"], payload)
        write(row["original_artifact"], payload)
    # A generated standalone source round-trips through the same AST bundler.
    # Each family receives its own BUILD_FAMILY header from bundle().
    frozen_source = (PRIVATE / manifest["entries"][0]["artifact"]).read_bytes()
    write("profile_support.py", b"")
    write("strategy_engine.py", b"")
    write("clarification.py", b"")
    write("decision_support.py", b"")
    write("mining_runtime.py", frozen_source)
    for name in ("winners/manifest.json", "winners/research/additional-source-manifest.json"):
        write(name, (PRIVATE / name).read_bytes())
    monkeypatch.setattr(build, "ROOT", tmp_path)
    # This preservation-only fixture deliberately uses the historical recipe.
    # Production replacements use independent manifests and are tested below.
    monkeypatch.setattr(build, "IMPLEMENTATIONS", {family: {"id": family + ".fixture", "kind": "legacy_modules", "sources": list(build.LEGACY_MODULES)} for family in build.FAMILIES})
    # This fixture isolates preservation of legacy v1 bytes. Its obsolete
    # inference policy is not a current delivery candidate; current-bundle
    # model contracts are tested independently against the real validator.
    monkeypatch.setattr(build, "validate_model_contract", lambda source: {"fixture": "legacy_baseline_roundtrip"})
    for row in manifest["entries"]:
        assert build.bundle(row["family"]) == (tmp_path / row["artifact"]).read_bytes()
    return tmp_path, manifest


def frozen_baseline_snapshot(root, manifest):
    paths = ["miners/baselines.json", *(row["artifact"] for row in manifest["entries"])]
    return {path: (root / path).read_bytes() for path in paths}


def miner_file_snapshot(root):
    return {str(path.relative_to(root)): path.read_bytes() for path in (root / "miners").rglob("*") if path.is_file()}


def test_normal_rebuild_is_idempotent_and_preserves_designated_baselines(isolated_baseline_build):
    root, manifest = isolated_baseline_build
    frozen_before = frozen_baseline_snapshot(root, manifest)
    build.main()
    first_outputs = miner_file_snapshot(root)
    build.main()
    assert miner_file_snapshot(root) == first_outputs
    assert frozen_baseline_snapshot(root, manifest) == frozen_before
    registry = json.loads((root / "miners/registry.json").read_text())
    assert {row["role"] for row in registry["entries"]} == {"development_baseline"}


def test_tampered_frozen_baseline_is_rejected_before_regenerating_outputs(isolated_baseline_build):
    root, manifest = isolated_baseline_build
    build.main()
    frozen = root / manifest["entries"][0]["artifact"]
    frozen.write_bytes(frozen.read_bytes() + b"\n# unauthorized frozen-file change\n")
    current = root / manifest["entries"][0]["original_artifact"]
    current.write_bytes(b"# local candidate must survive a failed build\n")
    before_attempt = miner_file_snapshot(root)
    with pytest.raises(ValueError, match="development baseline was modified"):
        build.main()
    assert miner_file_snapshot(root) == before_attempt


def test_changed_candidate_retains_frozen_identity_and_gets_candidate_role(isolated_baseline_build):
    root, manifest = isolated_baseline_build
    frozen_before = frozen_baseline_snapshot(root, manifest)
    build.main()
    source_path = root / "mining_runtime.py"
    tree = ast.parse(source_path.read_text())
    entry = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "agent_main")
    # A real body change proves the builder preserves a new candidate rather
    # than replacing it with the designated baseline. This is never executed.
    entry.body = ast.parse("raise RuntimeError('candidate-only regression sentinel')").body
    source_path.write_text(ast.unparse(tree) + "\n")
    build.main()
    assert frozen_baseline_snapshot(root, manifest) == frozen_before
    by_family = {row["family"]: row for row in manifest["entries"]}
    registry = json.loads((root / "miners/registry.json").read_text())
    for row in registry["entries"]:
        baseline = by_family[row["family"]]
        assert row["role"] == "development_candidate"
        assert row["development_baseline"] == baseline
        assert row["preflight"]["sha256"] != baseline["sha256"]
        candidate = (root / row["artifact"]).read_bytes()
        assert candidate == build.bundle(row["family"])
        assert b"candidate-only regression sentinel" in candidate
        assert row["baseline_sources_role"] == "historical_research_donors"


def test_invalid_model_contract_stops_before_any_candidate_is_written(isolated_baseline_build, monkeypatch):
    root, _ = isolated_baseline_build
    before = miner_file_snapshot(root)
    checked = 0
    def reject_second_family(source):
        nonlocal checked
        checked += 1
        if checked == 2:
            raise ValueError("invalid model contract")
        return {"fixture": "legacy_baseline_roundtrip"}
    monkeypatch.setattr(build, "validate_model_contract", reject_second_family)
    with pytest.raises(ValueError, match="invalid model contract"):
        build.main()
    assert miner_file_snapshot(root) == before
