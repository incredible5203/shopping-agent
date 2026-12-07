"""Reproduce scoped SINGLE budget and step-cap findings with an offline harness."""

import argparse
import hashlib
import json
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import types


TARGETS = (
    ("current", "e8bb2e5b", "S0", "agent.py"),
    ("current", "e8bb2e5b", "S1", "agent_v1.py"),
    ("control", "497a90f0", "S0", "agent.py"),
    ("control", "497a90f0", "S1", "agent_v1.py"),
)
TASK = "t-9bcd8e8a37"


def offline_only(*args, **kwargs):
    raise AssertionError("Network and unpatched proxy are disabled in this replay")


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def run_cases(repo):
    socket.create_connection = offline_only
    socket.socket.connect = offline_only
    for name in ("src", "src.agent", "src.agent.proxy_client"):
        sys.modules[name] = types.ModuleType(name)
    sys.modules["src.agent.proxy_client"].ProxyClient = offline_only
    harness = repo / "notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-single/live"
    sys.path.insert(0, str(harness))
    import lib30

    results = []
    inputs = []
    with tempfile.TemporaryDirectory(prefix="oro-r17-single-git-controls-") as temp:
        for role, ref, slot, filename in TARGETS:
            commit = git(repo, "rev-parse", ref).decode().strip()
            relative = f"miners/01_single_precision/{filename}"
            source = git(repo, "show", f"{commit}:{relative}")
            target = Path(temp) / f"{role}-{slot}.py"
            target.write_bytes(source)
            artifact = {"role": role, "slot": slot, "commit": commit, "path": relative,
                        "bytes": len(source), "sha256": hashlib.sha256(source).hexdigest()}
            inputs.append(artifact)

            def run(case, world, hook, **context):
                result = lib30.run(slot, world, lib30.responder_for(world, hook=hook), path=str(target))
                assert not result["error"] and not result.get("hung")
                row = {"case": case, "role": role, "slot": slot, **context,
                       "compiled": result["compiled"], "world_steps": result["steps"],
                       "inference_calls": result["inference"], "orders": result["orders"],
                       "declines": result["declines"], "harness_verdict": result["verdict"],
                       "outcome": result["outcome"], "error": result["error"]}
                results.append(row)
                return row

            for source_steps, world_steps in ((4, 38), (38, 4), (38, 38)):
                world = lib30.make_world(TASK, unit="team", terminal="direct", max_steps=world_steps)
                assert "38 steps" in world.query
                world.query = world.query.replace("38 steps", f"{source_steps} steps")

                def step_contract(contract):
                    for row in contract["clauses"]:
                        if f"{source_steps} steps" in row["quote"]:
                            row.update(kind="hard", targets=["steps"])
                    return contract

                row = run("step_cap", world, step_contract, source_cap=source_steps, bootstrap_cap=world_steps)
                row["source_cap_exceeded"] = row["world_steps"] > source_steps
                assert row["compiled"] and len(row["orders"]) == 1
                assert row["world_steps"] == (4 if world_steps == 4 else 6)
                assert row["source_cap_exceeded"] == (source_steps == 4)

            for source_budget in (405, 300):
                for unit in ("team", "none"):
                    for mode in ("faithful", "erase_both", "omit_unit", "erase_just_budget"):
                        world = lib30.make_world(TASK, unit=unit, terminal="direct")
                        assert "405 US cents" in world.query
                        world.query = world.query.replace("405 US cents", f"{source_budget} US cents")
                        world.spec.budget = source_budget

                        def budget_contract(contract):
                            assert any(row["targets"] == ["budget"] for row in contract["clauses"])
                            if mode == "erase_both":
                                contract["rules"].update(budget=None, money_unit="")
                            if mode == "omit_unit":
                                contract["rules"].pop("money_unit")
                            if mode == "erase_just_budget":
                                contract["rules"]["budget"] = None
                            return contract

                        row = run("budget_ownership", world, budget_contract, mode=mode,
                                  source_budget=source_budget, source_unit="US cents",
                                  store_unit="US cents declared" if unit == "team" else "unknown")
                        if mode == "erase_both":
                            assert row["compiled"] and row["orders"][0]["charged"] == 324
                            if source_budget == 300:
                                assert row["harness_verdict"] == "request_not_met"
                        if mode == "faithful":
                            assert bool(row["orders"]) == (source_budget == 405 and unit == "team")
                        if mode == "omit_unit" and unit == "none":
                            assert bool(row["orders"]) == (source_budget == 405)
                            if source_budget == 300 and role == "current":
                                assert row["declines"]
    return {
        "task": TASK,
        "targets": inputs,
        "harness": {
            "adapter": str((harness / "lib30.py").relative_to(repo)),
            "world": "tests/r16_live_worlds.py",
            "responder": "tests/test_six_candidate_r16_single_live_acceptance.py",
            "layer": "contract-complete counterfactual, with explicit unit-unknown controls",
            "limitations": [
                "The store tools and responder are scripted. Results do not identify a live failure.",
                "The existing world oracle uses the bootstrap cap. The replay checks the independently varied shopper cap against actual dispatches.",
                "The unitless world oracle uses underlying synthetic price numbers. Its favorable decline verdict does not prove a valid monetary comparison when observed denomination is unknown.",
            ],
        },
        "episode_count": len(results),
        "results": results,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    record = run_cases(args.repo.resolve())
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(record, handle, indent=2)
        handle.write("\n")
    print(f"Verified {record['episode_count']} offline episodes. Evidence: {args.output}")


if __name__ == "__main__":
    main()
