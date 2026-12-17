"""Audit paired v25 outcomes and the older replay before recording the build."""
from hashlib import sha256
from pathlib import Path
import json
import sys

work = Path(sys.argv[1])
fork = Path("forks/fork_2")


def read(name):
    return json.loads((work / (name + ".json")).read_bytes())


stages = read("stages")["arms"]
pin = stages["combo"]["sha256"]
for path in ("agent.py", "dist/agent.py"):
    assert sha256((fork / path).read_bytes()).hexdigest() == pin
assert read("build")["ok"] and read("build")["artifact_sha256"] == pin
team = (work / "team.txt").read_text().splitlines()
assert pin in team[0] and team[-1] == "worst 0"
out = dict(source=pin, team_comparisons=len(team)-2, comparisons={})
for arm in ("base", "clean", "localonly", "p1only", "combo"):
    sha = stages[arm]["sha256"]
    check = read(arm)
    assert check["source"] == sha
    assert sum(not r["historical"] and not r["exit"] for r in check["checks"]) == 49
    new_choice = arm in ("p1only", "combo")
    model = "combo" if new_choice else "base"
    duty, choice = read(arm+"-duty"), read(arm+"-choice")
    assert duty["source"] == choice["source_sha256"] == sha
    assert duty["results"] == read(model+"-duty")["results"]
    assert choice["cases"] == read(model+"-choice")["cases"]
    assert choice["existing_controls"] == 27 and duty["cases"] == 67
    native = [r for r in choice["cases"] if not r["removal"]]
    result = out["comparisons"][arm] = dict(duty_pass=duty["passed"], original=choice["existing_controls"],
                                          extended=sum(r["passed"] for r in native))
    if new_choice:
        assert duty["passed"] == 67 and result["extended"] == len(native) == 11
    if arm in ("localonly", "combo"):
        local = read(arm+"-local")
        assert local["source"] == sha and local["cases"] == read("combo-local")["cases"]
        result["local_holds"] = local["passed"]
        result["transport"] = (work / (arm+"-transport.txt")).read_text().splitlines()
        assert local["passed"] == 56 and len(result["transport"]) == 5

before = (fork / "analysis/v24-build/replay-Codex.jsonl").read_bytes().splitlines(keepends=True)
after = (work / "older.jsonl").read_bytes().splitlines(keepends=True)
assert len(before) == len(after) == 181 and json.loads(after[0])["candidate_sha256"] == pin
old_digest = sha256(b"".join(before[1:])).hexdigest()
prior = json.loads((fork / "analysis/v24-freeze/archive-Codex.json").read_bytes())
assert old_digest == prior["replay"]["rows_sha256"]
diffs = []
for x, y in zip(before[1:-4], after[1:-4], strict=True):
    a, b = json.loads(x), json.loads(y)
    assert (a["run"], a["task"]) == (b["run"], b["task"])
    if a != b:
        diffs.append(dict(prior=a, current=b))
        assert not a["prior_complete"] and not a["prior_correct_decline"]
        assert b["scaled"]["status"] == b["ticket"]["status"] == "stopped_on_model_request"
out["archive"] = dict(episodes=176, unchanged=176-len(diffs), changed=diffs, baseline_digest=old_digest,
                      current_digest=sha256(b"".join(after[1:])).hexdigest(), totals=list(map(json.loads, after[-4:])))
out["extensions"] = {p.stem: p.read_text().splitlines()[-1] for p in sorted(work.glob("old-*.log"))}
assert len(out["extensions"]) == 6
print(json.dumps(out, indent=2))
