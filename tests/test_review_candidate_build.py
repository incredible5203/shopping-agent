"""Review snapshots must preserve provenance and never overwrite other miners."""

import importlib.util
import subprocess
import sys

import pytest

from test_independent_build import independent_workspace, snapshot
from test_submission_artifacts import PRIVATE, build
import prepare_review_miners as review


@pytest.fixture
def review_workspace(independent_workspace):
    root = independent_workspace
    for name in ("prepare_miners.py", "prepare_review_miners.py"):
        (root / name).write_bytes((PRIVATE / name).read_bytes())
    build.main()
    subprocess.run(["git", "-C", str(root), "branch", "-M", "master"], check=True)
    subprocess.run(["git", "-C", str(root), "add", "."], check=True)
    subprocess.run(["git", "-C", str(root), "-c", "user.name=Review Fixture", "-c", "user.email=fixture@example.invalid", "-c", "core.hooksPath=/dev/null", "commit", "-q", "--no-gpg-sign", "-m", "Bind synthetic review inputs"], check=True)
    return root


def test_review_build_preserves_existing_files_and_repeats_after_commit(review_workspace):
    root = review_workspace
    before = snapshot(root)
    manifest = review.main()
    after = snapshot(root)
    assert all(after[path] == payload for path, payload in before.items())
    assert set(after) - set(before) == {row["artifact"] for row in manifest["entries"]} | {"miners/review-candidates-v1.json"}
    for row in manifest["entries"]:
        assert after[row["artifact"]] == before[row["active_artifact"]]
    assert manifest["new_functional_variants"] == 0
    subprocess.run(["git", "-C", str(root), "add", "."], check=True)
    subprocess.run(["git", "-C", str(root), "-c", "user.name=Review Fixture", "-c", "user.email=fixture@example.invalid", "-c", "core.hooksPath=/dev/null", "commit", "-q", "--no-gpg-sign", "-m", "Preserve synthetic review delivery"], check=True)
    assert review.main() == manifest
    assert review.main(check=True) == manifest
    assert snapshot(root) == after


def test_stale_second_family_writes_no_review_files(review_workspace):
    root = review_workspace
    (root / "miners/02_multi_optimizer/agent.py").write_bytes(b"# Stale artifact\n")
    before = snapshot(root)
    with pytest.raises(ValueError, match="active build is stale"):
        review.main()
    assert snapshot(root) == before


def test_uncommitted_source_and_rebuilt_registry_cannot_claim_old_commit(review_workspace):
    root = review_workspace
    path = root / build.IMPLEMENTATIONS["multi_optimizer"]["sources"][0]
    path.write_bytes(path.read_bytes() + b"\n# Uncommitted update.\n")
    build.main()
    before = snapshot(root)
    with pytest.raises(ValueError, match="differs from its source commit"):
        review.main()
    assert snapshot(root) == before


@pytest.mark.parametrize("link", ["symlink", "hardlink"])
def test_review_destination_cannot_alias_frozen_baseline(review_workspace, link):
    root = review_workspace
    target = root / "miners/02_multi_optimizer/baselines/v1/agent.py"
    output = root / "miners/02_multi_optimizer/agent_v1.py"
    if link == "symlink":
        output.symlink_to(target)
    else:
        output.hardlink_to(target)
    before = snapshot(root)
    with pytest.raises(ValueError, match="symlink|single-link"):
        review.main()
    assert snapshot(root) == before


def test_changed_review_file_stops_before_writing_missing_sibling(review_workspace):
    root = review_workspace
    review.main()
    first = root / "miners/01_single_precision/agent_v1.py"
    first.write_bytes(first.read_bytes() + b"\n# Reviewer edit.\n")
    (root / "miners/03_mixed_adaptive/agent_v1.py").unlink()
    before = snapshot(root)
    with pytest.raises(ValueError, match="already has different bytes"):
        review.main()
    assert snapshot(root) == before


def test_check_requires_complete_delivery_without_writing(review_workspace):
    before = snapshot(review_workspace)
    with pytest.raises(ValueError, match="review file is missing"):
        review.main(check=True)
    assert snapshot(review_workspace) == before


@pytest.mark.parametrize("version", ["../v1", "v0", "v01", "V1", "v1.py"])
def test_invalid_version_cannot_select_another_path(version):
    with pytest.raises(ValueError, match="positive integer"):
        review.main(version)


def test_review_delivery_requires_master(review_workspace):
    root = review_workspace
    subprocess.run(["git", "-C", str(root), "switch", "-q", "-c", "refine/test"], check=True)
    before = snapshot(root)
    with pytest.raises(ValueError, match="on master"):
        review.main()
    assert snapshot(root) == before


@pytest.mark.parametrize("family", list(build.FAMILIES))
def test_delivered_review_filename_runs_actual_entrypoint_offline(family, monkeypatch, record_property):
    from test_independent_family_contracts import World, purchased_lines, run_world
    from test_mixed_round4_remediation import CartWorld, ScriptedProxy

    path = PRIVATE / "miners" / build.FAMILIES[family]["directory"] / "agent_v1.py"
    if (PRIVATE / "miners/reviewed-v1-preservation.json").exists():
        # This contract belongs to the original reviewed v1 generation.
        # The user selected the same filename for a new independent candidate;
        # execute the exact archived original, never silently change its target.
        import review_history
        archive = review_history.preserve(check=True)
        original = str(path.relative_to(PRIVATE))
        row = next(row for row in archive["files"] if row["original_path"] == original)
        path = PRIVATE / row["path"]
    else:
        assert path.read_bytes() == build.bundle(family)
    spec = importlib.util.spec_from_file_location("oro_review_v1_" + family, path)
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, module)
    spec.loader.exec_module(module)
    for key in ("INFERENCE_PROVIDER", "SANDBOX_MODEL", "ORO_MINER_MODEL_PIN"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(module.time, "sleep", lambda seconds: None)
    if family == "mixed_adaptive":
        world = CartWorld("cart_stockout")
        monkeypatch.setattr(module, "ProxyClient", lambda **options: ScriptedProxy(world))
        dialogue = module.agent_main(world.episode())
        assert world.finished and world.bought == ["b"]
        assert len(dialogue) == len(world.calls) <= 28
        assert any(call["name"] == "RemoveFromCart" and call["args"]["id"] == "a" for call in world.calls)
        requests = world.requests
    else:
        world = World(approval=True)
        proxy, _ = run_world((family, module), monkeypatch, world, record_property)
        assert world.finished and purchased_lines(world) == [{"id": "a", "sku": "", "quantity": 1}]
        assert any(call["name"] == "AskShopper" for call in world.calls)
        requests = proxy.requests
    assert requests
    assert all(request["reasoning"] == module.InferenceModelPolicy.OPENROUTER_CONTROLS[request["model"]] for request in requests)
