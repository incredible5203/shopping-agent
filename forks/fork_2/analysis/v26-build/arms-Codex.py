"""Offline v26 isolation. Run with candidate.py, v24-paid, v25-paid from private/oro.

Use the same pinned worlds, requests and clock as replay-Codex. A fresh replica
can answer the extra store read. No archived inference follows any changed
action, observation, request body or tool definition. No scripted continuation.
"""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
import json
from pathlib import Path
import runpy
import sys
import tempfile

HERE = Path(__file__).resolve().parent
R = runpy.run_path(str(HERE / "replay-Codex.py"))
RESERVE = runpy.run_path(str(HERE / "reserve-Codex.py"))
LIB, BASE, DIGEST = R["LIB"], R["BASE"], R["digest"]
ARMS = ("frozen", "cleanup", "read_only", "integrated")


class StoreStop(BaseException):
    """Stop through ordinary error handlers before serving an identical request on a changed history."""


def checked(path, ep, disk, rows, clock, native, arm):
    # The replay helper already compares the entire model request. Add a check
    # for the complete store trajectory before allowing it to consume a reply.
    original = LIB["replay"]
    captured = {}
    offers = []

    def guarded(helper, version, records, episode):
        module = helper["run"].__globals__["module_for"](version)
        run = module.Loom.run
        if arm in ("read_only", "integrated"):
            compare = module.Loom.compare_gap

            def observe_gap(agent):
                start = len(module._env.world.calls)
                note = compare(agent)
                stop = len(module._env.world.calls)
                if start != stop or note:
                    offers.append(dict(start=start, stop=stop, note_sha256=DIGEST(note) if note else None))
                return None if arm == "read_only" else note
            module.Loom.compare_gap = observe_gap

        def start(agent):
            proxy = module._env
            world = proxy.world
            infer = proxy._inference

            def request(body):
                n = proxy.index
                if n < len(records) and body == records[n]["request"]:
                    size = native["states"][n]["actions"]
                    if (len(world.calls) != size or world.calls != disk["calls"][:size]
                            or world.canonical_calls != disk["canonical_calls"][:size]
                            or world.canonical_observations != disk["canonical_observations"][:size]
                            or R["state"](world) != native["states"][n]):
                        captured.update(request=deepcopy(body), world=world, matched=n)
                        raise StoreStop
                return infer(body)
            proxy._inference = request
            return run(agent)
        module.Loom.run = start
        return original(helper, version, records, episode)

    LIB["replay"] = guarded
    try:
        try:
            result = R["replay"](path, ep, disk, rows, clock)
        except StoreStop:
            w, n = captured["world"], captured["matched"]
            prefix = min(R["common"](getattr(w, key), disk[key]) for key in
                         ("calls", "canonical_calls", "canonical_observations"))
            summary = dict(exact=False, matched=n, stop=n+1, store_prefix=prefix, end=R["state"](w))
            result = dict(world=w, summary=summary, request=captured["request"], fingerprint=DIGEST(
                [summary, captured["request"], w.calls, w.canonical_calls, w.canonical_observations]))
    finally:
        LIB["replay"] = original
    result.update(offers=offers, store_stop=bool(captured))
    return result


def compare(left, right, rows):
    a, b = left["world"], right["world"]
    s, t = left["summary"], right["summary"]
    n = min(s["matched"], t["matched"])
    def body(result):
        return rows[n]["request"] if n < result["summary"]["matched"] else result["request"]
    p, q = body(left), body(right)
    def keys(x):
        return set(x) if x else set()
    changed = sorted(k for k in keys(p) | keys(q) if (p or {}).get(k) != (q or {}).get(k)
                     or (k in keys(p)) != (k in keys(q)))
    prefix = min(R["common"](getattr(a, k), getattr(b, k)) for k in
                 ("calls", "canonical_calls", "canonical_observations"))
    def first(w):
        return w.canonical_calls[prefix] if prefix < len(w.canonical_calls) else None
    return dict(common_inference=n, request_number=n+1 if p is not None or q is not None else None,
                changed_fields=changed, tools_changed="tools" in changed,
                request_sha256=[DIGEST(x) if x is not None else None for x in (p, q)],
                common_actions=prefix, first_different_actions=[first(a), first(b)],
                identical_store_history=all(getattr(a, k) == getattr(b, k) for k in
                    ("calls", "canonical_calls", "canonical_observations", "orders", "declines", "messages", "replies")),
                before=s, after=t)


