"""Seal or verify final R17 delivery records after every mandatory gate passes.

Adapted from the R16 task-scoped seal. The paired gates compare the reviewed
e8bb2e5b delivery (bound to its exact sources at 4519e72f) with the final
committed sources over the whole-directory selection plus assessment replays
(`paired`) and the audited historical corpus (`historical`). Every
adjudication-required record, including console-only replay changes, needs an
independent verdict with no genuine lost completion, wrong order or unresolved
item. R17 keeps the explicit scan showing no unchanged wrong or
unsafe order by the current candidates, which the change-only comparison
cannot flag. R17 also requires the unchanged matrix against its 537/576
reference and a separately bound current control run on the e8bb2e5b bytes.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUTPUT = HERE / "records-manifest.json"
CONTROL = "4519e72f1e828ad25611236f70bf51d948204091"
CONTROL_ARTIFACTS = "e8bb2e5b"
ARTIFACTS = {f"implementations/{family}/{name}": f"miners/{folder}/{target}" for family, folder in
             (("single_precision", "01_single_precision"), ("multi_optimizer", "02_multi_optimizer"),
              ("mixed_adaptive", "03_mixed_adaptive"))
             for name, target in (("agent.py", "agent.py"), ("alternate.py", "agent_v1.py"))}
SOURCES = [f"implementations/{family}/{name}" for family in ("single_precision", "multi_optimizer", "mixed_adaptive")
           for name in ("agent.py", "alternate.py")]
BLOCKING = {"genuine_lost_completion", "wrong_order", "unresolved"}


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


def sha(data):
    return hashlib.sha256(data).hexdigest()


def raw(path):
    """Return uncompressed bytes of a raw paired record (stored plain or as deterministic gzip)."""
    if path.exists():
        return path.read_bytes()
    return gzip.decompress(path.with_name(path.name + ".gz").read_bytes())


def check_trees(manifest):
    """Control must be 4519e72f and current must be a commit whose six sources equal the final bytes."""
    final = {name: sha((ROOT / name).read_bytes()) for name in SOURCES}
    assert manifest["control_commit"] == CONTROL, "Control tree is not 4519e72f"
    for source, artifact in ARTIFACTS.items():
        assert git("show", CONTROL + ":" + source) == git("show", CONTROL_ARTIFACTS + ":" + artifact), source
    origin = manifest["current_sources_from"]
    assert origin.startswith("git objects at "), "Current tree was not bound to committed sources"
    commit = origin.rsplit(" ", 1)[1]
    assert {name: sha(git("show", commit + ":" + name)) for name in SOURCES} == final, "Current tree is not the final sources"
    if "trees" in manifest:
        assert {k: v["sha256"] for k, v in manifest["trees"]["current"]["sources"].items()} == final


def check_adjudication(name, flagged):
    record = json.loads((HERE / "adjudication" / name).read_text())
    # Paired test/replay verdicts are per (node, episode index); historical
    # verdicts are per invocation key with episode index -1.
    verdicts = {(row["node"], row.get("episode_index", -1)): row["verdict"] for row in record["records"]}
    assert set(verdicts) == flagged, ("Adjudication coverage mismatch", name, len(verdicts), len(flagged))
    assert not BLOCKING & set(verdicts.values()), ("Blocking verdict remains", name)
    return len(verdicts)


def validate():
    initial = json.loads((HERE / "before.json").read_text())
    authority = json.loads((HERE / "delivery-gates.json").read_text())
    comparison_path = (HERE / authority.pop("matrix_comparison")).resolve()
    authority_scan = authority.pop("unchanged_unsafe_scan")
    assert "/" not in authority_scan
    assert comparison_path.is_relative_to(HERE)
    required = {"source", "artifact-suite", "delivery", "structure", "history", "build", "matrix",
                "matrix-control", "paired", "historical", "archive"}
    assert set(authority) == required
    checks = {}
    for role, name in authority.items():
        record = json.loads((HERE / name).read_text())
        assert record["returncode"] == 0 and record["before"] == record["after"], role
        for relative, digest in record["before"].items():
            path = ROOT / relative
            # run_check binds every *.py under this directory as a superset.
            # No gate executes the sealing script; it was scoped to this task
            # (another operator commits in the same checkout) after the final
            # gates ran, so only its own binding is exempt.
            if path == Path(__file__).resolve():
                continue
            # Source acceptance precedes artifact generation; generated
            # candidates may differ from that gate, nothing else may.
            if role == "source" and path.parent.parent == ROOT / "miners":
                continue
            assert sha(path.read_bytes()) == digest, (role, relative)
        log = HERE / (Path(name).stem + ".log")
        assert sha(log.read_bytes()) == record["stdout_sha256"], role
        checks[role] = record
    assert checks["source"]["environment"]["ORO_PARITY_ARTIFACTS"] == "0"
    assert checks["artifact-suite"]["environment"]["ORO_PARITY_ARTIFACTS"] == "1"
    prospective = json.loads((HERE / "preimplementation-acceptance.json").read_text())
    added = prospective["total_collected_cases"]
    # R16 final gates executed 20500 source and 20504 artifact cases; R17 adds its frozen cases.
    for role, minimum in (("source", 20500 + added), ("artifact-suite", 20504 + added)):
        folder = (ROOT / checks[role]["command"][-1]).resolve()
        assert folder.is_relative_to(HERE)
        suite = json.loads((folder / "suite.json").read_text())
        assert suite["file_disjoint"] and suite["exact_node_union"] and suite["exact_executed_node_identities"], role
        assert suite["counts"]["executed"] >= minimum, role
        assert all(suite["counts"][key] == 0 for key in ("failures", "errors", "skipped")), role
    comparison = json.loads(comparison_path.read_text())
    assert len(comparison["cells"]) == 36
    control = json.loads((HERE / "control-matrix.json").read_text())
    old = ROOT / control["path"]
    assert sha(old.read_bytes()) == control["sha256"]
    matrix_path = (ROOT / checks["matrix"]["command"][-1]).resolve()
    assert matrix_path.is_relative_to(HERE)
    current = json.loads(matrix_path.read_text())
    assert len(current["results"]) == 576
    assert current["source_sha256"] == control["adapter_sha256"]
    assert [(ROOT / row["path"]).resolve() for row in comparison["inputs"]] == [old.resolve(), matrix_path]
    assert [row["sha256"] for row in comparison["inputs"]] == [sha(path.read_bytes()) for path in (old, matrix_path)]
    # Separately bound current control: the unchanged adapter rerun now on the exact e8bb2e5b bytes.
    command = checks["matrix-control"]["command"]
    assert command[1] == "notes/six-candidate-specialization-update/development_matrix.py" and "--tree" in command
    rerun_path = (ROOT / command[-1]).resolve()
    assert rerun_path.is_relative_to(HERE)
    rerun = json.loads(rerun_path.read_text())
    assert rerun["source_sha256"] == control["adapter_sha256"] and len(rerun["results"]) == 576
    slots = dict(zip(("S0", "S1", "M0", "M1", "X0", "X1"), ARTIFACTS.values()))
    expected = {slot: sha(git("show", CONTROL_ARTIFACTS + ":" + artifact)) for slot, artifact in slots.items()}
    assert all(row["sha256"] == expected[row["candidate"]] for row in rerun["results"]), "Control rerun is not e8bb2e5b"
    reference = json.loads(old.read_text())["results"]
    outcome = lambda rows: sorted((r["candidate"], r["case"], r["correct_completion"], r["failures"], r["steps"],
                                   r["questions"], r["inference_calls"]) for r in rows)
    assert outcome(rerun["results"]) == outcome(reference), "Current control rerun differs from the 537/576 reference"
    # Paired source-selection and replay behavioral gate.
    paired = (ROOT / checks["paired"]["command"][2]).resolve()
    assert paired.is_relative_to(HERE / "paired")
    check_trees(json.loads((paired / "manifest.json").read_text()))
    result = json.loads((paired / "comparison.json").read_text())
    summary = result["summary"]
    assert not summary["record_errors"]
    assert summary["test_outcomes"]["current"]["failed"] == summary["test_outcomes"]["current"]["error"] == 0
    assert summary["test_outcomes"]["current"]["passed"] >= 20500 + added
    flagged = {(node, row["index"]) for node, value in result["changed"].items()
               for row in value.get("episodes", []) if row["adjudication_required"]}
    flagged |= {(key, -1) for key in result["replay_console"]["changed"]}
    paired_verdicts = check_adjudication(paired.name + ".json", flagged)
    # Paired historical driver corpus.
    historical = (ROOT / checks["historical"]["command"][2]).resolve()
    assert historical.is_relative_to(HERE / "paired")
    check_trees(json.loads((historical / "manifest.json").read_text()))
    replay = json.loads((historical / "comparison.json").read_text())
    assert replay["complete_inventory_attempted"]
    assert all(replay["sources_stable"].values())
    flagged = {(row["key"], -1) for row in replay["records"] if row["adjudication_required"] or row.get("console_changed")}
    historical_verdicts = check_adjudication(historical.name + ".json", flagged)
    scan = json.loads((HERE / "adjudication" / authority_scan).read_text())
    assert scan["unsafe_current_orders"] == 0 and scan["wrong_current_orders"] == 0, "Unchanged unsafe current orders"
    archive = json.loads((HERE / "archive-verification.json").read_text())
    assert archive["source_executed"] is False
    subprocess.check_call(["python3", str(HERE / "checkpoint.py"), "final"], cwd=ROOT, stdout=subprocess.DEVNULL)
    return {"paired_adjudicated_episodes": paired_verdicts, "historical_adjudicated_records": historical_verdicts}


TASK_PATHS = ("AGENTS.md", "prepare_miners.py", "prepare_six_miners.py", "implementations/", "miners/", "tests/",
              "notes/six-candidate-r17-remediation/", "notes/six-candidate-r17-remediation.md",
              "notes/r17-reserve-defect-verification-response.md",
              "notes/review-evidence/anthony-probes/r17-reserve-verification/")
AUTHOR = "iTopTech"


def task_path(name):
    return any(name == prefix or (prefix.endswith("/") and name.startswith(prefix)) for prefix in TASK_PATHS)


def files():
    """New or changed task files: everything this task's commits touched since the
    starting commit, plus pending files under the task's own paths. Another
    operator's concurrent commits/untracked work in this checkout are excluded."""
    initial = json.loads((HERE / "before.json").read_text())
    old = {row["path"]: row["git_blob"] for row in initial["original_files"]}
    names = set(git("log", "--author=" + AUTHOR, "--name-only", "--format=", initial["starting_commit"] + "..HEAD").decode().splitlines())
    pending = set(git("ls-files", "--modified", "--others", "--exclude-standard", "-z").decode().split("\0"))
    names |= {name for name in pending if task_path(name)}
    result = []
    for name in sorted(names - {"", str(OUTPUT.relative_to(ROOT))}):
        path = ROOT / name
        if not path.exists():
            continue
        assert task_path(name), "Task commit touched a path outside the task scope: " + name
        data = path.read_bytes()
        blob = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
        if name not in old or blob != old[name]:
            result.append({"path": name, "bytes": len(data), "sha256": sha(data)})
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify-only", action="store_true")
    parser.add_argument("--committed", action="store_true")
    args = parser.parse_args()
    counts = validate()
    rows = files()
    if args.verify_only:
        record = json.loads(OUTPUT.read_text())
        assert record["files"] == rows, "New or changed records after final seal"
    else:
        record = {"starting_commit": json.loads((HERE / "before.json").read_text())["starting_commit"],
                  "build_input_commit": json.loads((ROOT / "miners/six-candidates.json").read_text())["source_commit"],
                  "scope": ("All files touched by this task's commits since the starting commit plus pending task-path files, "
                            "including authorized changed originals. Another operator's concurrent submission records in this "
                            "checkout are excluded. Git binds this manifest itself."),
                  "files": rows}
        with OUTPUT.open("x") as handle:
            json.dump(record, handle, indent=2)
            handle.write("\n")
    if args.committed:
        for row in rows + [{"path": str(OUTPUT.relative_to(ROOT))}]:
            assert git("show", "HEAD:" + row["path"]) == (ROOT / row["path"]).read_bytes(), row["path"]
        assert not git("status", "--porcelain", "--", *TASK_PATHS).strip(), "Task paths are not clean"
    print(json.dumps({"records_checked": len(rows), "committed": args.committed, "six_candidates": True, **counts}))


if __name__ == "__main__":
    main()
