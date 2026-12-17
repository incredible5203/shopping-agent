"""Strict cross replay from private/oro. Arguments: agent.py v24-paid v25-paid.

The native version first reproduces each history, including all observations.
Only an identical request can consume its archived response. Changed requests
end the measured prefix. Separate, explicitly scripted trials use no archived
reply at or after their branch. All environments and proxy clients are local.
"""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
PLAN = runpy.run_path(str(HERE.parent / "v26-plan/replay-Codex.py"))
LIB, JUDGE, CELLS = PLAN["LIB"], PLAN["JUDGE"], PLAN["CELLS"]
BASE = FORK / "agent_v25.py"


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def common(xs, ys):
    return next((i for i, (x, y) in enumerate(zip(xs, ys)) if x != y), min(len(xs), len(ys)))


def state(world):
    return dict(actions=len(world.calls), cart=dict(JUDGE.cart_signature(world.trolley)),
                contacts=len(world.messages), orders=len(world.orders), declines=len(world.declines),
                termination=world.termination_code, end_reason=world.end_reason)


def local_answer(agent, body, script):
    if script == "credit_failure":
        return None, dict(kind="upstream", status=402, body="Insufficient credits")
    assert script in ("decline", "decline_with_cost")
    name = agent.roles["refuse"]
    args = agent.quiet(name, dict(agent.brief.get("refuse_args") or {}))
    assert agent.is_refuse(name, args) and name in [t["function"]["name"] for t in body["tools"]]
    action = dict(id="script_decline", type="function", function=dict(name=name, arguments=json.dumps(args)))
    message = dict(role="assistant", content=None, tool_calls=[action])
    return dict(choices=[dict(message=message, finish_reason="tool_calls")],
                usage=dict(prompt_tokens=0, completion_tokens=0, cost=0.006 if script == "decline_with_cost" else 0)), None


