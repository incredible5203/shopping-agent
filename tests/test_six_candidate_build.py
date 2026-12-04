"""Six-candidate packaging, committed provenance and original-review witnesses."""
import hashlib
import json
import subprocess

import pytest

from test_independent_build import independent_workspace, minimal_source, snapshot
from test_submission_artifacts import PRIVATE, build
import prepare_six_miners as six
import review_history as history


def commit(root, message):
    subprocess.run(["git", "-C", str(root), "add", "."], check=True)
    subprocess.run(["git", "-C", str(root), "-c", "user.name=Six Candidate Fixture", "-c", "user.email=fixture@example.invalid", "-c", "core.hooksPath=/dev/null", "commit", "-q", "--no-gpg-sign", "-m", message], check=True)
    return subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()


@pytest.fixture
def six_workspace(independent_workspace, monkeypatch):
    root = independent_workspace
    # Distinct tiny control-flow fixtures test packaging, not miner quality.
    bodies = {
        "single_precision": ("return []", "return list(problem_data)"),
        "multi_optimizer": ("result = []\n    return result", "result = []\n    for value in problem_data:\n        result.append(value)\n    return result"),
        "mixed_adaptive": ("if problem_data:\n        return []\n    return []", "result = []\n    while result:\n        result.pop()\n    return result"),
    }
    for family, spec in build.IMPLEMENTATIONS.items():
        source = root / spec["sources"][0]
        primary = minimal_source(family).replace(b"return []", bodies[family][0].encode())
        alternate = minimal_source(family).replace(b"return []", bodies[family][1].encode())
        source.write_bytes(primary + f"IMPLEMENTATION_ID = {spec['id']!r}\n".encode())
        source.with_name("alternate.py").write_bytes(alternate + f"IMPLEMENTATION_ID = {six.ALTERNATE_IDS[family]!r}\n".encode())
    for filename in ("prepare_miners.py", "prepare_six_miners.py", "review_history.py", "candidate_structure.py"):
        (root / filename).write_bytes((PRIVATE / filename).read_bytes())
    build.main()
    for family, spec in build.FAMILIES.items():
        folder = root / "miners" / spec["directory"]
        (folder / "agent_v1.py").write_bytes((folder / "agent.py").read_bytes())
        (folder / "REVIEW_Wesley_agent_v1.md").write_text("Synthetic original review for " + family + "\n")
    (root / "miners/review-candidates-v1.json").write_text('{"synthetic_original_review": true}\n')
    subprocess.run(["git", "-C", str(root), "branch", "-M", "master"], check=True)
    original = commit(root, "Record synthetic original reviewed candidates")
    monkeypatch.setattr(history, "REVIEWED_COMMIT", original)
    history.preserve()
    commit(root, "Bind synthetic source and review-preservation inputs")
    return root


def test_six_build_keeps_primary_and_historical_bytes_and_repeats_after_commit(six_workspace):
    root = six_workspace
    before = snapshot(root)
    result = six.main()
    after = snapshot(root)
    assert result["candidate_count"] == 6 and result["family_count"] == 3
    assert len({row["preflight"]["sha256"] for row in result["candidates"]}) == 6
    changed = {path for path in before if before[path] != after[path]}
    assert changed == {f"miners/{spec['directory']}/agent_v1.py" for spec in build.FAMILIES.values()}
    for row in result["candidates"]:
        assert (root / row["artifact"]).read_bytes() == (root / row["source"]["path"]).read_bytes()
    history.preserve(check=True)
    commit(root, "Record synthetic six-candidate delivery")
    assert six.main(check=True) == result
    assert six.main() == result
    assert snapshot(root) == after


def test_invalid_second_alternate_has_no_partial_writes(six_workspace):
    root = six_workspace
    path = root / "implementations/multi_optimizer/alternate.py"
    path.write_bytes(path.read_bytes().replace(b"'enabled': False", b"'enabled': True"))
    before = snapshot(root)
    with pytest.raises(ValueError, match="disable thinking"):
        six.main()
    assert snapshot(root) == before


