"""Seal or verify final R14 delivery records after every mandatory gate passes."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUTPUT = HERE / "records-manifest.json"


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


def validate():
    initial = json.loads((HERE / "before.json").read_text())
    authority = json.loads((HERE / "delivery-gates.json").read_text())
    comparison_path = (HERE / authority.pop("matrix_comparison")).resolve()
    assert comparison_path.is_relative_to(HERE)
    required = {"source", "artifact-suite", "delivery", "structure", "history", "build", "matrix", "historical", "archive"}
    assert set(authority) == required
    checks = {}
    for role, name in authority.items():
        record = json.loads((HERE / name).read_text())
        assert record["returncode"] == 0 and record["before"] == record["after"], role
        for relative, digest in record["before"].items():
            path = ROOT / relative
            # Source acceptance intentionally precedes artifact generation.
            # All executable sources/tests/helpers must still be the accepted
            # bytes; only generated candidates may differ from that gate.
            if role == "source" and path.parent.parent == ROOT / "miners":
                continue
            assert hashlib.sha256(path.read_bytes()).hexdigest() == digest, (role, relative)
        log = HERE / (Path(name).stem + ".log")
        assert hashlib.sha256(log.read_bytes()).hexdigest() == record["stdout_sha256"], role
        checks[role] = record
    assert checks["source"]["environment"]["ORO_PARITY_ARTIFACTS"] == "0"
    assert checks["artifact-suite"]["environment"]["ORO_PARITY_ARTIFACTS"] == "1"
    source_folder = (ROOT / checks["source"]["command"][-1]).resolve()
    assert source_folder.is_relative_to(HERE)
    source_suite = json.loads((source_folder / "suite.json").read_text())
    assert source_suite["file_disjoint"] and source_suite["exact_node_union"] and source_suite["exact_executed_node_identities"]
    assert source_suite["counts"]["executed"] >= 3000
    assert all(source_suite["counts"][key] == 0 for key in ("failures", "errors", "skipped"))
    suite_folder = (ROOT / checks["artifact-suite"]["command"][-1]).resolve()
    assert suite_folder.is_relative_to(HERE)
    suite = json.loads((suite_folder / "suite.json").read_text())
    assert suite["file_disjoint"] and suite["exact_node_union"] and suite["exact_executed_node_identities"]
    prospective = json.loads((HERE / "preimplementation-acceptance.json").read_text())
    assert suite["counts"]["executed"] >= 15839 + prospective["total_collected_cases"]
    assert all(suite["counts"][key] == 0 for key in ("failures", "errors", "skipped"))
    comparison = json.loads(comparison_path.read_text())
    assert len(comparison["cells"]) == 36
    control = json.loads((HERE / "control-matrix.json").read_text())
    old = ROOT / control["path"]
    assert hashlib.sha256(old.read_bytes()).hexdigest() == control["sha256"]
    matrix_path = (ROOT / checks["matrix"]["command"][-1]).resolve()
    assert matrix_path.is_relative_to(HERE)
    current = json.loads(matrix_path.read_text())
    assert len(current["results"]) == 576
    assert current["source_sha256"] == control["adapter_sha256"]
    assert [(ROOT / row["path"]).resolve() for row in comparison["inputs"]] == [old.resolve(), matrix_path]
    assert [row["sha256"] for row in comparison["inputs"]] == [
        hashlib.sha256(path.read_bytes()).hexdigest() for path in (old, matrix_path)]
    replay_folder = (ROOT / checks["historical"]["command"][2]).resolve()
    assert replay_folder.is_relative_to(HERE)
    replay = json.loads((replay_folder / "replay.json").read_text())
    inventory = json.loads((replay_folder / "inventory.json").read_text())
    assert replay["complete_inventory_attempted"]
    assert replay["archive_entries"] == len(inventory["entries"]) == 808
    assert replay["attempted_invocations"] == replay["catalogued_driver_invocations"]
    for row in inventory["entries"]:
        assert hashlib.sha256((ROOT / row["path"]).read_bytes()).hexdigest() == row["sha256"]
    for row in replay["records"]:
        for suffix in ("stdout", "stderr"):
            path = replay_folder / (f'{row["index"]:04d}.' + suffix)
            assert hashlib.sha256(path.read_bytes()).hexdigest() == row[suffix + "_sha256"]
    archive = json.loads((HERE / "archive-verification.json").read_text())
    assert archive["source_executed"] is False
    subprocess.check_call(["python3", str(HERE / "checkpoint.py"), "final"], cwd=ROOT)


def files():
    old = {row["path"]: row["git_blob"] for row in json.loads((HERE / "before.json").read_text())["original_files"]}
    names = set(git("ls-files", "-z").decode().split("\0"))
    names.update(git("ls-files", "--others", "--exclude-standard", "-z").decode().split("\0"))
    result = []
    for name in sorted(names - {"", str(OUTPUT.relative_to(ROOT))}):
        data = (ROOT / name).read_bytes()
        blob = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
        if name not in old or blob != old[name]:
            result.append({"path": name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify-only", action="store_true")
    parser.add_argument("--committed", action="store_true")
    args = parser.parse_args()
    validate()
    rows = files()
    if args.verify_only:
        record = json.loads(OUTPUT.read_text())
        assert record["files"] == rows, "New or changed records after final seal"
    else:
        record = {"starting_commit": json.loads((HERE / "before.json").read_text())["starting_commit"],
                  "build_input_commit": json.loads((ROOT / "miners/six-candidates.json").read_text())["source_commit"],
                  "scope": "All new tracked/unignored task files and authorized changed originals. Git binds this manifest itself.",
                  "files": rows}
        with OUTPUT.open("x") as handle:
            json.dump(record, handle, indent=2)
            handle.write("\n")
    if args.committed:
        for row in rows + [{"path": str(OUTPUT.relative_to(ROOT))}]:
            assert git("show", "HEAD:" + row["path"]) == (ROOT / row["path"]).read_bytes(), row["path"]
        assert not git("status", "--porcelain").strip(), "Working tree is not clean"
    print(json.dumps({"records_checked": len(rows), "committed": args.committed, "six_candidates": True}))


if __name__ == "__main__":
    main()
