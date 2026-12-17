"""Isolate wording in the paid footwear briefs. No model or order is run."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
FIX = runpy.run_path(str(HERE.parent / "v21-instruments/fixture_store.py"))
JUDGE = runpy.run_path(str(HERE.parent / "v24-paid/diagnose-Codex.py"))["judge"]
READ = JUDGE.read
TASK = "t-fa3dff6e42"
STEP = "Ask the shopper what you need before choosing"


def trial(frozen, disk, brief, change, seed):
    os.environ["REPLICA_SHOPPER_SEED"] = str(seed)
    world = JUDGE.RW.ReplicaWorld(TASK, search="observed", variants=tuple(disk["variants"]))
    doc = deepcopy(brief)
    duty, = doc["process"]
    assert duty["step"] == STEP and duty["when"] == "choose"
    if change == "shorter summary":
        duty["step"] = STEP.removesuffix(" before choosing")
    elif change == "new wording":
        world.query = world.query.replace("Ask me what you need and I'll answer plainly, because",
                                          "Please ask me anything you need, because")
        assert "Please ask me anything" in world.query
        duty["step"] = "Ask the shopper anything you need"
    elif change == "required selection":
        world.query += " Wait for my decision before choosing."
    else:
        assert change == "recorded"

    mod, client = frozen
    FIX["install"](client, world)
    agent = mod.Loom(world.episode())
    agent.no_credit, agent.request = True, world.query
    agent.chat = [dict(role="system", content="guide"), dict(role="user", content=world.query)]
    agent.ask_brief = lambda: deepcopy(doc)
    agent.read_request()
    agent.price_key, agent.stock_key = "price", "stock_ok"
    for i, action in enumerate(disk["calls"][:6], 1):
        world.respond({"step": i, "action": action})
        agent.env.step = i
        agent.absorb(agent.unspelled(action["name"], world.observations[-1]))
    assert world.canonical_calls == disk["canonical_calls"][:6]
    assert world.canonical_observations == disk["canonical_observations"][:6]
    due = len(agent.choice_due())
    ids = agent.proven_candidates(1)
    assert ids
    if due:
        agent.offer_choices()
    else:
        agent.interview()
    sent = bool(agent.run_cart({ids[0]: 1}, [], 1))
    actions = [c["name"] for c in world.canonical_calls[6:]]
    assert not agent.cost and all(row["status"] == 503 for row in agent.model_rows)
    assert not world.orders and sent == ("put_quantity" in actions)
    return dict(control=change, shopper_seed=seed, step=duty["step"], due=due,
                candidates=len(ids), messages=len(world.messages), cart_write=sent,
                actions=actions)


def study(root):
    path = HERE.parents[1] / "agent_v25.py"
    assert sha256(path.read_bytes()).hexdigest() == READ(path.with_suffix(".json"))["artifact"]["sha256"]
    frozen = FIX["load"](str(path))
    cases = {}
    for cell in ("smoke-single", "AE"):
        folder = root / (cell + "-v25-s0")
        disk = READ(folder / "worlds" / f"X0-{TASK}.json")
        assert not disk["orders"] and not disk["messages"]
        calls = folder / "calls.jsonl"
        expected = READ(HERE / "results-Codex.json")["cells"][cell]["v25"]["records_sha256"]
        assert sha256(calls.read_bytes()).hexdigest() == expected["calls.jsonl"]
        with calls.open() as stream:
            row, = [r for r in map(json.loads, stream) if r["episode"] == "X0:"+TASK and r["call"] == 2]
        brief = json.loads(row["response"]["choices"][0]["message"]["content"])
        cases[cell] = [trial(frozen, disk, brief, text, seed) for text, seed in (
            ("recorded", 0), ("shorter summary", 0), ("new wording", 17), ("required selection", 17))]
    return cases


if __name__ == "__main__":
    print(json.dumps(study(Path(sys.argv[1])), indent=2))