def test_uncommitted_valid_source_cannot_claim_committed_provenance(six_workspace):
    root = six_workspace
    path = root / "implementations/single_precision/alternate.py"
    path.write_bytes(path.read_bytes() + b"\n# Uncommitted source revision.\n")
    before = snapshot(root)
    with pytest.raises(ValueError, match="committed provenance"):
        six.main()
    assert snapshot(root) == before


@pytest.mark.parametrize("binding_aliases", [False, True])
def test_renamed_copy_cannot_count_as_independent_version(six_workspace, binding_aliases):
    root = six_workspace
    family = "single_precision"
    primary = root / build.IMPLEMENTATIONS[family]["sources"][0]
    alternate = primary.with_name("alternate.py")
    if binding_aliases:
        primary.write_bytes(primary.read_bytes() + b"\nfrom decimal import Decimal as Amount\ndef scalar(value):\n    try: return Amount(value)\n    except ValueError as caught: return str(caught)\n")
        build.main()
    payload = primary.read_bytes().replace(build.IMPLEMENTATIONS[family]["id"].encode(), six.ALTERNATE_IDS[family].encode())
    if binding_aliases:
        payload = payload.replace(b"Amount", b"Quantity").replace(b"caught", b"failure")
    alternate.write_bytes(payload)
    before = snapshot(root)
    with pytest.raises(ValueError, match="structurally identical"):
        six.main()
    assert snapshot(root) == before


@pytest.mark.parametrize("link", ["symlink", "hardlink"])
def test_alternate_output_cannot_alias_preserved_baseline(six_workspace, link):
    root = six_workspace
    output = root / "miners/02_multi_optimizer/agent_v1.py"
    target = root / "miners/02_multi_optimizer/baselines/v1/agent.py"
    output.unlink()
    getattr(output, "symlink_to" if link == "symlink" else "hardlink_to")(target)
    before = snapshot(root)
    with pytest.raises(ValueError, match="symlink|single-link"):
        six.main()
    assert snapshot(root) == before


def test_local_alternate_edit_blocks_entire_rebuild(six_workspace):
    root = six_workspace
    six.main()
    path = root / "miners/01_single_precision/agent_v1.py"
    path.write_bytes(path.read_bytes() + b"\n# A local generated-file edit.\n")
    (root / "miners/03_mixed_adaptive/agent_v1.py").unlink()
    before = snapshot(root)
    with pytest.raises(ValueError, match="unrecognized local edits"):
        six.main()
    assert snapshot(root) == before


def test_replacing_manifest_hash_cannot_bless_changed_archive(six_workspace):
    root = six_workspace
    manifest_path = root / history.MANIFEST
    manifest = json.loads(manifest_path.read_bytes())
    row = manifest["files"][0]
    path = root / row["path"]
    path.write_bytes(path.read_bytes() + b"\n# Tampered original.\n")
    row.update(bytes=path.stat().st_size, sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    manifest_path.write_text(json.dumps(manifest))
    before = snapshot(root)
    with pytest.raises(ValueError, match="preservation witness was modified"):
        six.main()
    assert snapshot(root) == before


def test_check_requires_complete_delivery_without_restoring_files(six_workspace):
    before = snapshot(six_workspace)
    with pytest.raises(ValueError, match="missing or stale"):
        six.main(check=True)
    assert snapshot(six_workspace) == before


def test_active_render_prepares_changed_outputs_without_writes(six_workspace):
    root = six_workspace
    path = root / build.IMPLEMENTATIONS["single_precision"]["sources"][0]
    path.write_bytes(path.read_bytes() + b"\n# A new primary source.\n")
    before = snapshot(root)
    outputs = build.prepare_outputs(["single_precision"])
    assert outputs[root / "miners/01_single_precision/agent.py"] == path.read_bytes()
    assert snapshot(root) == before
