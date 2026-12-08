"""Pytest plugin (load with `-p pytest_paired_trace`) for the R15 paired gate.

The tracer is installed at plugin import, before test modules are collected, so
every proxy class defined by an instrumented test/helper module is wrapped.
Episodes are attributed to the node whose setup/call/teardown created them.
Test outcomes are recorded per phase; failure text is kept separately because
it may contain process-specific details and is never part of record equality.
"""
from __future__ import annotations

import json
import os

import paired_tracer as tracer

tracer.install(os.environ["PAIRED_TRACE_ROOTS"].split(os.pathsep), os.environ["PAIRED_TREE_ROOT"])
_OUTPUT = open(os.environ["PAIRED_TRACE_OUT"], "x", encoding="utf-8")
_OUTCOMES: dict[str, dict] = {}
_MESSAGES: dict[str, str] = {}


def _write(row):
    _OUTPUT.write(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n")
    _OUTPUT.flush()


def pytest_runtest_logstart(nodeid, location):
    stray = tracer.drain()
    if stray:
        _write({"kind": "stray", "before": nodeid, "episodes": stray})
    _OUTCOMES[nodeid] = {}
    tracer.SCOPE = nodeid


def pytest_runtest_logreport(report):
    _OUTCOMES.setdefault(report.nodeid, {})[report.when] = report.outcome
    if report.failed and report.nodeid not in _MESSAGES:
        crash = getattr(getattr(report, "longrepr", None), "reprcrash", None)
        _MESSAGES[report.nodeid] = (getattr(crash, "message", None) or str(report.longrepr))[:400]


def pytest_runtest_logfinish(nodeid, location):
    phases = _OUTCOMES.pop(nodeid, {})
    if any(value == "failed" for value in phases.values()):
        outcome = "failed" if phases.get("call") == "failed" else "error"
    elif any(value == "skipped" for value in phases.values()):
        outcome = "skipped"
    else:
        outcome = "passed"
    episodes = tracer.drain()
    late = tracer.take_late()
    if late:
        _write({"kind": "late", "during": nodeid, "calls": late})
    _write({"kind": "node", "node": nodeid, "outcome": outcome, "phases": phases,
            "failure_text": _MESSAGES.pop(nodeid, None), "episodes": episodes})


def pytest_sessionfinish(session, exitstatus):
    stray = tracer.drain()
    _write({"kind": "session", "exitstatus": int(exitstatus), "stray_episodes": stray, "late_calls": tracer.take_late(),
            "instrumented_methods": sorted(set(tracer.INSTRUMENTED))})
    _OUTPUT.close()
