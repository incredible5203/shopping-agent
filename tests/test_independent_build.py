"""Selected-family delivery and exact control preservation, with synthetic inputs."""

import copy
import hashlib
import json
from pathlib import Path
import subprocess

import pytest

from test_submission_artifacts import PRIVATE, build


def minimal_source(family):
    # This fixture tests the packager, not miner completion or model routing.
    controls = "{LIGHT: {'enabled': False}, SPECIALIST: {'enabled': False}, FALLBACK: {'effort': 'none'}}"
    return (f"BUILD_FAMILY = {family!r}\nclass InferenceModelPolicy:\n"
            f"    LIGHT = {build.APPROVED_MODEL_ROLES['LIGHT']!r}\n"
            f"    SPECIALIST = {build.APPROVED_MODEL_ROLES['SPECIALIST']!r}\n"
            f"    FALLBACK = {build.APPROVED_MODEL_ROLES['FALLBACK']!r}\n"
            f"    OPENROUTER_CONTROLS = {controls}\n"
            "def agent_main(problem_data):\n    return []\n").encode()


@pytest.fixture
def independent_workspace(tmp_path, monkeypatch):
    layout = copy.deepcopy(build.IMPLEMENTATIONS)
    required = ["miners/baselines.json", "miners/registry.json", "winners/manifest.json", "winners/research/additional-source-manifest.json"]
    baselines = json.loads((PRIVATE / "miners/baselines.json").read_text())
    required += [row["artifact"] for row in baselines["entries"]]
    required += [f"miners/{build.FAMILIES[family]['directory']}/{name}" for family in build.FAMILIES for name in ("agent.py", "registry.json", "README.md")]
    for relative in required:
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes((PRIVATE / relative).read_bytes())
    for family, spec in layout.items():
        if spec["kind"] == "independent":
            path = tmp_path / spec["sources"][0]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(minimal_source(family))
    subprocess.run(["git", "-c", "init.defaultBranch=main", "init", "-q", str(tmp_path)], check=True)
    paths = [f"miners/03_mixed_adaptive/{name}" for name in ("agent.py", "registry.json", "README.md")]
    subprocess.run(["git", "-C", str(tmp_path), "add", *paths], check=True)
    subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=Build Fixture", "-c", "user.email=fixture@example.invalid", "-c", "core.hooksPath=/dev/null", "commit", "-q", "--no-gpg-sign", "-m", "Preserve synthetic workspace control"], check=True)
    commit = subprocess.check_output(["git", "-C", str(tmp_path), "rev-parse", "HEAD"], text=True).strip()
    rows = []
    for relative in paths:
        data = (tmp_path / relative).read_bytes()
        rows.append({"path": relative, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
    (tmp_path / "miners/refactor-control.json").write_text(json.dumps({"schema_version": 1, "family": "mixed_adaptive", "source_commit": commit, "files": rows}))
    monkeypatch.setattr(build, "ROOT", tmp_path)
    monkeypatch.setattr(build, "IMPLEMENTATIONS", layout)
    return tmp_path


def snapshot(root):
    return {str(path.relative_to(root)): path.read_bytes() for path in (root / "miners").rglob("*") if path.is_file()}


def test_default_build_only_replaces_two_specialists(independent_workspace):
    root = independent_workspace
    before = snapshot(root)
    build.main()
    after = snapshot(root)
    for name in before:
        if "03_mixed_adaptive/" in name or "/baselines/" in name or name == "miners/baselines.json":
            assert after[name] == before[name]
    registry = json.loads((root / "miners/registry.json").read_text())
    assert {row["family"] for row in registry["entries"]} == set(build.FAMILIES)
    assert registry["implementations"]["mixed_adaptive"]["kind"] == "preserved"


def test_selected_rebuild_keeps_unselected_sources_and_metadata(independent_workspace):
    root = independent_workspace
    build.main()
    before = snapshot(root)
    source = root / build.IMPLEMENTATIONS["single_precision"]["sources"][0]
    source.write_bytes(source.read_bytes() + b"\n# A source revision recorded in provenance.\n")
    build.main(["single_precision"])
    after = snapshot(root)
    for name in before:
        if "02_multi_optimizer/" in name or "03_mixed_adaptive/" in name or "/baselines/" in name:
            assert after[name] == before[name]
    entry = json.loads((root / "miners/01_single_precision/registry.json").read_text())
    assert entry["implementation"]["sources"][0]["sha256"] == hashlib.sha256(source.read_bytes()).hexdigest()


def test_invalid_second_selected_source_writes_no_outputs(independent_workspace):
    root = independent_workspace
    before = snapshot(root)
    source = root / build.IMPLEMENTATIONS["multi_optimizer"]["sources"][0]
    source.write_bytes(source.read_bytes().replace(b"'enabled': False", b"'enabled': True"))
    with pytest.raises(ValueError, match="disable thinking"):
        build.main()
    assert snapshot(root) == before


@pytest.mark.parametrize("name", ["agent.py", "registry.json", "README.md"])
def test_tampered_control_stops_before_writing_specialists(independent_workspace, name):
    root = independent_workspace
    path = root / "miners/03_mixed_adaptive" / name
    path.write_bytes(path.read_bytes() + b"\n")
    before = snapshot(root)
    with pytest.raises(ValueError, match="preserved control was modified"):
        build.main()
    assert snapshot(root) == before


def test_preserved_family_cannot_be_requested_for_rebuild(independent_workspace):
    before = snapshot(independent_workspace)
    with pytest.raises(ValueError, match="cannot be rebuilt"):
        build.main(["mixed_adaptive"])
    assert snapshot(independent_workspace) == before


def test_changed_unselected_source_cannot_get_false_provenance(independent_workspace):
    root = independent_workspace
    build.main()
    source = root / build.IMPLEMENTATIONS["multi_optimizer"]["sources"][0]
    source.write_bytes(source.read_bytes() + b"\n# Changed but not selected.\n")
    before = snapshot(root)
    with pytest.raises(ValueError, match="unselected implementation changed"):
        build.main(["single_precision"])
    assert snapshot(root) == before
