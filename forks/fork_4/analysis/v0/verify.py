"""Verify the frozen public reference, its saved evidence and the offline reproductions."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
ROOT = FORK.parents[1]
SHA = "050a07efbd371cf12b466de93fbcfadd13c89fd1fbf5a4a308c9fc3f69ae4e8f"


def read(path):
    return json.loads(path.read_bytes())


def check_copy():
    record = read(FORK / "agent_v0.json")
    upstream = record["upstream"]
    original = ROOT / upstream["original"]
    status = read(original.with_name("status.json"))
    metadata = read(original.with_name("metadata.json"))
    winner = next(r for r in read(original.with_name("races.json")) if r["race_number"] == 55)
    assert status["release_state"] == "RELEASED"
    assert status["code_available_at"] == metadata["code_available_at"]
    assert status["code_available_at"] + "Z" == upstream["code_available_at_utc"]
    assert status["agent_version_id"] == metadata["agent_version_id"] == upstream["agent_version_id"]
    assert winner["winner_agent_version_id"] == original.parent.name == upstream["agent_version_id"]
    data = original.read_bytes()
    data.decode("utf-8", errors="strict")
    assert hashlib.sha256(data).hexdigest() == SHA == metadata["sha256"]
    assert len(data) == metadata["bytes"] == record["artifact"]["bytes"] == 900852
    frozen = ROOT / record["version_file"]
    assert not frozen.is_symlink() and not frozen.samefile(original)
    assert frozen.read_bytes() == data
    for field in ("source", "artifact"):
        spec = record[field]
        assert spec["sha256"] == SHA
        label = record["build_commit"] + ":" + spec["path_at_commit"]
        assert subprocess.check_output(["git", "show", label], cwd=ROOT) == data
    gate = read(ROOT / record["gates"]["record"])
    assert gate["artifact_sha256"] == SHA and gate["artifact_bytes"] == len(data)
    assert gate["size_ok"] is gate["ok"] is record["gates"]["ok"] is False
    assert len(data) - gate["limit_bytes"] + 1 == 853
    assert len(gate["explanatory_text"]) == record["gates"]["explanatory_text_count"]
    assert not record["gates"]["substantive_reachable_change"]
    assert not record["submissions"] and not record["paid_evaluations"]
    print("Verified original, build commit source and output, frozen reference, expected release hold.")


def check_results():
    data = read(HERE / "races.json")
    assert set(data["races"]) == {"52", "53", "54", "55"}
    for n, count in zip(("52", "53", "54", "55"), (60, 44, 42, 48)):
        race = data["races"][n]
        assert sum(race["passes_per_task"].values()) == 90
        assert race["runs"] == sum(race["verdicts"].values()) == 180
        assert race["verdicts"]["passed"] == count
    overall = data["combined"]
    assert overall["runs"] == 720 and overall["ended"]["finished"] == 719
    assert overall["verdicts"] == dict(passed=194, process_requirement_missed=300,
        declined_unmet=168, not_the_best_option=34, ordered_unmet=23, did_not_finish=1)
    assert data["replies_by_result"]["below_max"] == {"declined_unmet": 28}
    paired = read(HERE / "paired55.json")
    assert paired["paired"]["common_task_validator"] == 0
    assert paired["all_hero"]["verdicts"] == data["races"]["55"]["verdicts"]
    assert paired["all_fork_3_v5"]["verdicts"]["passed"] == 43
    print("Verified saved totals for 720 Hero evaluations and race 55 comparison scope.")


def check_probes():
    for script, snapshot in (("check.py", "observed.json"), ("interview.py", "interview.json")):
        result = subprocess.check_output([sys.executable, "-IB", script], cwd=HERE / "probes")
        assert result == (HERE / "probes" / snapshot).read_bytes(), script
    print("Matched 4 scripted episodes, 13 ending cases and 3 interview cases, including known failures.")


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Run with assertions enabled.")
    check_copy()
    check_results()
    check_probes()
