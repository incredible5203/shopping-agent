"""Run matched frozen versions via the repository's local proxy. Default is dry."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time
import types

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from shop import ROOT, Shop, cases, FROZEN
from build import rank, encode, digest
sys.path.insert(0, str(ROOT / "notes/submissions/r18-paid-eval-2026-12-08"))
import paid_eval as pe

pe.r16.APPROVED.add("anthropic/claude-sonnet-5.5")
PINS = {
    "f2v40": ("forks/fork_2/agent_v40.py", "4f88b9cc3323f88fcb54e79c85dcd0531872e1904c5a992438fe5d77d6f52ffc"),
    "f4v20": ("forks/fork_4/agent_v20.py", "f1470f9a84175316403603d67e6586b72d3f4f495953b70ba30745738c83f3d7"),
    "f5v5": ("forks/fork_5/agent_v5.py", "b0ec388ab84ecdeeb64386d80e57acf8da4c7717783bd5697dc2c95c91615b5d"),
}
REVISION = "affe745c606b7edd88b121c19c3b5df689879a2b"


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def stage():
    result = {}
    for label, (path, pin) in PINS.items():
        raw = (ROOT / path).read_bytes()
        meta = json.loads((ROOT / path).with_suffix(".json").read_bytes())
        assert meta["gates"]["ok"] and meta["artifact"]["bytes"] == len(raw)
        assert meta["artifact"]["sha256"] == sha256(raw).hexdigest() == pin
        assert subprocess.check_output(["git", "show", f"{REVISION}:{path}"], cwd=ROOT) == raw
        result[label] = compile(raw, path, "exec", dont_inherit=True)
    return result


def schedule():
    # Balanced prefixes. Each successive block of 18 covers every family once.
    data = cases()
    groups = {}
    for c in data:
        groups.setdefault((c["race"], c["family"]), []).append(c)
    assert len(groups) == 18 and all(len(g) == 30 for g in groups.values())
    result = []
    for i in range(30):
        for j in range(3):
            for n in range(52, 58):
                keys = sorted(k for k in groups if k[0] == n)
                pool = groups[keys[(i+j+n) % 3]]
                item = sorted(pool, key=lambda c: rank("panel", c["task"]))[i]
                result.append(dict(item))
    assert len({c["task"] for c in result}) == 540
    # Retain all six pilot assignments. Within each family and mode use a 2:3 or
    # 3:2 split. Reverse the larger share across families and successive races.
    modes = sorted({c["mode"] for c in result})
    for j, key in enumerate(sorted(groups)):
        for i, mode in enumerate(modes):
            part = [c for c in result if (c["race"], c["family"]) == key and c["mode"] == mode]
            assert len(part) == 5
            for h, case in enumerate(part):
                case["wording"] = "observed" if h in (0, 4) or (h == 2 and (j+i)%2) else "plain"
    return result


class Proxy(pe.RealProxy):
    def _environment(self, json_data):
        if "actions" in json_data and "action" not in json_data:
            return None, {"kind": "upstream", "status": 422, "body": '{"error":"one action per call"}'}
        return super()._environment(json_data)

    def _record(self, row):
        # Store a minimal charge ledger outside Git. No key, request text or response text.
        kept = {k: v for k, v in row.items() if k not in {"request", "response", "system_head"}}
        if isinstance(row.get("response"), dict):
            kept["response_id"] = row["response"].get("id")
        kept["reserved"] = pe.estimate(row["request"])
        super()._record(kept)


def run_one(label, code, case, directory, budget, key):
    eid = label + "-" + case["task"]
    module = types.ModuleType("sim_" + eid.replace("-", "_"))
    sys.modules[module.__name__] = module
    started = time.monotonic()
    world = Shop(case)
    proxy = Proxy(world, key=key, budget=budget, log=directory / "calls.jsonl", episode=eid, dry=not key)
    try:
        exec(code, module.__dict__)
        module.ProxyClient = lambda **kwargs: proxy
        module._llm = module._env = proxy
        module._llm_short.clear()
        error = None
        try:
            events = module.agent_main(world.episode())
            crashes = sum(e.get("kind") == "crash" for e in events if isinstance(e, dict))
        except Exception as exc:
            crashes = 1
            error = type(exc).__name__ + " " + str(exc)[:160]
            assert not pe.KEY_PATTERN.search(error)
    finally:
        sys.modules.pop(module.__name__, None)
    verdict = "agent_exception" if error else world.verdict()
    row = dict(episode=eid, label=label, race=case["race"], task=case["task"], family=case["family"],
               wording=case["wording"], crashes=crashes,
               mode=case["mode"], verdict=verdict, finish=world.finish, passed=verdict.startswith("correct_"),
               cart=dict(world.cart), messages=world.messages, steps=len(world.history),
               asked=world.asked, approval=world.consent, error=error, calls=proxy.episode_calls,
               wall=round(time.monotonic()-started, 3), charged=proxy.episode_cost)
    raw = encode(dict(result=row, actions=[a for a, _ in world.history]))
    assert not pe.KEY_PATTERN.search(raw.decode())
    (directory / "actions" / (eid+".json")).write_bytes(raw)
    with proxy.write_lock, (directory / "episodes.jsonl").open("ab") as f:
        f.write(encode(row))
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--paid", action="store_true")
    parser.add_argument("--key-file", type=Path)
    parser.add_argument("--start", type=int, default=0)
    parser.add_argument("--stop", type=int, default=6)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--cap", type=float, required=True)
    args = parser.parse_args()
    if not __debug__ or not 0 <= args.start < args.stop <= 540 or not 0 < args.cap <= 80:
        parser.error("Invalid assignments or spend limit")
    if args.paid and (not args.key_file or not args.key_file.is_file()):
        parser.error("Missing evaluation key file")
    os.umask(0o077)
    d = args.out.resolve()
    assert ROOT not in d.parents and not d.exists()
    codes = stage()
    data = schedule()[args.start:args.stop]
    if args.paid:
        assert 0 < args.workers <= 72
        if args.start == 6:
            prior = d.parent / "pilot"
            first = json.loads((prior / "plan.json").read_bytes())
            assert first["paid"] and first["pins"] == {k:list(v) for k,v in PINS.items()}
            assert first["cases_sha256"] == FROZEN and first["cap"] + args.cap <= 80
            assert first["tasks"] == [x["task"] for x in schedule()[:6]]
            assert all(x["wording"] == "observed" for x in schedule()[:6])
    tasks = [(s, c) for c in data for s in sorted(PINS, key=lambda s: rank(s, c["task"]))]
    key = args.key_file.read_text().strip() if args.paid else None
    if args.paid and not pe.KEY_PATTERN.fullmatch(key):
        raise SystemExit("Invalid evaluation configuration")
    budget = pe.Budget(args.cap, 160)
    d.mkdir()
    (d / "actions").mkdir()
    plan = dict(start=now(), paid=args.paid, cap=args.cap, first=args.start, stop=args.stop,
                workers=args.workers, pins=PINS, cases_sha256=FROZEN, commit=REVISION,
                hashes={p.name:digest(p) for p in (HERE/"run.py", HERE/"shop.py", HERE/"build.py", Path(pe.__file__))},
                tasks=[c["task"] for c in data], wording=[c["wording"] for c in data])
    (d / "plan.json").write_bytes(encode(plan))
    print("planned", len(tasks), "episodes", now(), flush=True)
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        jobs = [pool.submit(run_one, s, codes[s], c, d, budget, key) for s, c in tasks]
        for i, job in enumerate(as_completed(jobs), 1):
            row = job.result()
            if row["error"] or i % 18 == 0 or i == len(jobs):
                print(now(), i, "charged", round(budget.spent, 6), "calls", budget.calls,
                      "refused", budget.refused, "exception", row["error"], flush=True)
    assert abs(budget.reserved) < 1e-6 and budget.spent <= args.cap
    (d / "settled.json").write_bytes(encode(dict(end=now(), total=budget.spent,
                                              calls=budget.calls, refused=budget.refused)))


if __name__ == "__main__":
    main()
