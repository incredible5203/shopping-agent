"""Run one preregistered v8 phase. Without --run this only verifies local evidence."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess as sp
import sys
import time

F = Path("forks/fork_3")
HERE = F / "analysis/v8-build"
OUT = HERE / "out/final"
SOURCE = F / "agent.py"
KEY = Path("/home/anthony/.oro-openrouter-key")
RUN = Path("notes/xing-v2-vs-fork2-wesley-2026-12-14/scripts/run_xing.py")
PY = [sys.executable, "-I", "-B"]
SHA = "cc3100c7cd4e4393e7984b54f45c1dce384341bbe2b554586a1c3bc258c05ef8"
B = "82d06256d5db31485807147eb9c9da1d1a682fd5d31a4d1799a1673ccb8fc61a"
PHASES = {"kl": ("KL2", "KL3"), "j5": ("A", "B", "C", "D", "K2", "K3", "K4", "K5"),
          "ce": ("CE0", "KE2", "KE3")}
CELLS = dict(KL2=13, KL3=9, A=30, B=30, C=30, D=30, K2=13, K3=9, K4=6, K5=5, CE0=30, KE2=13, KE3=9)
CENTS = {c: dict(KL2=80, KL3=60, K2=80, K3=60, K4=50, K5=50).get(c, 100) for c in CELLS}
WORKERS = {cell: n for phase, n in zip(PHASES, (3, 1, 2)) for cell in PHASES[phase]}
MODELS = ["anthropic/claude-haiku-5.5", "anthropic/claude-sonnet-5.5", "openai/gpt-6-luna"]
HARNESSES = [RUN, Path("notes/fork2-phase1-phase2-wesley-2026-12-13/scripts/run_logged.py"),
             Path("notes/submissions/r18-paid-eval-2026-12-08/paid_eval.py"), Path("tests/r20_replica_world.py"),
             Path("forks/fork_1/replica_basket.py"), Path("forks/fork_1/fork_eval.py")]
STANDARD = "race48_contract,subject_shopper"


def variants(cell):
    if cell in PHASES["kl"]:
        return STANDARD + ",several_lines,unit_counts"
    if cell in PHASES["ce"]:
        return STANDARD + ",checkout_events"
    return dict(A="subject_shopper", B="race_like,subject_shopper",
                D="race48_contract,shuffled_order,page_size_8,confused_shopper,subject_shopper").get(cell, STANDARD)


def read(path):
    return json.loads(path.read_text())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def validate(build):
    assert [sum(CENTS[c] for c in phase) for phase in PHASES.values()] == [140, 640, 300]
    assert len(build) == 40 and sp.check_output(["git", "rev-parse", "--verify", build + "^{commit}"]).decode().strip() == build
    data = sp.check_output(["git", "show", f"{build}:{SOURCE}"])
    assert data == SOURCE.read_bytes() == (F / "dist/agent.py").read_bytes()
    assert len(data) < 900000 and sha256(data).hexdigest() == SHA and digest(F / "agent_v7.py") == B
    assert all(v in data.decode() for v in MODELS)
    gate = read(OUT / "gate.json")
    assert gate["ok"] and gate["artifact_sha256"] == SHA and gate["artifact_bytes"] == len(data)
    for check in ("inheritance", "extras"):
        assert (OUT / f"{check}.txt").read_text().strip().endswith("PASS")
    summary = read(OUT / "offline.json")
    assert summary["sha256"] == SHA and summary["complete"] and all(summary["checks"].values())
    sp.run(["git", "diff", "--exit-code", "--quiet", build, "--", *HARNESSES, HERE / "paid_read.py",
            HERE / "paid.py", OUT / "offline.json", OUT / "gate.json"], check=True)
    sp.run(["git", "diff", "--exit-code", "--quiet", "99f901c77", "--", *HARNESSES], check=True)
    return dict(build=build, sha256=SHA, source=str(SOURCE), seed=0, versions=dict(models=MODELS, baseline=B),
                cells=CELLS, limits={c: CENTS[c]/100 for c in CELLS}, variants={c: variants(c) for c in CELLS},
                workers=WORKERS, per_episode_calls=120, harnesses={str(p): digest(p) for p in HARNESSES},
                reader=digest(HERE/"paid_read.py"), offline=digest(OUT/"offline.json"))


def run_cell(args, c):
    name = f"{c}-f3v8-s0"
    out = args.root / name
    cmd = [*PY, RUN, "--out", out, "--slots", "X0", "--build", args.build, "--path", f"X0={SOURCE}",
           "--artifact", "X0=" + SHA, "--key-file", KEY, "--limit-usd", str(CENTS[c]/100),
           "--workers", str(WORKERS[c]), "--per-episode-calls", "120"]
    if c.startswith("K"):
        cmd += ["--replica-basket", c[-1], "--replica-variants", variants(c)]
    else:
        cmd += ["--store-variants", variants(c)]
    with (args.root / (name + ".started")).open("x") as marker:
        marker.write(time.strftime("%FT%TZ", time.gmtime()))
    with out.with_suffix(".log").open("x") as log:
        print("Starting", name, flush=True)
        sp.run(cmd, check=True, env=dict(os.environ, REPLICA_SHOPPER_SEED="0"), stdout=log,
               stderr=sp.STDOUT, stdin=sp.DEVNULL)
    info = read(out / "summary.json")
    assert info["spent_usd"] <= info["limit_usd"] == CENTS[c]/100
    assert not info["refused_by_limit"] and info["slots"]["X0"]["episodes"] == CELLS[c]
    print("Completed", c, "spent", info["spent_usd"], flush=True)


def evaluate(args, phase):
    dest = args.root / (phase + ".json")
    sp.run([*PY, HERE / "paid_read.py", args.root, phase, args.build, SHA, "--json", dest], check=True)


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("phase", choices=PHASES)
    p.add_argument("build")
    p.add_argument("--run", action="store_true")
    args = p.parse_args()
    args.root = args.root.resolve()
    plan = validate(args.build)
    path = args.root / "plan.json"
    if path.exists():
        assert read(path) == plan
    for phase in PHASES:
        if phase == args.phase:
            break
        assert path.is_file()
        evaluate(args, phase)
    cells = PHASES[args.phase]
    for c in cells:
        assert not list(args.root.glob(c + "-f3v8-s0*")), "Existing run. Read the results without starting another run."
    cost = sum(CENTS[c] for c in cells) / 100
    print(args.build, SHA, args.phase, "phase ceiling USD", cost, flush=True)
    if not args.run:
        return
    assert KEY.is_file() and os.access(KEY, os.R_OK)
    status = sp.check_output([*PY, F / "analysis/v0-build/key_headroom.py", KEY, str(cost)], text=True)
    assert "a wave can use $" in status
    args.root.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        with path.open("x") as file:
            json.dump(plan, file, indent=2)
            file.write("\n")
    with ThreadPoolExecutor(max_workers=len(cells)) as pool:
        list(pool.map(lambda cell: run_cell(args, cell), cells))
    evaluate(args, args.phase)


if __name__ == "__main__":
    main()