def replay(path, ep, disk, rows, provider, branch=None, native_states=None):
    if provider:
        helper = LIB["timed_helper"]({25: path})
        last = rows[-1]
        helper["run"].__globals__["completed_at"] = [
            ep["wall_seconds"] - last["elapsed"] + row["elapsed"]
            - (last["response"]["created"] - row["response"]["created"]) for row in rows]
    else:
        helper = runpy.run_path(str(LIB["HELPER"]))
        helper["PATHS"][25] = path
    LIB["offline"].configure_world(helper, disk)
    module = helper["module_for"](25)
    helper["run"].__globals__["module_for"] = lambda _: module
    run = module.Loom.run
    states = []
    scripted = {}
    endpoints = []
    agents = []

    def observe(agent):
        agents.append(agent)
        proxy = module._env
        original = proxy._inference

        def request(body):
            index = proxy.index
            if branch is not None and index == branch[0]:
                if scripted:
                    assert scripted["kind"] == "decline" and not scripted["followup_402"]
                    scripted["followup_402"] = True
                    return local_answer(agent, body, "credit_failure")
                assert digest(body) == branch[1]
                scripted.update(kind=branch[2], followup_402=False,
                                start=state(proxy.world), matched=index)
                return local_answer(agent, body, branch[2])
            states.append(state(proxy.world))
            if native_states is not None and index < len(rows) and body == rows[index]["request"]:
                # Do not let a coincidentally identical prompt mask divergent store facts.
                w, expected = proxy.world, native_states[index]
                assert states[-1] == expected, (ep["task"], index)
                for key in ("calls", "canonical_calls", "canonical_observations"):
                    assert getattr(w, key) == disk[key][:expected["actions"]], (ep["task"], index, key)
            # The pinned helper compares the entire body before serving any reply.
            return original(body)

        if branch:
            environment = proxy._environment

            def dispatch(body):
                w = proxy.world
                start = len(w.calls)
                result = environment(body)
                if scripted:
                    for command in w.canonical_calls[start:]:
                        if command["name"] not in ("contrast_products", "put_quantity", "submit_purchase", "decline"):
                            continue
                        frames = []
                        frame = sys._getframe(1)
                        while frame and len(frames) < 14:
                            if frame.f_globals is vars(module):
                                frames.append(frame.f_code.co_name)
                            frame = frame.f_back
                        endpoints.append(dict(action=command, stack=frames))
                return result

            proxy._environment = dispatch
        proxy._inference = request
        return run(agent)

    module.Loom.run = observe
    result, actions = LIB["replay"](helper, 25, rows, ep)
    proxy = module._env
    world = proxy.world
    agent, = agents
    assert actions == world.calls and not proxy.diverged
    assert len(proxy.requests) == proxy.index == result["matched_calls"]
    assert proxy.requests == [row["request"] for row in rows[:proxy.index]]
    if branch:
        assert scripted and proxy.index == branch[0] and len(states) == proxy.index
        suffix = world.canonical_calls[scripted["start"]["actions"]:]
        kinds = [c["name"] for c in suffix]
        scripted.update(end=state(world), scripted_model_calls=1 + int(scripted["followup_402"]),
                        store_counts={k: kinds.count(k) for k in sorted(set(kinds))}, endpoints=endpoints,
                        suffix_sha256=digest(suffix))
        assert scripted["end"]["contacts"] == scripted["start"]["contacts"]
        assert scripted["end"]["orders"] + scripted["end"]["declines"] == 1
        if branch[2] == "credit_failure":
            assert kinds == ["decline"] and scripted["end"]["cart"] == scripted["start"]["cart"]
        return scripted

    stop = result.get("first_change")
    if stop:
        assert stop == proxy.index + 1 == len(states) and not result.get("same")
    else:
        assert len(states) == proxy.index
    prefix = min(common(actions, disk["calls"]), common(world.canonical_calls, disk["canonical_calls"]),
                 common(world.canonical_observations, disk["canonical_observations"]))
    exact = bool(result.get("same") and prefix == len(actions) == len(disk["calls"])
                 and world.messages == disk["messages"] and world.replies == disk["replies"]
                 and world.termination_code == disk["termination_code"] and world.end_reason == disk["end_reason"])
    compact = dict(exact=exact, matched=proxy.index, stop=stop, store_prefix=prefix, end=state(world))
    # Include the entire unserved prompt, normalized trace, all shopper messages,
    # arguments, responses, cart snapshots and order outcomes in the comparison.
    fingerprint = digest([result, actions, world.canonical_calls, world.canonical_observations,
                          world.orders, world.declines, world.messages, world.replies, states, compact])
    return dict(summary=compact, fingerprint=fingerprint, states=states, agent=agent,
                world=world, request=result.get("next_request"))


def estimate(a, body):
    # The miner prices plain content before the transport wraps text and adds
    # Anthropic cache breakpoints. Verify the inverse against the full payload.
    messages, markers = [], []
    model = body["model"]
    for i, message in enumerate(body["messages"]):
        content = message.get("content")
        if model.startswith("anthropic/") and isinstance(content, list):
            block, = content
            assert block["type"] == "text"
            if "cache_control" in block:
                markers.append(i)
            message = dict(message, content=block["text"])
        messages.append(message)
    build = type(a).call_model.__globals__["_request"]
    assert build("loop", model, messages, body["max_tokens"], body.get("tools")) == body
    start = len(a.trace)
    cost = a.call_guess(model, messages, "loop")
    cached = any(t["kind"] == "loop_guess" for t in a.trace[start:])
    return dict(cost_guess_usd=round(cost, 9), prefix_kept=a.prefix_kept(messages),
                cache_estimate_used=cached, cache_marker_indices=markers,
                fits=a.fits(model, messages, "loop"))


