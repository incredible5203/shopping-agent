"""Report function entries during matching native replays. Requires CPython 3.12+.

The public ancestor supplies syntax trees only. Output is a CSV of witnesses,
one row per function counted as substantive by the fork's comparison script.
"""
import ast
from contextlib import redirect_stdout
import csv
import hashlib
import io
from pathlib import Path
import runpy
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import trace_cross as replay
from compare_checks import arguments
import source_similarity as similarity

SOURCE = Path('winners/research/consistency-2026-12-09/sources/06b18422-cab0-7988-8000-c61201e76116/agent.py')


def extra_states(path):
    """Reach the three remaining helpers through their callers with controlled inputs."""
    import checkout_paths as cases
    agent, client = cases.FIX['load'](str(path))
    ep, _ = cases.setup(agent, client, 'black', 'red', None)
    ep.judges = lambda *args: ['offline']
    ep.audit_call = lambda: {'fits': {'item 1': [cases.CHEAP]}, 'open': [], 'set_aside': []}
    assert ep.late_review() and cases.CHEAP in ep.leads
    yield 'late_review_lead'

    ep, _ = cases.setup(agent, client)
    labels = ['color', 'material', 'fit']
    ep.lanes[1] = labels.copy()
    ep.settle(1, labels, False, ['color: black'], True)
    assert ep.lanes[1] == labels[1:]
    yield 'partial_list_reply'

    need = 'color: the same color as the matching cap'
    for near_limit in (False, True):
        ep, _ = cases.setup(agent, client)
        ep.items[0].musts = [need]
        ep.refs = [(1, need)]
        if near_limit:
            ep.cost = ep.limits.spend_hard - 0.000001
        models = []
        ep.ask = lambda kind, prompt, choices: models.extend(choices) or {}
        ep.trail()
        assert models == ([agent.LIGHT] if near_limit else [agent.LIGHT, agent.HEAVY]), models
    yield 'unresolved_reference'


def offline_cases(path):
    """Run the same contracts on the target file. A hit indicates entry only."""
    for case in ('checkout_paths', 'record_checks', 'finish', 'review_v4_cases', 'refusals',
                 'ceiling', 'nested_schemas', 'picks', 'items', 'process_steps', 'approval_proof',
                 'late_buy', 'reading', 'decline_verify', 'evidence', 'near_hold_cases', 'budgets',
                 'choose_told', 'silent_search', 'check_overrule', 'overrule_strict', 'source_width'):
        script = Path(__file__).with_name(case + '.py')
        if not script.exists():
            script = replay.FORK / 'checks' / (case + '.py')
        argv = [str(script), str(path), *map(str, arguments(case))]
        with patch.object(sys, 'argv', argv), redirect_stdout(io.StringIO()):
            runpy.run_path(str(script), run_name='__main__')
        yield case
    yield from extra_states(path)


def entries(baseline, version, runs, output):
    path = (replay.FORK / f'agent_v{version}.py').resolve()
    functions, reachable, _ = similarity.reachable(ast.parse(path.read_text()))
    changed = {}
    for name, node in functions.items():
        if name in baseline and similarity.digest(node, True) == similarity.digest(baseline[name], True):
            continue
        first = min(p.lineno for p in [node, *node.decorator_list])
        changed[first, node.name] = name
    seen = {}
    extra = {}
    filename = str(path)
    current = set()

    def started(code, offset):
        if code.co_filename == filename:
            current.add((code.co_firstlineno, code.co_name))

    monitor = sys.monitoring
    tool = monitor.COVERAGE_ID
    monitor.use_tool_id(tool, 'replay')
    try:
        monitor.register_callback(tool, monitor.events.PY_START, started)
        for k in runs:
            rows, outcomes = replay.load_run(k)
            for number, expected in enumerate(outcomes, 1):
                current.clear()
                monitor.set_events(tool, monitor.events.PY_START)
                result, _ = replay.run(version, rows[expected['task']], expected)
                monitor.set_events(tool, 0)
                assert result['same']
                for entry in current & changed.keys():
                    seen.setdefault(changed[entry], []).append((k, number))
        current.clear()
        monitor.set_events(tool, monitor.events.PY_START)
        for case in offline_cases(path):
            for entry in current & changed.keys():
                extra.setdefault(changed[entry], case)
            current.clear()
    finally:
        monitor.set_events(tool, 0)
        monitor.register_callback(tool, monitor.events.PY_START, None)
        monitor.free_tool_id(tool)
    for name in sorted(changed.values()):
        hits = seen.get(name, [])
        first = hits[0] if hits else ('', '')
        output.writerow([version, name, functions[name].lineno, int(name in reachable), len(hits),
                         *first, extra.get(name, '')])


if __name__ == '__main__':
    data = SOURCE.read_bytes()
    assert hashlib.sha256(data).hexdigest() == '5f958d105e4e7575f9f1999c8ac78c734289b2d4b9fe90507b2cebf173f85a07'
    ancestor = similarity.functions(ast.parse(data))
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(['version', 'function', 'line', 'static_reachable', 'episodes', 'first_run',
                     'first_ordinal', 'offline_fixture'])
    entries(ancestor, 12, (64, 65), writer)
    entries(ancestor, 13, (66, 67), writer)
