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
    control = build.preserved_control("mixed_adaptive")
    required = ["miners/baselines.json", "miners/registry.json", "winners/manifest.json", "winners/research/additional-source-manifest.json"]
    baselines = json.loads((PRIVATE / "miners/baselines.json").read_text())
    required += [row["artifact"] for row in baselines["entries"]]
    required += [f"miners/{build.FAMILIES[family]['directory']}/{name}" for family in build.FAMILIES for name in ("agent.py", "registry.json", "README.md")]
    required += [row["path"] for row in control["files"]]
    for relative in required:
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes((PRIVATE / relative).read_bytes())
    for family, spec in layout.items():
        if spec["kind"] in {"independent", "orchestration"}:
            path = tmp_path / spec["sources"][0]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(minimal_source(family))
    subprocess.run(["git", "-c", "init.defaultBranch=main", "init", "-q", str(tmp_path)], check=True)
    paths = [f"miners/03_mixed_adaptive/{name}" for name in ("agent.py", "registry.json", "README.md")]
    for row in control["files"]:
        (tmp_path / row["original_path"]).write_bytes((tmp_path / row["path"]).read_bytes())
    subprocess.run(["git", "-C", str(tmp_path), "add", *paths], check=True)
    subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=Build Fixture", "-c", "user.email=fixture@example.invalid", "-c", "core.hooksPath=/dev/null", "commit", "-q", "--no-gpg-sign", "-m", "Preserve synthetic workspace control"], check=True)
    commit = subprocess.check_output(["git", "-C", str(tmp_path), "rev-parse", "HEAD"], text=True).strip()
    original_rows = []
    for relative in paths:
        data = (tmp_path / relative).read_bytes()
        original_rows.append({"path": relative, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
    previous = {"schema_version": 1, "family": "mixed_adaptive", "implementation_id": "mixed_adaptive.preserved_round3", "source_commit": commit, "files": original_rows}
    manifest_path = tmp_path / "miners/refactor-control.json"
    manifest_path.write_text(json.dumps(previous))
    subprocess.run(["git", "-C", str(tmp_path), "add", "miners/refactor-control.json"], check=True)
    subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=Build Fixture", "-c", "user.email=fixture@example.invalid", "-c", "core.hooksPath=/dev/null", "commit", "-q", "--no-gpg-sign", "-m", "Bind original control manifest"], check=True)
    witness_commit = subprocess.check_output(["git", "-C", str(tmp_path), "rev-parse", "HEAD"], text=True).strip()
    snapshot_root = "miners/03_mixed_adaptive/controls/preserved_round3"
    witness_path = snapshot_root + "/refactor-control.v1.json"
    payload = manifest_path.read_bytes()
    (tmp_path / witness_path).write_bytes(payload)
    rows = [{**row, "original_path": row["path"], "path": snapshot_root + "/" + Path(row["path"]).name} for row in original_rows]
    current = {**previous, "schema_version": 2, "snapshot_root": snapshot_root, "files": rows,
               "previous_manifest": {"path": witness_path, "original_path": "miners/refactor-control.json", "source_commit": witness_commit, "bytes": len(payload), "sha256": hashlib.sha256(payload).hexdigest()}}
    manifest_path.write_text(json.dumps(current))
    monkeypatch.setattr(build, "ROOT", tmp_path)
    monkeypatch.setattr(build, "IMPLEMENTATIONS", layout)
    return tmp_path


def snapshot(root):
    return {str(path.relative_to(root)): path.read_bytes() for path in (root / "miners").rglob("*") if path.is_file()}


def test_default_build_updates_three_active_families_and_preserves_controls(independent_workspace):
    root = independent_workspace
    before = snapshot(root)
    build.main()
    after = snapshot(root)
    for name in before:
        if "/controls/" in name or "/baselines/" in name or name in {"miners/baselines.json", "miners/refactor-control.json"}:
            assert after[name] == before[name]
    registry = json.loads((root / "miners/registry.json").read_text())
    assert {row["family"] for row in registry["entries"]} == set(build.FAMILIES)
    assert registry["implementations"]["mixed_adaptive"]["kind"] == "orchestration"
    assert (root / "miners/03_mixed_adaptive/agent.py").read_bytes() == minimal_source("mixed_adaptive")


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
    path = root / "miners/03_mixed_adaptive/controls/preserved_round3" / name
    path.write_bytes(path.read_bytes() + b"\n")
    before = snapshot(root)
    with pytest.raises(ValueError, match="preserved control was modified"):
        build.main()
    assert snapshot(root) == before


def test_selected_mixed_rebuild_keeps_specialists_and_immutable_controls(independent_workspace):
    root = independent_workspace
    build.main()
    before = snapshot(root)
    source = root / build.IMPLEMENTATIONS["mixed_adaptive"]["sources"][0]
    source.write_bytes(source.read_bytes() + b"\n# Mixed source revision.\n")
    build.main(["mixed_adaptive"])
    after = snapshot(root)
    for name in before:
        if "/controls/" in name or "/baselines/" in name or "01_single_precision/" in name or "02_multi_optimizer/" in name:
            assert after[name] == before[name]
    assert after["miners/03_mixed_adaptive/agent.py"] == source.read_bytes()


def test_changed_control_cannot_be_blessed_by_replacing_expected_hash(independent_workspace):
    root = independent_workspace
    path = root / "miners/03_mixed_adaptive/controls/preserved_round3/agent.py"
    path.write_bytes(path.read_bytes() + b"\n# Invalid changed control.\n")
    manifest_path = root / "miners/refactor-control.json"
    manifest = json.loads(manifest_path.read_text())
    row = next(r for r in manifest["files"] if r["path"].endswith("/agent.py"))
    row.update(bytes=len(path.read_bytes()), sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    manifest_path.write_text(json.dumps(manifest))
    before = snapshot(root)
    with pytest.raises(ValueError, match="migration changes original bytes"):
        build.main()
    assert snapshot(root) == before


def test_changed_manifest_witness_cannot_be_blessed_by_replacing_expected_hash(independent_workspace):
    root = independent_workspace
    manifest_path = root / "miners/refactor-control.json"
    manifest = json.loads(manifest_path.read_text())
    witness = manifest["previous_manifest"]
    path = root / witness["path"]
    path.write_bytes(path.read_bytes() + b"\n")
    witness.update(bytes=len(path.read_bytes()), sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    manifest_path.write_text(json.dumps(manifest))
    before = snapshot(root)
    with pytest.raises(ValueError, match="witness differs from its committed identity"):
        build.main()
    assert snapshot(root) == before


@pytest.mark.parametrize("name", ["agent.py", "registry.json", "README.md", "combined_registry"])
@pytest.mark.parametrize("link", ["symlink", "hardlink"])
def test_generated_output_cannot_alias_immutable_snapshot(independent_workspace, name, link):
    root = independent_workspace
    original = "registry.json" if name == "combined_registry" else name
    target = root / "miners/03_mixed_adaptive/controls/preserved_round3" / original
    destination = root / "miners/registry.json" if name == "combined_registry" else root / "miners/03_mixed_adaptive" / name
    destination.unlink()
    if link == "symlink":
        destination.symlink_to(target)
    else:
        destination.hardlink_to(target)
    before = snapshot(root)
    with pytest.raises(ValueError, match="generated output destination"):
        build.main()
    assert snapshot(root) == before


def test_generated_output_parent_symlink_is_rejected_before_any_write(independent_workspace):
    root = independent_workspace
    folder = root / "miners/01_single_precision"
    relocated = root / "relocated_single"
    folder.rename(relocated)
    folder.symlink_to(relocated, target_is_directory=True)
    before = snapshot(root)
    untouched = {str(p.relative_to(relocated)): p.read_bytes() for p in relocated.rglob("*") if p.is_file()}
    with pytest.raises(ValueError, match="generated output destination contains a symlink"):
        build.main()
    assert snapshot(root) == before
    assert {str(p.relative_to(relocated)): p.read_bytes() for p in relocated.rglob("*") if p.is_file()} == untouched


def test_changed_unselected_source_cannot_get_false_provenance(independent_workspace):
    root = independent_workspace
    build.main()
    source = root / build.IMPLEMENTATIONS["multi_optimizer"]["sources"][0]
    source.write_bytes(source.read_bytes() + b"\n# Changed but not selected.\n")
    before = snapshot(root)
    with pytest.raises(ValueError, match="unselected implementation changed"):
        build.main(["single_precision"])
    assert snapshot(root) == before
