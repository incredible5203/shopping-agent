"""Verify R19 input preservation, registries, policies, native deltas and identities.

Adapted from the R18 checkpoint for the R19 X family (plan sections 0, 4, 6, 7
and 8, decisions D1, D2 and D7). Stages:

- ``source``: the checks below on the working tree;
- ``final``: the same, and every X source equals its built artifact (X0
  ``agent.py``, X1 ``agent_v1.py`` and, once ``x2.py`` exists, X2
  ``agent_v2.py``), with the builders carrying X2's identity.

Checks:

1. ``before.json`` equals the Git tree of the R19 freeze commit, and every
   original tracked file is unchanged except an authorised change:
   - the X sources, their built artifacts and the mixed-family and global
     build manifests (the S and M manifest rows unchanged);
   - the builders, with the S and M identity literals unchanged and each X
     identity literal equal to its source's identity;
   - append-only records (AGENTS.md as in R18, and this round's remediation
     record), and the append-only paid-run ledger and real-output baseline;
   - R19 tooling revisions (the paid runners and the pre-check), reported;
   - tests, only as their Git witness plus the transforms of the three R19
     registries (approved, frozen-fixture and post-freeze), replayed in that
     order; a witness of an original file must hold the freeze bytes;
   - the fork track (``forks/`` and its records), which runs independently,
     and committed changes by another operator, both reported.
2. S0, S1, M0 and M1 sources and artifacts are byte-identical to their R18
   heads (SHA-256 in ``before.json``), and no file is added to their
   implementation or miner folders.
3. X model-policy ASTs change only for ``model-policy-deltas.json`` sources.
4. Protected native-method ASTs change only through an exact entry in
   ``native-method-deltas.json`` (before/after AST SHA-256); stale entries
   fail.
5. Identities follow ``identities.json``: unchanged bytes keep the starting
   identity; changed bytes and X2 carry the final identity, which is the
   planned identity advanced through the ``advances`` list.
6. Strict UTF-8 sizes: every X source and artifact below 900,000 bytes (the
   builder's preflight). The plan's per-slot planning limits (X0 880,000,
   section 4.1; X2 600,000, section 4.3) are reported only, under decision
   D16 (December 9, 2026): R19's size allocations are planning aids.

The public reference checkout has a different owner, so its read-only Git
calls scope ``safe.directory`` to that invocation.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
IMPLEMENTER_AUTHORS = {"godking29"}   # the R19 builder (Wesley); another author's committed change is "other operator"
X_SLOTS = {   # slot -> (source, artifact, strict size limit in bytes)
    "X0": ("implementations/mixed_adaptive/agent.py", "miners/03_mixed_adaptive/agent.py", 880000),
    "X1": ("implementations/mixed_adaptive/alternate.py", "miners/03_mixed_adaptive/agent_v1.py", 900000),
    "X2": ("implementations/mixed_adaptive/x2.py", "miners/03_mixed_adaptive/agent_v2.py", 600000),
}
ALLOCATION = {"X0": 60000, "X1": 120000}   # plan sections 4.1 and 4.2 net growth (KB read as 1,000 bytes); reported
BUILDERS = ("prepare_miners.py", "prepare_six_miners.py")
X_BUILD_OUTPUTS = {"miners/03_mixed_adaptive/agent.py", "miners/03_mixed_adaptive/agent_v1.py",
                   "miners/03_mixed_adaptive/README.md", "miners/03_mixed_adaptive/registry.json"}
MANIFESTS = ("miners/registry.json", "miners/six-candidates.json")
FROZEN_FAMILIES = ("single_precision", "multi_optimizer")
FROZEN_FOLDERS = ("implementations/single_precision/", "implementations/multi_optimizer/",
                  "miners/01_single_precision/", "miners/02_multi_optimizer/")
APPEND_ONLY = ("AGENTS.md", "notes/six-candidate-r19-remediation.md")
PAID = "notes/submissions/r19-paid-eval-2026-12-08/"
LEDGER = PAID + "cycle-ledger.json"
REAL_BASELINE = "notes/six-candidate-r19-remediation/real-output-baseline.json"
TOOLING = (PAID + "paid_eval.py", PAID + "mixed_paid.py", "notes/six-candidate-r19-remediation/precheck.py")
FORK_TRACK = ("forks/", "notes/submissions/fork-", "notes/fork-similarity-calibration/")


def git(*args, cwd=ROOT):
    return subprocess.check_output(["git", "-c", "safe.directory=" + str(cwd), "-C", str(cwd), *args])


def show(commit, path):
    return git("show", commit + ":" + path)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load(name):
    return json.loads((HERE / name).read_text())


def transform(text, row):
    if row.get("function"):
        node = next(n for n in ast.walk(ast.parse(text)) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                    and n.name == row["function"])
        lines = text.splitlines(keepends=True)
        body = "".join(lines[node.lineno-1:node.end_lineno])
        assert body.count(row["old"]) == 1, row
        return "".join(lines[:node.lineno-1]) + body.replace(row["old"], row["new"]) + "".join(lines[node.end_lineno:])
    assert text.count(row["old"]) == 1, row
    return text.replace(row["old"], row["new"])


def identity(tree):
    values = [ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
              and any(isinstance(t, ast.Name) and t.id == "IMPLEMENTATION_ID" for t in n.targets)]
    assert len(values) == 1, "exactly one IMPLEMENTATION_ID"
    return values[0]


def definitions(tree, prefix=""):
    result = {}
    for node in tree.body:
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            name = prefix + node.name
            result[name] = node
            if isinstance(node, ast.ClassDef):
                result.update(definitions(node, name + "."))
    return result


def ast_sha(node):
    return sha(ast.dump(node, include_attributes=False).encode())


def literal_count(text, value):
    return len(re.findall(re.escape(value) + r"(?![0-9A-Za-z_])", text))


def version(value):
    prefix, _, tail = value.rpartition(".")
    assert re.fullmatch(r"v[0-9]+", tail), value
    return prefix, int(tail[1:])


def file_state(path):
    """(bytes, git blob, mode) of a working-tree path, or None when it is absent."""
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    if stat.S_ISLNK(info.st_mode):
        data, mode = os.readlink(path).encode(), "120000"
    else:
        assert stat.S_ISREG(info.st_mode), path
        data = path.read_bytes()
        mode = "100755" if info.st_mode & 0o111 else "100644"
    return len(data), hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest(), mode


def verify_inventory(before):
    """before.json must be the exact Git tree, X targets and frozen engines of its freeze commit."""
    freeze = before["freeze_commit"]
    files = []
    for line in git("ls-tree", "-r", "-l", "--full-tree", freeze).decode().splitlines():
        meta, path = line.split("\t", 1)
        mode, kind, blob, size = meta.split()
        files.append({"path": path, "mode": mode, "git_blob": blob, "bytes": int(size)})
    assert files == before["original_files"], "before.json does not match the freeze tree"
    for row in before["x_targets"]:
        assert sha(show(freeze, row["source"])) == row["sha256"] and sha(show(freeze, row["artifact"])) == row["artifact_sha256"]
    for row in before["frozen_engines"]:
        assert sha(show(freeze, row["source"])) == row["source_sha256"], row["slot"]
        assert sha(show(freeze, row["artifact"])) == row["artifact_sha256"], row["slot"]
        assert show(row["source_r18_head_commit"], row["source"]) == show(freeze, row["source"]), row["slot"]
        assert show(row["artifact_r18_head_commit"], row["artifact"]) == show(freeze, row["artifact"]), row["slot"]


def registry_rows(before, approved, frozen, revisions):
    """path -> (witness, rows in replay order); approved, then frozen-fixture, then post-freeze rows."""
    originals = {row["path"] for row in before["original_files"]}
    fixtures = set().union(*map(set, before["frozen_fixtures"].values()))
    r19_tests = set(before["frozen_fixtures"]["r19_freeze"])
    plan = {}
    for row in approved["transforms"]:
        assert row["path"].startswith("tests/") and row["path"] in originals and row["path"] not in r19_tests, row["path"]
        assert row.get("adjudication_id", "").startswith("R19-T"), row["path"]
        plan.setdefault(row["path"], []).append((row.get("witness_commit") or approved["witness_commit"], row))
    for row in frozen["transforms"]:
        assert row["path"] in fixtures, "Not a frozen fixture: " + row["path"]
        assert row["kind"] == "frozen_fixture_defect" and row.get("adjudication_id", "").startswith("R19-F"), row["path"]
        plan.setdefault(row["path"], []).append((row["freeze_witness"], row))
    for row in revisions["revisions"]:
        assert row["path"].startswith("tests/") and (row["path"] in r19_tests or row["path"] not in originals), row["path"]
        plan.setdefault(row["path"], []).append((row["witness_commit"], row))
    ids = [row["adjudication_id"] for row in approved["transforms"] + frozen["transforms"]]
    assert len(ids) == len(set(ids)), "duplicate adjudication id"
    result = {}
    for path, rows in plan.items():
        witnesses = {witness for witness, _ in rows}
        assert len(witnesses) == 1, ("one witness per path", path, witnesses)
        result[path] = (witnesses.pop(), [row for _, row in rows])
    return result


def verify_replays(before, replays):
    blobs = {row["path"]: row["git_blob"] for row in before["original_files"]}
    report = []
    for path, (witness, rows) in sorted(replays.items()):
        git("merge-base", "--is-ancestor", witness, "HEAD")
        if path in blobs:
            assert git("rev-parse", witness + ":" + path).decode().strip() == blobs[path], "Witness is not the freeze bytes: " + path
        expected = show(witness, path).decode()
        for row in rows:
            expected = transform(expected, row)
        current = (ROOT / path).read_text()
        assert current == expected, "Unrecorded test change: " + path
        report.append({"path": path, "witness": witness, "transforms": len(rows), "sha256": sha(current.encode())})
    return report


def verify_builders(freeze, before, x_identities):
    """Builders may change for X2 and X identities only: S/M literals unchanged, X literals follow their sources."""
    frozen_ids = [row["source_identity"] for row in before["frozen_engines"]]
    start = {row["slot"]: row["identity"] for row in before["x_targets"]}
    report = []
    for name in BUILDERS:
        old, new = show(freeze, name).decode(), (ROOT / name).read_text()
        for value in frozen_ids:
            assert literal_count(new, value) == literal_count(old, value), ("Frozen identity changed in builder", name, value)
        for slot, value in start.items():
            count, current = literal_count(old, value), x_identities[slot]
            if current != value:
                assert literal_count(new, value) == 0 and literal_count(new, current) == count, ("Builder identity", name, slot)
            else:
                assert literal_count(new, value) == count, ("Builder identity", name, slot)
        report.append({"path": name, "changed": old != new, "sha256": sha(new.encode())})
    return report


def verify_manifests(freeze):
    """The global build manifests may change only outside their S and M rows."""
    for name in MANIFESTS:
        old, new = json.loads(show(freeze, name)), json.loads((ROOT / name).read_text())
        if name == "miners/registry.json":
            pick = lambda record: ([row for row in record["entries"] if row["family"] in FROZEN_FAMILIES],
                                   {family: record["implementations"][family] for family in FROZEN_FAMILIES})
        else:
            pick = lambda record: [row for row in record["candidates"] if row["family"] in FROZEN_FAMILIES]
        assert pick(new) == pick(old), "Frozen S/M manifest rows changed: " + name


def verify_append_only(freeze, path):
    return (ROOT / path).read_bytes().startswith(show(freeze, path))


def verify_structured(freeze, path):
    old, new = json.loads(show(freeze, path)), json.loads((ROOT / path).read_text())
    if path == LEDGER:
        lists, maps = ("runs",), ()
    else:
        lists, maps = ("additions", "adjudications"), ("episodes", "groups", "inputs")
    for key, value in old.items():
        if key in lists:
            assert new[key][:len(value)] == value, ("Append-only list rewritten", path, key)
        elif key in maps:
            assert all(new[key].get(k) == v for k, v in value.items()), ("Append-only map rewritten", path, key)
        else:
            assert new.get(key) == value, ("Frozen record field changed", path, key)
    return True


RULES_DOCUMENT = "AGENTS.md"


def verify_rules_document(freeze, path):
    """AGENTS.md is the rule document. Its owner (Kevin, another operator) edits it anywhere; the implementer only
    adds. Every line an implementer commit removes must have been added earlier by an implementer commit, so the
    implementer never rewrites another operator's rule text. Added on December 9, 2026, after Kevin restructured
    the rules mid-file (the earlier append-only test assumed nobody else edits the file)."""
    commits = git("log", "--reverse", "--format=%H %an", freeze + "..HEAD", "--", path).decode().split("\n")
    own_added, report = [], []
    for line in filter(None, commits):
        commit, author = line.split(" ", 1)
        diff = git("show", "--format=", "--unified=0", commit, "--", path).decode(errors="replace").split("\n")
        added = [d[1:] for d in diff if d.startswith("+") and not d.startswith("+++")]
        removed = [d[1:] for d in diff if d.startswith("-") and not d.startswith("---")]
        if author in IMPLEMENTER_AUTHORS:
            foreign = [text for text in removed if text.strip() and text not in own_added]
            assert not foreign, ("Implementer rewrote rule text", commit, foreign[:3])
            own_added.extend(added)
        report.append({"commit": commit[:12], "author": author, "added": len(added), "removed": len(removed)})
    return {"path": path, "rules_document": True, "commits": report}


def other_operator(freeze, path):
    authors = set(git("log", "--format=%an", freeze + "..HEAD", "--", path).decode().split("\n")) - {""}
    assert authors and not authors & IMPLEMENTER_AUTHORS, "Protected original changed: " + path
    assert not git("status", "--porcelain", "--", path).strip(), "Uncommitted protected change: " + path
    return {"path": path, "authors": sorted(authors)}


def verify_identities(identities, before):
    current = dict(identities["planned"])
    for advance in identities["advances"]:
        assert set(advance["from"]) == set(advance["to"]) and advance.get("reason"), advance
        for slot, value in advance["from"].items():
            assert current[slot] == value, ("Advance does not follow", slot, value)
            (old_prefix, old), (new_prefix, new) = version(value), version(advance["to"][slot])
            assert old_prefix == new_prefix and new > old, advance
            current[slot] = advance["to"][slot]
    assert current == identities["final"], "final identities are not planned + advances"
    for row in before["x_targets"]:
        start = identities["starting"][row["slot"]]
        assert (start["source"], start["identity"], start["sha256"]) == (row["source"], row["identity"], row["sha256"])
        assert version(identities["final"][row["slot"]])[0] == version(row["identity"])[0]
        assert version(identities["final"][row["slot"]])[1] > version(row["identity"])[1]
    assert identities["frozen"] == {row["slot"]: row["source_identity"] for row in before["frozen_engines"]}


def protected_methods(before, native):
    result = {}
    for row in before["x_targets"]:
        for name, digest in row["native_policy_asts"].items():
            result[(row["source"], name)] = digest
    for row in native.get("declared_protected_methods", []):
        git("merge-base", "--is-ancestor", row["declared_commit"], "HEAD")
        assert (row["source"], row["method"]) not in result and row.get("reason"), row
        result[(row["source"], row["method"])] = row["ast_sha256"]
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("source", "final"))
    parser.add_argument("--record", action="store_true")
    parser.add_argument("--output")
    args = parser.parse_args()
    before = load("before.json")
    freeze = before["freeze_commit"]
    approved, frozen = load("approved-test-transforms.json"), load("frozen-fixture-transforms.json")
    revisions, native = load("post-freeze-test-revisions.json"), load("native-method-deltas.json")
    model_policy, identities = load("model-policy-deltas.json"), load("identities.json")
    for record in (approved, frozen, revisions, native, model_policy, identities):
        assert record["freeze_commit"] == freeze
    git("merge-base", "--is-ancestor", freeze, "HEAD")
    verify_inventory(before)
    verify_identities(identities, before)
    authorised_policy = set(model_policy["authorized_sources"])
    assert authorised_policy <= {source for source, _, _ in X_SLOTS.values()}, "Only X sources may change their model policy"

    # 1-6 per X engine: size, identity, model policy and protected native methods.
    protected = protected_methods(before, native)
    deltas = {(row["source"], row["method"]): row for row in native["deltas"]}
    assert len(deltas) == len(native["deltas"]), "one delta per method"
    assert set(deltas) <= set(protected), "Delta for an unprotected method"
    start = {row["slot"]: row for row in before["x_targets"]}
    targets, policy_changed, native_changed, x_identities = [], [], [], {}
    for slot, (source, artifact, limit) in X_SLOTS.items():
        path = ROOT / source
        if slot not in start and not path.exists():
            assert not (ROOT / artifact).exists(), "Artifact without source: " + artifact
            targets.append({"slot": slot, "source": source, "present": False})
            continue
        data = path.read_bytes()
        assert 0 < len(data) < 900000, ("Size limit", slot, len(data), 900000)
        tree = ast.parse(data.decode("utf-8", errors="strict"))
        nodes = definitions(tree)
        policies = [n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "InferenceModelPolicy"]
        assert len(policies) == 1, ("exactly one top-level InferenceModelPolicy", slot)
        policy_sha = ast_sha(policies[0])
        before_row = start.get(slot)
        if before_row is None or policy_sha != before_row["model_policy_ast_sha256"]:
            assert source in authorised_policy, "Model policy changed: " + source
            policy_changed.append({"slot": slot, "source": source, "current": policy_sha,
                                   "before": before_row and before_row["model_policy_ast_sha256"]})
        for (owner, name), digest in protected.items():
            if owner != source:
                continue
            assert name in nodes, ("Protected method missing", source, name)
            current = ast_sha(nodes[name])
            row = deltas.get((source, name))
            if row is not None:
                assert row["before_ast_sha256"] == digest, ("Delta before hash is not the witness", source, name)
                assert row["after_ast_sha256"] == current, ("Stale native-method delta", source, name)
                assert current != digest, ("Delta recorded for an unchanged method", source, name)
                assert row.get("reason") and row.get("evidence"), ("Delta without reason or evidence", source, name)
                native_changed.append({"source": source, "method": name, "before": digest, "current": current,
                                       "reason": row["reason"]})
            else:
                assert current == digest, ("Unrecorded native method change", source, name)
        found = identity(tree)
        unchanged = before_row is not None and sha(data) == before_row["sha256"]
        expected = before_row["identity"] if unchanged else identities["final"][slot]
        assert found == expected, ("Identity", slot, found, expected)
        x_identities[slot] = found
        built = ROOT / artifact
        if args.stage == "final":
            assert built.exists() and data == built.read_bytes(), "Generated source mismatch: " + artifact
        row = {"slot": slot, "source": source, "artifact": artifact, "identity": found, "bytes": len(data),
               "size_limit": 900000, "planning_limit": limit, "within_planning_limit": len(data) < limit,
               "sha256": sha(data), "model_policy_ast_sha256": policy_sha,
               "unchanged_from_freeze": unchanged, "artifact_equals_source": built.exists() and data == built.read_bytes()}
        if before_row is not None:
            row["net_growth_bytes"] = len(data) - before_row["bytes"]
            row["within_allocation"] = row["net_growth_bytes"] <= ALLOCATION[slot]
        targets.append(row)
    for (source, name) in protected:
        assert source in {s for s, _, _ in X_SLOTS.values()}, source
    present = {row["slot"] for row in targets if row.get("present", True)}
    assert {source for (source, _) in deltas} <= {X_SLOTS[slot][0] for slot in present}

    # 2. S and M are frozen: sources and artifacts byte-identical to their R18 heads, no new files.
    frozen_engines = []
    for row in before["frozen_engines"]:
        assert sha((ROOT / row["source"]).read_bytes()) == row["source_sha256"], "Frozen source changed: " + row["source"]
        assert sha((ROOT / row["artifact"]).read_bytes()) == row["artifact_sha256"], "Frozen artifact changed: " + row["artifact"]
        frozen_engines.append({"slot": row["slot"], "source_sha256": row["source_sha256"], "source_identity": row["source_identity"],
                               "artifact_sha256": row["artifact_sha256"], "artifact_identity": row["artifact_identity"]})
    originals = {row["path"] for row in before["original_files"]}
    present_files = set(git("ls-files", "--cached", "--others", "--exclude-standard", "--", *FROZEN_FOLDERS).decode().splitlines())
    added = sorted(present_files - originals)
    assert not added, ("New file in a frozen S/M folder", added)

    # 1. Original files.
    replays = registry_rows(before, approved, frozen, revisions)
    replay_report = verify_replays(before, replays)
    builder_report = verify_builders(freeze, before, x_identities)
    verify_manifests(freeze)
    x_paths = {source for source, _, _ in X_SLOTS.values()} | X_BUILD_OUTPUTS | set(MANIFESTS) | set(BUILDERS)
    changed, appended, structured, tooling, forks, other = [], [], [], [], [], []
    for row in before["original_files"]:
        path = row["path"]
        state = file_state(ROOT / path)
        if state == (row["bytes"], row["git_blob"], row["mode"]):
            continue
        if state is not None and path in x_paths:
            changed.append(path)
        elif state is not None and path in replays:
            changed.append(path)
        elif state is not None and path in APPEND_ONLY and verify_append_only(freeze, path):
            appended.append(path)
        elif state is not None and path == RULES_DOCUMENT:
            appended.append(verify_rules_document(freeze, path))
        elif state is not None and path in (LEDGER, REAL_BASELINE) and verify_structured(freeze, path):
            structured.append(path)
        elif state is not None and path in TOOLING:
            tooling.append({"path": path, "freeze_sha256": sha(show(freeze, path)),
                            "current_sha256": sha((ROOT / path).read_bytes())})
        elif path.startswith(FORK_TRACK):
            forks.append({"path": path, "present": state is not None})
        else:
            other.append(other_operator(freeze, path))
    if args.stage == "final" and "X2" in present:
        x2_id = x_identities["X2"]
        assert any(literal_count((ROOT / name).read_text(), x2_id) for name in BUILDERS), "No builder carries X2's identity"

    public = ROOT.parents[1] / "public/oro"
    public_head = git("rev-parse", "HEAD", cwd=public).decode().strip()
    if public_head != before["public_reference"]:
        # The owner of the public reference may fast-forward it; the pinned commit must stay an ancestor and the
        # commits in between are reported (the owner's update of December 10, 2026 brought validator 77916de).
        git("merge-base", "--is-ancestor", before["public_reference"], public_head, cwd=public)
    public_advanced = git("log", "--format=%h %s", before["public_reference"] + ".." + public_head, cwd=public).decode().splitlines()
    assert not git("status", "--porcelain", cwd=public).strip()
    assert git("branch", "--show-current").decode().strip() == "master"
    bound = ("before.json", "approved-test-transforms.json", "frozen-fixture-transforms.json", "post-freeze-test-revisions.json",
             "native-method-deltas.json", "model-policy-deltas.json", "identities.json", "checkpoint.py")
    result = {"freeze_commit": freeze, "head": git("rev-parse", "HEAD").decode().strip(), "stage": args.stage,
              "public_reference_head": public_head, "public_reference_advanced": public_advanced,
              "original_files_checked": len(before["original_files"]),
              "authorized_original_changes": sorted(changed), "append_only_records_extended": appended,
              "append_only_structured_records_extended": structured, "r19_tooling_revisions": tooling,
              "fork_track_changes": forks, "other_operator_committed_changes": other,
              "registry_replays": replay_report, "builders": builder_report,
              "adjudicated_frozen_fixture_corrections": [row["adjudication_id"] for row in frozen["transforms"]],
              "approved_test_transforms": [row["adjudication_id"] for row in approved["transforms"]],
              "post_freeze_test_revisions": len(revisions["revisions"]),
              "frozen_engines_byte_identical": frozen_engines,
              "model_policy_asts_unchanged_except_authorized": True, "authorized_model_policy_changes": policy_changed,
              "native_policy_asts_unchanged_except_recorded": True, "recorded_native_method_deltas": native_changed,
              "identities": {"final": identities["final"], "current": x_identities, "advances": len(identities["advances"])},
              "all_x_source_artifact_bytes_equal": args.stage == "final",
              "public_reference_clean_and_pinned": True, "targets": targets,
              "bound_sha256": {name: sha((HERE / name).read_bytes()) for name in bound}}
    if args.record:
        output = HERE / (args.output or (args.stage + "-checkpoint.json"))
        assert output.resolve().is_relative_to(HERE)
        with output.open("x") as handle:
            json.dump(result, handle, indent=2)
            handle.write("\n")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