def check_advisory(readonly, integrated):
    """Compare raw prompts first. Isolate cache metadata only for explaining the content delta."""
    if readonly["fingerprint"] == integrated["fingerprint"]:
        return
    before, after = readonly["request"], integrated["request"]
    assert readonly["summary"] == integrated["summary"]
    assert before and after and before == dict(after, messages=before["messages"])

    def unpack(body):
        messages, markers = deepcopy(body["messages"]), []
        for i, message in enumerate(messages, 1):
            blocks = message.get("content")
            for block in blocks if isinstance(blocks, list) else ():
                if isinstance(block, dict) and "cache_control" in block:
                    markers.append(dict(message=i, role=message["role"], control=block.pop("cache_control")))
        return messages, markers

    old, old_marks = unpack(before)
    new, new_marks = unpack(after)
    assert old == new[:-1]
    last = new[-1]
    content = last["content"]
    text = content if isinstance(content, str) else content[0]["text"]
    assert last["role"] == "user" and DIGEST(text) == integrated["offers"][-1]["note_sha256"]
    return dict(content_prefix_unchanged=True, note_hash_verified=True, previous_messages=len(old),
                integrated_messages=len(new), cache_markers_changed=old_marks != new_marks,
                previous_cache=old_marks, integrated_cache=new_marks)


def study(job):
    version, root, name, clean, path, pin = job
    assert LIB["digest"](path) == pin
    results = []
    for native_path, ep, disk, rows in R["records"](version, root, name):
        for clock in (False, True):
            native = R["replay"](native_path, ep, disk, rows, clock)
            if native["summary"]["exact"]:
                break
        assert native["summary"]["exact"]
        native.update(offers=[], store_stop=False)
        frozen = native if version == "v25" else checked(BASE, ep, disk, rows, clock, native, "frozen")
        cleaned = checked(clean, ep, disk, rows, clock, native, "cleanup")
        readonly = checked(path, ep, disk, rows, clock, native, "read_only")
        integrated = checked(path, ep, disk, rows, clock, native, "integrated")
        variants = dict(zip(ARMS, (frozen, cleaned, readonly, integrated), strict=True))
        assert readonly["offers"] == integrated["offers"]
        advisory = check_advisory(readonly, integrated)
        item = dict(cell=name, task=ep["task"], credited=bool(ep["verdict"]["correct"]), provider=clock,
                    recorded_requests=len(rows), recorded_actions=len(disk["calls"]), reads=integrated["offers"],
                    arms={k: dict(v["summary"], fingerprint=v["fingerprint"], store_stop=v["store_stop"])
                          for k, v in variants.items()})
        if advisory:
            item["advisory"] = advisory
        for label, a, b in (("cleanup_vs_frozen", frozen, cleaned), ("read_vs_cleanup", cleaned, readonly),
                            ("advisory_vs_read", readonly, integrated), ("integrated_vs_frozen", frozen, integrated)):
            if a["fingerprint"] != b["fingerprint"]:
                item[label] = compare(a, b, rows)
        results.append(item)
    return version, results


def summarize(episodes):
    assert len(episodes) == 74 and len({(e["cell"], e["task"]) for e in episodes}) == 74
    totals = {}
    for name in ARMS:
        a = [e["arms"][name] for e in episodes]
        totals[name] = dict(exact=sum(x["exact"] for x in a), matched_requests=sum(x["matched"] for x in a),
                            common_store_actions=sum(x["store_prefix"] for x in a),
                            credited_exact=sum(e["credited"] and e["arms"][name]["exact"] for e in episodes),
                            same_body_store_stops=sum(x["store_stop"] for x in a),
                            histories_sha256=DIGEST([x["fingerprint"] for x in a]))
    pairs = ("cleanup_vs_frozen", "read_vs_cleanup", "advisory_vs_read", "integrated_vs_frozen")
    changed = [{k: v for k, v in e.items() if k != "arms"} for e in episodes if any(k in e for k in pairs) or e["reads"]]
    return dict(native_reproduced=len(episodes), provider_clocks=sum(e["provider"] for e in episodes),
                recorded_requests=sum(e["recorded_requests"] for e in episodes),
                recorded_actions=sum(e["recorded_actions"] for e in episodes), arms=totals,
                differences={key: sum(key in e for e in episodes) for key in pairs}, changed=changed,
                history_index_sha256=DIGEST(episodes))


def main(path, previous, current):
    pin = LIB["digest"](path)
    assert LIB["digest"](BASE) == RESERVE["PIN"]
    with tempfile.TemporaryDirectory() as work:
        clean = Path(work) / "cleanup.py"
        clean.write_text(RESERVE["candidate"](RESERVE["SPACE"]["candidate"](RESERVE["MATRIX"]["clean"](BASE.read_text()))))
        stamp = LIB["digest"](clean)
        assert stamp == json.loads((HERE / "reserve-Codex.json").read_bytes())["sha256"]
        jobs = [(version, root, name, clean, path, pin) for name in R["CELLS"]
                for version, root in (("v24", previous), ("v25", current))]
        grouped = defaultdict(list)
        with ProcessPoolExecutor(max_workers=6) as pool:
            for version, episodes in pool.map(study, jobs):
                grouped[version].extend(episodes)
        assert LIB["digest"](clean) == stamp and LIB["digest"](path) == pin
    return dict(frozen=RESERVE["PIN"], cleanup=stamp, candidate=pin,
                histories={v: summarize(rows) for v, rows in grouped.items()})


if __name__ == "__main__":
    print(json.dumps(main(*map(Path, sys.argv[1:])), indent=2))