def investigate(path, ep, disk, rows, provider, frozen, trial):
    old, new = frozen["summary"], trial["summary"]
    record = dict(baseline=old, tested=new)
    n = new["matched"]
    if new["stop"] is None or n >= len(rows) or n >= old["matched"]:
        return dict(record, explanation="no comparable changed request")
    before, after = frozen["states"][n], trial["states"][n]
    p = before["actions"]
    a, b = rows[n]["request"], trial["request"]
    assert a != b and new["stop"] == n + 1
    old_w, new_w = frozen["world"], trial["world"]
    assert new_w.calls[:p] == old_w.calls[:p] == disk["calls"][:p]
    assert new_w.canonical_observations[:p] == old_w.canonical_observations[:p] == disk["canonical_observations"][:p]
    assert old_w.canonical_calls[:p] == new_w.canonical_calls[:p] == disk["canonical_calls"][:p]
    extra = new_w.canonical_calls[p:]
    assert [entry["name"] for entry in extra] == ["contrast_products"], extra
    assert (before | {"actions": p + 1}) == after and new["end"] == after
    assert frozen["states"][:n] == trial["states"][:n]
    assert not after["orders"] and not after["declines"]
    assert {k for k in a.keys() | b.keys() if a.get(k) != b.get(k)} == {"messages"}
    prefix = common(a["messages"], b["messages"])
    agent = trial["agent"]
    ids = extra[0]["args"]["chosen_listings"]
    missing, = agent.unheld_items()
    assert 2 <= len(ids) <= min(4, agent.compare_room())
    assert not (set(ids) & (set(agent.full) | set(agent.held_cart())))
    assert not agent.proven_candidates(missing)
    last = b["messages"][-1]
    content = last["content"]
    note = content if isinstance(content, str) else content[0]["text"]
    assert last["role"] == "user" and len(b["messages"]) == len(a["messages"])+1
    assert sum(i in note for i in ids) == 1
    record.update(prior=before, extra_comparison=extra[0], missing_item=missing,
                  proven_after=[], advisory_note=note, prompt=dict(
        original_sha256=digest(a), changed_sha256=digest(b), original_messages=len(a["messages"]),
        changed_messages=len(b["messages"]), common_messages=prefix,
        bytes_delta=len(json.dumps(b, ensure_ascii=False).encode()) - len(json.dumps(a, ensure_ascii=False).encode()),
        tools_unchanged=a.get("tools") == b.get("tools"), original=estimate(agent, a), tested=estimate(agent, b)),
        stepped=dict(cost_usd=round(agent.cost, 9), soft_usd=round(agent.limits.spend_soft, 9),
                     steps_left=agent.left(), tail=agent.tail(), model_room_s=round(agent.model_room(), 3)))
    scripted = {}
    for kind in ("decline", "decline_with_cost", "credit_failure"):
        pair = {}
        for label, src, body in (("v25", BASE, a), ("tested", path, b)):
            arm = replay(src, ep, disk, rows, provider, (n, digest(body), kind), frozen["states"])
            assert arm["start"] == (before if label == "v25" else after)
            pair[label] = arm
        assert pair["tested"]["scripted_model_calls"] <= pair["v25"]["scripted_model_calls"]
        pair["same_post_decision_actions"] = pair["tested"]["suffix_sha256"] == pair["v25"]["suffix_sha256"]
        pair["v25_automatic_purchase"] = bool(pair["v25"]["end"]["orders"])
        pair["tested_automatic_purchase"] = bool(pair["tested"]["end"]["orders"])
        assert not pair["tested_automatic_purchase"]
        tested = pair["tested"]
        assert tested["end"]["cart"] == tested["start"]["cart"] and tested["end"]["termination"] == "declined"
        assert not ({"submit_purchase", "put_quantity", "contrast_products"} & tested["store_counts"].keys())
        ends = [pair[label]["end"] for label in ("v25", "tested")]
        pair["same_terminal_cart"] = ends[0]["cart"] == ends[1]["cart"]
        scripted[kind] = pair
    record["scripted"] = scripted
    return record

