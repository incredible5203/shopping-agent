"""Replay recorded real model responses (no paid calls) and trace where compile validation fails.

Usage: python3 -I replay_trace.py RUN_DIR
For each recorded episode it reloads the hash-verified artifact, returns the recorded
response bodies in order, and records every `return False` and raised exception inside
the compile/validation call tree, with source line numbers and line text.
"""
from __future__ import annotations

import collections
import copy
import json
from pathlib import Path
import sys
import threading

sys.path.insert(0, "/tmp/oro-private-test-deps")
sys.path.insert(0, "/work/_tensor/oro/private/oro/tests")
import r16_live_worlds as r16  # noqa: E402

RUN = Path(sys.argv[1]).resolve()
ROOTS = {"S0": {"compile_checked"}, "M0": {"validate_compilation"}}


class ReplayProxy(r16.HarnessProxy):
    def __init__(self, world, responses):
        super().__init__(world, responder=None, strict_models=True)
        self.responses = list(responses)

    def _inference(self, json_data):
        self.requests.append(copy.deepcopy(json_data))
        if not self.responses:
            return None, {"kind": "network", "status": None, "body": "no response (network error or timeout)"}
        status, body = self.responses.pop(0)
        if status == 200 and isinstance(body, dict):
            return copy.deepcopy(body), None
        return None, {"kind": "upstream", "status": status, "body": str(body)[:800]}


def trace_episode(slot, task, responses):
    path = next(RUN.glob(f"{slot}-*.py"))
    lines = path.read_text().splitlines()
    module = r16.load_engine(slot, path=path)
    world = r16.LiveWorld(task, search="complete")
    proxy = ReplayProxy(world, responses)
    module.ProxyClient = lambda **kwargs: proxy
    roots, depth, found = ROOTS[slot], [0], []
    target_file = str(path)

    def local(frame, event, arg):
        if frame.f_code.co_filename != target_file:
            return local
        if event == "return" and arg is False:
            found.append(("return False", frame.f_code.co_name, frame.f_lineno, lines[frame.f_lineno - 1].strip()[:220]))
        elif event == "exception":
            exc = arg[1]
            found.append(("raise", frame.f_code.co_name, frame.f_lineno, f"{type(exc).__name__}: {str(exc)[:300]}"))
        if event == "return" and frame.f_code.co_name in roots:
            depth[0] -= 1
        return local

    def global_trace(frame, event, arg):
        if frame.f_code.co_filename != target_file:
            return None
        if frame.f_code.co_name in roots:
            depth[0] += 1
            found.append(("enter", frame.f_code.co_name, frame.f_lineno, ""))
            return local
        return local if depth[0] > 0 else None

    events = []
    sys.settrace(global_trace)
    threading.settrace(global_trace)
    try:
        module.run_episode(world.episode(), telemetry=events)
    finally:
        sys.settrace(None)
        threading.settrace(None)
    return found, events


def main():
    calls = collections.defaultdict(list)
    for line in open(RUN / "calls.jsonl"):
        row = json.loads(line)
        if row.get("capped"):
            continue
        calls[row["episode"]].append((row.get("status"), row.get("response")))
    report = {}
    for episode, responses in calls.items():
        slot, task = episode.split(":", 1)
        found, events = trace_episode(slot, task, responses)
        report[episode] = found
        print("=" * 20, episode)
        # Show the first failure points and the last few, deduplicated in order.
        seen = []
        for row in found:
            if row not in seen:
                seen.append(row)
        for row in seen[:40]:
            print(*row, sep=" | ")
    (RUN / "replay-trace.json").write_text(json.dumps(report, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
