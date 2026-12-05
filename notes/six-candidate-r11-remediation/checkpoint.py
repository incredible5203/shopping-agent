"""Bind the R11 implementation to its original tracked bytes and authorized scope."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
import stat
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ALLOWED = {"AGENTS.md", "miners/registry.json", "miners/six-candidates.json",
           "prepare_miners.py", "prepare_six_miners.py",
           "tests/test_mixed_alternate_contracts.py", "tests/test_single_r10_remediation.py",
           "tests/test_mixed_r10_remediation.py", "tests/test_mixed_r8_remediation.py",
           "tests/test_mixed_specialization_common.py", "tests/test_multi_r8_remediation.py"}
FAMILIES = (("single_precision", "01_single_precision"),
            ("multi_optimizer", "02_multi_optimizer"),
            ("mixed_adaptive", "03_mixed_adaptive"))
for family, folder in FAMILIES:
    ALLOWED.update(f"implementations/{family}/{name}" for name in ("agent.py", "alternate.py"))
    ALLOWED.update(f"miners/{folder}/{name}" for name in ("agent.py", "agent_v1.py", "README.md", "registry.json"))


def git(*args, cwd=ROOT):
    return subprocess.check_output(["git", "-C", str(cwd), *args])


def sha(data):
    return hashlib.sha256(data).hexdigest()


def identity(data):
    tree = ast.parse(data.decode("utf-8"))
    policy = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "InferenceModelPolicy")
    name = next(n.value.value for n in tree.body if isinstance(n, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == "IMPLEMENTATION_ID" for t in n.targets))
    return name, sha(ast.dump(policy, include_attributes=False).encode())


def before():
    assert not git("diff", "--name-only").strip() and not git("diff", "--cached", "--name-only").strip()
    head = git("rev-parse", "HEAD").decode().strip()
    assert head == "bad55bbd62fc98a6bafa5fb9f83c62b678606612"
    rows = []
    for entry in git("ls-files", "--stage", "-z").decode().split("\0"):
        if not entry:
            continue
        metadata, name = entry.split("\t", 1)
        mode, blob, stage = metadata.split()
        assert stage == "0"
        data = (ROOT / name).read_bytes()
        assert hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest() == blob
        rows.append({"path": name, "git_blob": blob, "mode": mode, "bytes": len(data), "sha256": sha(data)})
    targets = []
    for row in json.loads((ROOT / "miners/six-candidates.json").read_text())["candidates"]:
        source, artifact = row["source"]["path"], row["artifact"]
        data = (ROOT / source).read_bytes()
        assert data == (ROOT / artifact).read_bytes()
        name, policy = identity(data)
        targets.append({"source": source, "artifact": artifact, "identity": name,
                        "sha256": sha(data), "bytes": len(data), "model_policy_ast_sha256": policy})
    public = ROOT.parents[1] / "public/oro"
    record = {"starting_commit": head, "original_files": rows, "targets": targets,
              "public_head": git("rev-parse", "HEAD", cwd=public).decode().strip(),
              "authorized_plan": "notes/six-candidate-r11-update-plan.md",
              "specification_migration": "The authorized same-source monetary answer contract; concrete expectation migrations and any corrected conflict inventory are documented separately."}
    with (HERE / "before.json").open("x") as handle:
        json.dump(record, handle, indent=2)
        handle.write("\n")
    print(json.dumps({"original_files": len(rows), "targets": len(targets), "starting_commit": head}))


def final(record_output):
    initial = json.loads((HERE / "before.json").read_text())
    changed = []
    for row in initial["original_files"]:
        path = ROOT / row["path"]
        data = path.read_bytes()
        mode = "100755" if path.stat().st_mode & stat.S_IXUSR else "100644"
        if sha(data) != row["sha256"] or mode != row["mode"]:
            assert row["path"] in ALLOWED, "Protected original changed: " + row["path"]
            changed.append(row["path"])
    for name in ("prepare_miners.py", "prepare_six_miners.py"):
        expected = git("show", initial["starting_commit"] + ":" + name).decode()
        for prefix in ("single_precision.verification_fsm.", "multi_optimizer.constraint_table.", "mixed_adaptive.orchestrator."):
            expected = expected.replace(prefix + "v14", prefix + "v15")
        for prefix in ("single_precision.obligation_graph.", "multi_optimizer.basket_frontier.", "mixed_adaptive.transaction_workflow."):
            expected = expected.replace(prefix + "v12", prefix + "v13")
        assert (ROOT / name).read_text() == expected, "Unexpected builder change: " + name
    name = "tests/test_mixed_alternate_contracts.py"
    expected = git("show", initial["starting_commit"] + ":" + name).decode().replace(
        "mixed_adaptive.transaction_workflow.v12", "mixed_adaptive.transaction_workflow.v13")
    assert (ROOT / name).read_text() == expected
    name = "tests/test_single_r10_remediation.py"
    expected = git("show", initial["starting_commit"] + ":" + name).decode()
    old = '    assert not world.purchases\n    assert world.reply_count == 1\n'
    new = '    assert bool(world.purchases) is (response == "At most 100 credits.")\n    assert world.reply_count == (2 if response == "At most 100 credits." else 1)\n'
    assert expected.count(old) == 1
    assert (ROOT / name).read_text() == expected.replace(old, new)
    name = "tests/test_mixed_r10_remediation.py"
    expected = git("show", initial["starting_commit"] + ":" + name).decode()
    expected = expected.replace("('at most 30 credits',29), # no withdrawal of the unknown source relation",
                                "('at most 30 credits',29), # registered same-source relation; consent remains separate")
    old = "    assert not world.bought,(world.calls,questions)\n    assert questions and not questions[0][0].startswith('May I buy'),questions\n"
    new = "    assert bool(world.bought) is (answer=='at most 30 credits'),(world.calls,questions)\n    if world.bought:\n        assert len(questions)==2 and questions[-1][0].startswith('May I buy'),questions\n    assert questions and not questions[0][0].startswith('May I buy'),questions\n"
    assert expected.count(old) == 1
    assert (ROOT / name).read_text() == expected.replace(old, new)
    migrations = {
        "tests/test_mixed_r8_remediation.py": (
            "    assert result['bought']==['a'],result\n    assert len(result['questions'])<=3,result\n    if len(result['questions'])>1:\n",
            "    # R11 retains the bare appraisal's unknown argument; this actual shopper\n    # explicitly refuses its exact withdrawal. A meaning vote cannot erase it.\n    retained=text=='Ah, nice — yes, buy it.'\n    assert result['bought']==([] if retained else ['a']),result\n    assert len(result['questions'])<=3,result\n    if retained:\n        assert any('withdraw exactly these unresolved arguments' in q['message'] and q['reply']=='No, keep that condition.' for q in result['questions']),result\n    elif len(result['questions'])>1:\n"),
        "tests/test_mixed_specialization_common.py": (
            "    assert result['bought']==['a'],result\n    if len(result['questions'])>1:\n",
            "    # R11's exact-source argument protocol supersedes these twelve old positive\n    # expectations: the scripted shopper says No to actual scoped withdrawal.\n    retained=first in {'Fantastic — get that one for me.','Cool, sounds like the one.'}\n    assert result['bought']==([] if retained else ['a']),result\n    if retained:\n        assert any('withdraw exactly these unresolved arguments' in q['message'] and q['reply']=='No, keep that condition.' for q in result['questions']),result\n    elif len(result['questions'])>1:\n")}
    migrations["tests/test_multi_r8_remediation.py"] = (
        "        assert 'meaning' in world.messages[1].lower()\n        assert world.messages[-1].startswith('May I buy')\n        assert not any('withdraw' in q.lower() for q in world.messages)\n",
        "        assert world.messages[-1].startswith('May I buy')\n        if first=='Ah, nice — yes, buy it.':\n            # R11 asks actual scoped withdrawal; these scripted answers grant\n            # that authority. They still cannot grant purchase permission.\n            assert first in world.messages[1] and 'withdraw' in world.messages[1].lower()\n            assert any(scope in world.messages[1] for scope in ('unresolved additional selection arguments','exact unresolved selection cells'))\n        else:\n            assert 'meaning' in world.messages[1].lower()\n            assert not any('withdraw' in q.lower() for q in world.messages)\n")
    for name, (old, new) in migrations.items():
        expected = git("show", initial["starting_commit"] + ":" + name).decode()
        assert expected.count(old) == 1, name
        assert (ROOT / name).read_text() == expected.replace(old, new), name
    assert (ROOT / "AGENTS.md").read_bytes().startswith(git("show", initial["starting_commit"] + ":AGENTS.md"))
    targets = []
    for row in initial["targets"]:
        source, artifact = ROOT / row["source"], ROOT / row["artifact"]
        data = source.read_bytes()
        assert data == artifact.read_bytes() and 0 < len(data) < 900000
        name, policy = identity(data)
        assert name == row["identity"].rsplit(".", 1)[0] + (".v13" if source.name == "alternate.py" else ".v15")
        assert policy == row["model_policy_ast_sha256"], "Model policy changed: " + row["source"]
        targets.append({"source": row["source"], "artifact": row["artifact"], "identity": name,
                        "bytes": len(data), "sha256": sha(data), "model_policy_ast_sha256": policy})
    public = ROOT.parents[1] / "public/oro"
    assert git("rev-parse", "HEAD", cwd=public).decode().strip() == initial["public_head"]
    assert not git("status", "--porcelain", cwd=public).strip()
    assert git("branch", "--show-current").decode().strip() == "master"
    report = {"starting_commit": initial["starting_commit"], "head": git("rev-parse", "HEAD").decode().strip(),
              "original_files_checked": len(initial["original_files"]), "authorized_original_changes": sorted(changed),
              "all_six_source_artifact_bytes_equal": True, "public_reference_clean_and_pinned": True, "targets": targets}
    if record_output:
        with (HERE / "final-checkpoint.json").open("x") as handle:
            json.dump(report, handle, indent=2)
            handle.write("\n")
    print(json.dumps(report))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("before", "final"))
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    before() if args.stage == "before" else final(args.record)
