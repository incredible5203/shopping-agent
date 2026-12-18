"""Verify fork_5 v0 independently of later working builds. Never execute the archive."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
ROOT = FORK.parents[1]
VERSION = "06b1ecfd-1371-786f-8000-5b873eb45357"
DIGEST = "ef21166ac98cdd9c8e69317156940a14f0170ae1789848bb7cdfb3f1b8fafa49"


def read(path):
    return json.loads(path.read_bytes())


def check_source():
    record = read(FORK / "agent_v0.json")
    assert record["version"] == 0
    upstream = record["upstream"]
    original = ROOT / upstream["original"]
    assert original.parent.name == VERSION and original.is_relative_to(ROOT / "winners/research")
    status = read(original.with_name("status.json"))
    meta = read(original.with_name("metadata.json"))
    for source in (upstream, status, meta):
        assert (source["agent_name"], source["version_number"], source["agent_version_id"]) == ("MAGIC", 3, VERSION)
    assert status["release_state"] == "RELEASED"
    assert meta["released_at"] == meta["code_available_at"] == status["code_available_at"]
    assert status["code_available_at"] + "Z" == upstream["code_available_at_utc"] < meta["downloaded_at_utc"]
    races = read(original.with_name("races.json"))
    assert [r["race"]["race_number"] for r in races] == [53, 54, 55, 56, 57]
    assert all(r["qualifier"]["agent_version_id"] == VERSION for r in races)
    assert races[3]["race"]["winner_agent_version_id"] == VERSION
    assert all(run["identity"]["agent_version_id"] == VERSION and
               run["identity"]["detail_released"] == (i < 4)
               for i, race in enumerate(races) for run in race["runs"])
    data = original.read_bytes()
    data.decode("utf-8", errors="strict")
    assert sha256(data).hexdigest() == DIGEST == meta["sha256"]
    assert len(data) == record["artifact"]["bytes"] == meta["bytes"] == 822023
    frozen = ROOT / record["version_file"]
    assert frozen == FORK / "agent_v0.py" and not frozen.is_symlink() and not frozen.samefile(original)
    assert frozen.read_bytes() == data
    for field in ("source", "artifact"):
        spec = record[field]
        assert spec["sha256"] == DIGEST
        obj = record["build_commit"] + ":" + spec["path_at_commit"]
        assert subprocess.check_output(["git", "show", obj], cwd=ROOT) == data
    gates = record["gates"]
    report = read(ROOT / gates["record"])
    assert report["artifact_sha256"] == DIGEST and report["artifact_bytes"] == len(data)
    assert report["size_ok"] and report["agent_main"] and report["limit_bytes"] == 900000
    assert not any(report[k] for k in ("security_faults", "identity_findings", "team_identity", "ok"))
    assert len(report["explanatory_text"]) == gates["explanatory_text_count"] == 495
    assert all(t.startswith("comment ") for t in report["explanatory_text"])
    pair = next(p for p in report["similarity"] if p["against"] == "source.magic_v3")
    assert pair["prompt_jaccard"] == pair["structural_jaccard"] == 1
    assert not any(gates[k] for k in ("ok", "originality_clearance", "substantive_reachable_change"))
    assert not record["paid_evaluations"] and not record["submissions"]
    print("Verified public release, 822,023 bytes, build commit, frozen reference and release hold.")
    return original


def run(script, *args):
    return subprocess.check_output([sys.executable, "-IB", str(HERE / script), *args], cwd=HERE, timeout=90)


def check_evidence(raw):
    for script, snapshot in (("anatomy.py", "anatomy.json"), ("results.py", "races.json"),
                             ("probes.py", "probes.json")):
        assert run(script) == (HERE / snapshot).read_bytes(), snapshot
    if raw:
        assert run("results.py", "--extract") == (HERE / "episodes.csv").read_bytes()
        print("Matched all 720 released feedback bodies, public indexes and matched Hero verdicts.")
    data = read(HERE / "races.json")
    pooled = data["pooled"]
    assert pooled["n"] == pooled["ended"]["finished"] == 720
    assert pooled["results"] == dict(passed=181, process_requirement_missed=304, declined_unmet=162,
                                      ordered_unmet=31, not_the_best_option=41, changes_missed=1)
    assert pooled["passes_per_task"] == {"0": 250, "1": 39, "2": 71}
    assert [r["results"]["passed"] for r in data["races"].values()] == [38, 39, 54, 50]
    print("Reproduced static dependencies, race tables, simulated episodes and branch observations.")


def check_links(original):
    for doc in (FORK / "README.md", HERE / "README.md", original.parents[2] / "README.md"):
        for target in re.findall(r"\]\(([^)\n]+)\)", doc.read_text()):
            if target.startswith(("https://", "http://", "#")):
                continue
            path, _, anchor = target.partition("#")
            dest = doc.parent / path
            assert dest.is_file(), (doc, target)
            if anchor:
                assert anchor.startswith("L") and 0 < int(anchor[1:]) <= len(dest.read_bytes().splitlines())
    print("Verified local documentation links.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", action="store_true", help="Check all local public feedback caches too.")
    args = parser.parse_args()
    check_links(check_source())
    check_evidence(args.raw)
