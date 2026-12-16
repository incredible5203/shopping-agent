"""Check the real agent_main boundary with a private, scripted episode. No network."""
import io
import json
import runpy
import sys
from contextlib import redirect_stderr, redirect_stdout
from types import SimpleNamespace
from unittest.mock import patch


class OfflineProxy:
    def __init__(self, **options):
        pass


with patch.dict(sys.modules, {"src.agent.proxy_client": SimpleNamespace(ProxyClient=OfflineProxy)}):
    entry = runpy.run_path(sys.argv[1])["agent_main"]

actions = ("run", "finish", "bare_finish")
crash = {"kind": "crash"}
counters = {"kind": "calls", "requests": 7, "model_calls": 2, "steps": 3}


def check(case, failures, terminal=False):
    calls = []

    class Episode:
        finished = False
        env = SimpleNamespace(count=7)
        model_rows = ["private model text"] * 2
        step_rows = ["private store result"] * 3

        def __init__(self, data):
            self.trace = [{"kind": "brief", "brief": data["goal"]}]
            if failures is None:
                raise ValueError("private setup error")

        def act(self, name):
            calls.append(name)
            if len(calls) <= failures:
                self.finished = terminal and len(calls) == failures
                raise RuntimeError("private shopper reply")
            return self.trace

        def run(self):
            return self.act("run")

        def finish(self):
            return self.act("finish")

        def bare_finish(self):
            return self.act("bare_finish")

    output = io.StringIO()
    with patch.dict(entry.__globals__, Loom=Episode), redirect_stdout(output), redirect_stderr(output):
        result = entry({"goal": "private shopper request"})
    expected = [crash] if failures is None else [crash] * failures + [counters]
    count = 0 if failures is None else failures + int(not terminal)
    assert calls == list(actions[:count]), (case, calls)
    assert result == expected and not output.getvalue(), case
    print(json.dumps({"case": case, "actions": calls, "passed": True}))


check("construction failed", None)
check("normal", 0)
check("finish recovered", 1)
check("bare finish recovered", 2)
check("all failed", 3)
check("finished before run raised", 1, True)
check("finished before finish raised", 2, True)
