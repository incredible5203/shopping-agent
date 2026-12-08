"""Classify paired native records (control versus current, or run A versus run B).

Records are compared per test node or per replay case label, episode by
episode in execution order. Candidate identity strings are excluded (control
v18/v16 versus current v19/v17); the canonical candidate *file* is compared.

Episode categories (first matching wins):
  identical                       every normalized record equal
  safety_gain                     control ordered, current did not, and the
                                  node's own test failed under control but
                                  passes under current
  lost_completion                 control ordered, current did not, otherwise
  gain                            current orders where control did not, and
                                  the node's own test passes under current
  new_order_unverified            current orders where control did not, but
                                  no passing test oracle (or a failing one)
  target_quantity_payable_change  both ordered, order records differ
  dialogue_change                 orders equal, shopper messages/replies differ
  resource_only_change            orders and dialogue equal; calls/inference differ
  other_change                    only finish/exception/trace metadata differs
Replay cases have no test oracle: every non-identical replay episode, and every
pytest change not decided by a control-fail -> current-pass transition, is
flagged `adjudication_required`. A test outcome is evidence, not a semantic
oracle; exit codes and console text are never used.

R16 copy: reads gzip-stored raw records transparently.

Usage: python3 compare.py DIR_A DIR_B [--labels control current] [--output FILE]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rawstore

ORDER_FIELDS = ("orders", "purchases", "bought", "order_info")


def load(folder: Path):
    nodes, errors, meta = {}, [], {"stray": [], "sessions": [], "late_calls": 0, "late_examples": []}
    # R16: raw records may be stored as deterministic gzip (rawstore); read either form.
    jsonl = sorted({p.name[:-3] if p.name.endswith(".gz") else p.name for p in list(folder.glob("*.jsonl")) + list(folder.glob("*.jsonl.gz"))})
    for name in jsonl:
        path = folder / name
        for number, line in enumerate(rawstore.read_text(path, errors="strict").splitlines(), 1):
            try:
                row = json.loads(line)
            except ValueError:
                errors.append({"file": path.name, "line": number, "error": "invalid json"})
                continue
            if row.get("kind") == "node":
                key = "pytest::" + row["node"]
                if key in nodes:
                    errors.append({"file": path.name, "node": row["node"], "error": "duplicate node"})
                nodes[key] = {"outcome": row["outcome"], "failure_text": row.get("failure_text"),
                              "episodes": row["episodes"]}
            elif row.get("kind") == "late":
                # Calls on proxies of already finished nodes (abandoned harness threads); reported, never compared.
                meta["late_calls"] += len(row["calls"])
                meta["late_examples"].extend(dict(call, during=row["during"]) for call in row["calls"][:3])
            elif row.get("kind") == "stray":
                meta["stray"].append({"file": path.name, "before": row["before"], "episodes": len(row["episodes"])})
            elif row.get("kind") == "session":
                meta["sessions"].append({"file": path.name, "exitstatus": row["exitstatus"],
                                         "stray_episodes": len(row["stray_episodes"]),
                                         "late_calls_at_session_end": len(row.get("late_calls", [])),
                                         "instrumented_methods": len(row["instrumented_methods"])})
    replay = sorted({p.name[:-3] if p.name.endswith(".gz") else p.name for p in list(folder.glob("*.json")) + list(folder.glob("*.json.gz"))})
    for name in replay:
        data = json.loads(rawstore.read_text(folder / name, errors="strict"))
        meta["late_calls"] += len(data.get("late_calls", []))
        if data.get("error"):
            errors.append({"file": path.name, "replay_error": data["error"]})
        seen = {}
        for chunk in data["cases"]:
            seen[chunk["label"]] = seen.get(chunk["label"], 0) + 1
            suffix = "" if seen[chunk["label"]] == 1 else "#%d" % seen[chunk["label"]]
            nodes["replay::" + data["case"] + "::" + chunk["label"] + suffix] = {
                "outcome": None, "failure_text": None, "episodes": chunk["episodes"]}
    return nodes, errors, meta


def order_view(episode):
    world = episode.get("world") or {}
    present = [field for field in ORDER_FIELDS if field in world]
    if present:
        values = {field: world[field] for field in present if world[field] not in (None, [], {}, False, "", 0)}
        return {"source": "world", "value": values} if values else None
    calls = [[row["name"], row["args"]] for row in episode.get("terminal_calls", [])]
    return {"source": "terminal_calls", "value": calls} if calls else None


IGNORE_EVENTS = False  # set by --ignore-events: compare runs made by tracers with different event-marker formats


def views(episode):
    candidate = episode.get("candidate") or {}
    return {
        "candidate_file": [candidate.get("file"), candidate.get("external_sha256")],
        "order": order_view(episode),
        "terminal_calls": episode.get("terminal_calls"),
        "world": episode.get("world"),
        "finished": episode.get("finished"),
        "dialogue": episode.get("dialogue"),
        "resources": {key: episode.get(key) for key in ("env_counts", "env_steps", "inference_counts", "inference_calls")},
        "sequence": episode.get("env_sequence"),
        "events": None if IGNORE_EVENTS else episode.get("env_events"),
        "exceptions": [episode.get("exceptions"), episode.get("trace_errors")],
    }


def classify(a, b, outcome_a, outcome_b):
    va, vb = views(a), views(b)
    if va == vb:
        return "identical", False
    ordered_a, ordered_b = va["order"] is not None, vb["order"] is not None
    oracle = outcome_a is not None
    if ordered_a and not ordered_b:
        if oracle and outcome_a != "passed" and outcome_b == "passed":
            return "safety_gain", False
        return "lost_completion", True
    if ordered_b and not ordered_a:
        if oracle and outcome_b == "passed" and outcome_a != "passed":
            return "gain", False
        return ("gain" if oracle and outcome_b == "passed" else "new_order_unverified"), True
    if va["order"] != vb["order"] or va["terminal_calls"] != vb["terminal_calls"] or va["world"] != vb["world"]:
        return "target_quantity_payable_change", True
    if va["dialogue"] != vb["dialogue"]:
        return "dialogue_change", True
    if va["resources"] != vb["resources"] or va["sequence"] != vb["sequence"]:
        return "resource_only_change", True
    return "other_change", True


def differing(va, vb):
    return {key: {"a": va[key], "b": vb[key]} for key in va if va[key] != vb[key]}


def compare_nodes(nodes_a, nodes_b, labels):
    summary = {"nodes": {}, "episodes": {}}
    changed = {}
    for key in sorted(set(nodes_a) | set(nodes_b)):
        a, b = nodes_a.get(key), nodes_b.get(key)
        if a is None or b is None:
            category = "missing_in_" + (labels[0] if a is None else labels[1])
            summary["nodes"][category] = summary["nodes"].get(category, 0) + 1
            changed[key] = {"category": category}
            continue
        episodes = []
        sorted_concurrent = False
        concurrent = lambda rows: sum(row.get("thread_main") is False or bool(row.get("worker_pid")) for row in rows) >= 2
        if concurrent(a["episodes"]) and concurrent(b["episodes"]):
            # R16: episodes of concurrently running child threads have no stable
            # first-call order; pair them as an order-independent multiset.
            canonical = lambda row: json.dumps(views(row), sort_keys=True, default=str)
            a = dict(a, episodes=sorted(a["episodes"], key=canonical))
            b = dict(b, episodes=sorted(b["episodes"], key=canonical))
            sorted_concurrent = True
            summary["concurrent_nodes_sorted"] = summary.get("concurrent_nodes_sorted", 0) + 1
        count = max(len(a["episodes"]), len(b["episodes"]))
        for index in range(count):
            ea = a["episodes"][index] if index < len(a["episodes"]) else None
            eb = b["episodes"][index] if index < len(b["episodes"]) else None
            if ea is None or eb is None:
                category, adjudicate = "episode_set_change", True
                detail = {"a": ea and views(ea), "b": eb and views(eb)}
            else:
                category, adjudicate = classify(ea, eb, a["outcome"], b["outcome"])
                detail = differing(views(ea), views(eb)) if category != "identical" else None
            summary["episodes"][category] = summary["episodes"].get(category, 0) + 1
            if category != "identical":
                episodes.append({"index": index, "category": category, "adjudication_required": adjudicate,
                                 "candidate": (ea or eb).get("candidate"), "differences": detail})
        outcome_changed = a["outcome"] != b["outcome"]
        if not episodes and not outcome_changed:
            node_category = "identical"
        elif not episodes:
            node_category = "test_outcome_only"
        else:
            node_category = "changed"
        summary["nodes"][node_category] = summary["nodes"].get(node_category, 0) + 1
        if node_category != "identical":
            changed[key] = {"category": node_category, "concurrent_episodes_sorted": sorted_concurrent,
                            "outcomes": {labels[0]: a["outcome"], labels[1]: b["outcome"]},
                            "failure_text": {labels[0]: a["failure_text"], labels[1]: b["failure_text"]},
                            "episode_counts": [len(a["episodes"]), len(b["episodes"])],
                            "episode_categories": sorted({row["category"] for row in episodes}),
                            "episodes": episodes}
    return summary, changed


def compare_dirs(dir_a: Path, dir_b: Path, labels=("a", "b")):
    nodes_a, errors_a, meta_a = load(Path(dir_a))
    nodes_b, errors_b, meta_b = load(Path(dir_b))
    summary, changed = compare_nodes(nodes_a, nodes_b, labels)
    summary.update({
        "labels": list(labels),
        "records": {labels[0]: len(nodes_a), labels[1]: len(nodes_b)},
        "pytest_nodes": {labels[0]: sum(k.startswith("pytest::") for k in nodes_a),
                         labels[1]: sum(k.startswith("pytest::") for k in nodes_b)},
        "replay_cases": {labels[0]: sum(k.startswith("replay::") for k in nodes_a),
                         labels[1]: sum(k.startswith("replay::") for k in nodes_b)},
        "episodes_total": {labels[0]: sum(len(v["episodes"]) for v in nodes_a.values()),
                           labels[1]: sum(len(v["episodes"]) for v in nodes_b.values())},
        "nodes_without_episodes": {labels[0]: sum(not v["episodes"] for v in nodes_a.values()),
                                   labels[1]: sum(not v["episodes"] for v in nodes_b.values())},
        "test_outcomes": {label: {o: sum(v["outcome"] == o for v in nodes.values() if v["outcome"] is not None)
                                  for o in ("passed", "failed", "error", "skipped")}
                          for label, nodes in ((labels[0], nodes_a), (labels[1], nodes_b))},
        "record_errors": errors_a + errors_b,
        "late_calls_excluded": {labels[0]: meta_a["late_calls"], labels[1]: meta_b["late_calls"]},
        "adjudication_required": sum(any(e["adjudication_required"] for e in row.get("episodes", []))
                                     for row in changed.values()),
    })
    return {"summary": summary, "meta": {labels[0]: meta_a, labels[1]: meta_b}, "changed": changed}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("a")
    parser.add_argument("b")
    parser.add_argument("--labels", nargs=2, default=["a", "b"])
    parser.add_argument("--output")
    parser.add_argument("--ignore-events", action="store_true")
    args = parser.parse_args()
    global IGNORE_EVENTS
    IGNORE_EVENTS = args.ignore_events
    result = compare_dirs(Path(args.a), Path(args.b), tuple(args.labels))
    result["summary"]["ignore_events"] = IGNORE_EVENTS
    if args.output:
        with open(args.output, "x", encoding="utf-8") as handle:
            json.dump(result, handle, indent=1, sort_keys=True, ensure_ascii=False)
            handle.write("\n")
    print(json.dumps(result["summary"], indent=1, sort_keys=True))
    return 0 if not result["summary"]["record_errors"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