def records(version, root, name):
    os.environ["REPLICA_SHOPPER_SEED"] = "0"
    native = FORK / ("agent_" + version + ".py")
    pin = JUDGE.read(native.with_suffix(".json"))["artifact"]["sha256"]
    assert LIB["digest"](native) == pin
    folder = root / f"{name}-{version}-s0"
    for filename, hash_value in PLAN["HISTORY"][name][version]["records_sha256"].items():
        assert LIB["digest"](folder / filename) == hash_value
    _, episodes = JUDGE.load_run(folder, pin, CELLS[name][1])
    groups = defaultdict(list)
    with (folder / "calls.jsonl").open() as stream:
        for record in map(json.loads, stream):
            groups[record["episode"]].append(record)
    assert set(groups) == {ep["episode"] for ep in episodes}
    for ep in sorted(episodes, key=lambda e: e["task"]):
        disk = JUDGE.read(folder / "worlds" / f"X0-{ep['task']}.json")
        yield native, ep, disk, groups[ep["episode"]]


def study(job):
    path, pin, version, root, name = job
    assert LIB["digest"](path) == pin
    out = []
    for native, ep, disk, rows in records(version, root, name):
        for provider in (False, True):
            original = replay(native, ep, disk, rows, provider)
            if original["summary"]["exact"]:
                break
        assert original["summary"]["exact"], (name, ep["task"], original["summary"])
        frozen = original if version == "v25" else replay(BASE, ep, disk, rows, provider, native_states=original["states"])
        trial = replay(path, ep, disk, rows, provider, native_states=original["states"])
        changed = frozen["fingerprint"] != trial["fingerprint"]
        summary = trial["summary"]
        item = dict(cell=name, task=ep["task"], provider=provider, recorded=len(rows),
                    recorded_actions=len(disk["calls"]), credited=bool(ep["verdict"]["correct"]),
                    repeat=sum(c["name"] == "submit_purchase" for c in disk["canonical_calls"]) > 1,
                    v25_exact=frozen["summary"]["exact"], tested_exact=summary["exact"],
                    matched=summary["matched"], stop=summary["stop"], prefix=summary["store_prefix"],
                    end=summary["end"]["termination"], changed=changed)
        if changed:
            item["comparison"] = investigate(path, ep, disk, rows, provider, frozen, trial)
        elif not summary["exact"]:
            item["existing_divergence"] = dict(end=summary["end"], unserved_prompt_sha256=digest(trial["request"]))
        out.append(item)
    return version, out


def main(path, previous, current):
    pin = LIB["digest"](path)
    jobs = [(path, pin, version, root, name) for name in CELLS
            for version, root in (("v24", previous), ("v25", current))]
    grouped = defaultdict(list)
    with ProcessPoolExecutor(max_workers=5) as pool:
        for version, rows in pool.map(study, jobs):
            grouped[version].extend(rows)
    assert LIB["digest"](path) == pin
    report = {}
    for version, rows in grouped.items():
        assert len(rows) == 74
        same = [r for r in rows if r["tested_exact"]]
        changes = [r for r in rows if r["changed"]]
        report[version] = dict(native_reproduced=len(rows), provider_estimate=sum(r["provider"] for r in rows),
            v25_exact=sum(r["v25_exact"] for r in rows), candidate_exact=len(same),
            unchanged_from_v25=len(rows)-len(changes), credited=sum(r["credited"] for r in rows),
            credited_exact=sum(r["credited"] for r in same),
            credited_repeated_exact=sum(r["credited"] and r["repeat"] for r in same),
            matched_requests=sum(r["matched"] for r in rows), recorded_requests=sum(r["recorded"] for r in rows),
            exact_store_prefix=sum(r["prefix"] for r in rows), recorded_store=sum(r["recorded_actions"] for r in rows),
            preexisting=[r for r in rows if "existing_divergence" in r], changed=changes,
            all_histories_sha256=digest(rows))
    return dict(candidate=pin, v25=LIB["digest"](BASE),
                method=["Exact archived requests only. A changed input ends recorded replay before its reply.",
                        "Separate zero-cost and $0.006 synthetic model declines use a local 402 if another request follows.",
                        "Direct 402 simulates depleted credit. No script is a recorded continuation or a paid score.",
                        "Cache markers are zero-based. Cost estimates use plain text before provider serialization."],
                histories=report)


if __name__ == "__main__":
    print(json.dumps(main(*map(Path, sys.argv[1:])), indent=2))
