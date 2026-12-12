"""Report function entries during matching native replays. Requires CPython 3.12+.

The public ancestor supplies syntax trees only. Output is a CSV of witnesses,
one row per function counted as substantive by the fork's comparison script.
"""
import ast
import csv
import hashlib
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import trace_cross as replay
import source_similarity as similarity

SOURCE = Path('winners/research/consistency-2026-12-09/sources/06b18422-cab0-7988-8000-c61201e76116/agent.py')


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
    finally:
        monitor.set_events(tool, 0)
        monitor.register_callback(tool, monitor.events.PY_START, None)
        monitor.free_tool_id(tool)
    for name in sorted(changed.values()):
        hits = seen.get(name, [])
        first = hits[0] if hits else ('', '')
        output.writerow([version, name, functions[name].lineno, int(name in reachable), len(hits), *first])


if __name__ == '__main__':
    data = SOURCE.read_bytes()
    assert hashlib.sha256(data).hexdigest() == '5f958d105e4e7575f9f1999c8ac78c734289b2d4b9fe90507b2cebf173f85a07'
    ancestor = similarity.functions(ast.parse(data))
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(['version', 'function', 'line', 'static_reachable', 'episodes', 'first_run', 'first_ordinal'])
    entries(ancestor, 12, (64, 65), writer)
    entries(ancestor, 13, (66, 67), writer)
