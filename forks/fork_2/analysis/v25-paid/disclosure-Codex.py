"""Reconstruct two v25 pre-decline shelves and isolate disclosure failures.

Run from private/oro with the v25 paid directory. No inference is performed.
The branch probes only offer_choices, never the rest of the model trajectory.
"""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
OLD = runpy.run_path(str(HERE.parent / "v24-paid/diagnose-Codex.py"))
FIX = runpy.run_path(str(FORK / "analysis/v21-instruments/fixture_store.py"))
JUDGE = OLD["judge"]
read = JUDGE.read


def recorded(root, cell):
    folder = root / (cell + "-v25-s0")
    for name, digest in read(HERE / "results-Codex.json")["cells"][cell]["v25"]["records_sha256"].items():
        assert sha256((folder / name).read_bytes()).hexdigest() == digest, name
    path, = (folder / "worlds").glob("X0-t-56b3551396+*.json")
    disk = read(path)
    assert not disk["orders"] and not disk["messages"]
    assert disk["canonical_calls"][-1]["name"] == "decline"
    with (folder / "calls.jsonl").open() as stream:
        row, = [r for r in map(json.loads, stream) if r["episode"] == "X0:" + disk["task"]
                and "You prepare a shopping task" in str(r["request"]["messages"])]
    brief = json.loads(row["response"]["choices"][0]["message"]["content"])
    assert brief["items"][3]["name"] in ("cola", "sugar free cola")
    return disk, brief


def probe(disk, brief, version, trial):
    modified = deepcopy(brief)
    seed = 11 if trial == "alternate wording" else 0
    os.environ["REPLICA_SHOPPER_SEED"] = str(seed)
    tasks = disk["task"].split("+")
    world = JUDGE.ReplicaBasket(tasks, variants=tuple(disk["variants"]))
    step, = modified["process"]
    if trial == "full item name":
        step["step"] = step["step"].replace("cola", "sugar free cola")
    elif trial == "field label":
        assert modified["items"][3]["musts"] == ["sugar: sugar free"]
        modified["items"][3]["musts"] = ["dietary: sugar free"]
    elif trial == "alternate wording":
        # A separate synthetic control with a new shopper seed and a fully named subject.
        start = world.query.index("Tell me what the shelf offers")
        end = world.query.index(".", start) + 1
        step["step"] = "Tell me which forms of sugar free cola are on the shelf and let me choose."
        world.query = world.query[:start] + step["step"] + world.query[end:]
    else:
        assert trial == "recorded"

    module, client = FIX["load"](str(FORK / f"agent_v{version}.py"))
    FIX["install"](client, world)
    agent = module.Loom(world.episode())
    agent.no_credit, agent.request = True, world.query
    agent.chat = [dict(role="system", content="guide"), dict(role="user", content=world.query)]
    agent.ask_brief = lambda: deepcopy(modified)
    agent.read_request()
    agent.price_key, agent.stock_key = ("list_price", "in_stock") if len(tasks) == 6 else ("price", "stock_ok")
    for index, call in enumerate(disk["calls"][:-1], 1):
        world.respond({"step": index, "action": call})
        agent.env.step = index
        seen = agent.unspelled(call["name"], world.observations[-1])
        agent.absorb(seen)
        if call["name"] == agent.roles["cart"]:
            assert agent.note_cart(call["name"], call["args"], seen)
    assert world.canonical_calls == disk["canonical_calls"][:-1]
    assert world.canonical_observations == disk["canonical_observations"][:-1]
    assert agent.held_cart() == dict(JUDGE.cart_signature(world.trolley))
    candidates = len(agent.proven_candidates(4))
    allowed = agent.offer_choices()
    assert not agent.model_rows and not world.orders and not world.declines
    assert world.routed in ([], [tasks[3]])
    return dict(version=version, trial=trial, shopper_seed=seed, step=step["step"],
                requirement=modified["items"][3]["musts"], candidates=candidates,
                choice_satisfied=allowed, messages=world.messages, heard=world.hearing(3)["heard"])


def main(root):
    controls = {"v24": OLD["PLAN"]["HASHES"]["v24"],
                "v25": read(HERE / "results-Codex.json")["manifest"]["hashes"]["v25"]}
    for version, pin in controls.items():
        assert sha256((FORK / ("agent_" + version + ".py")).read_bytes()).hexdigest() == pin
    report = dict(sources=controls, cases={})
    for cell in ("KE6", "smoke-basket"):
        disk, brief = recorded(root, cell)
        trials = [(24, "recorded"), (25, "recorded")]
        trials.extend([(25, "full item name"), (25, "alternate wording")] if cell == "KE6"
                      else [(25, "field label")])
        report["cases"][cell] = dict(task=disk["task"], prefix=len(disk["calls"]) - 1,
                                     edit_steps=[i for i, c in enumerate(disk["canonical_calls"], 1)
                                                 if c["name"] == "put_quantity"],
                                     item=brief["items"][3]["name"],
                                     tests=[probe(disk, brief, *args) for args in trials])
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
