"""Trace the actual file under agent_main while enforcing every recorded request boundary."""
from collections import Counter
import dis
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stages import CANDIDATE, PLAN, read
import pathways

tape = pathways.tape


def run(candidate, base):
    assert __debug__ and sha256(candidate.read_bytes()).hexdigest() == CANDIDATE
    source = candidate.read_text()
    expected = read(PLAN / 'prefixes.json')
    # In addition to the line record, count entry into the zero branch. Most
    # comparisons read nonempty receipts and would not exercise the change.
    line, = [i for i, s in enumerate(source.splitlines(), 1) if 'self.cart_total() if lines else 0' in s]
    monitor = sys.monitoring
    event = monitor.events.INSTRUCTION
    key = monitor.COVERAGE_ID
    counts = []
    hits = Counter()
    ordinary = tape.run

    def trace(agent, record, receipts):
        if agent.source_digest != CANDIDATE:
            return ordinary(agent, record, receipts)
        assert Path(agent.__file__).samefile(candidate)
        hits.clear()
        code = agent.Heron.basket_effect.__code__
        offset, = [op.offset for op in dis.get_instructions(code) if op.positions.lineno == line
                   and op.opname == 'LOAD_CONST' and op.argval == 0]
        def observe_zero(_code, at):
            if at == offset:
                hits['empty_comparison'] += 1
        close = pathways.observe(agent, source, hits)
        monitor.use_tool_id(key, 'v3 receipt arm')
        monitor.register_callback(key, event, observe_zero)
        monitor.set_local_events(key, code, event)
        try:
            outcome = ordinary(agent, record, receipts)
            counts.append(dict(hits))
            return outcome
        finally:
            monitor.set_local_events(key, code, 0)
            monitor.register_callback(key, event, None)
            monitor.free_tool_id(key)
            close()

    tape.run = trace
    try:
        actual = tape.panel(base, candidate)
    finally:
        tape.run = ordinary
    assert actual == expected
    touched = {}
    unchanged = Counter()
    for row, counters in zip(actual['rows'], counts, strict=True):
        credit = row['logged']['original_credit']
        if credit:
            assert row['control'] == row['trial'] and not row['trial']['stop']
            unchanged[row['trial']['terminal']] += 1
        for name, n in counters.items():
            summary = touched.setdefault(name, dict(episodes=0, credited=0, hits=0))
            summary['episodes'] += 1
            summary['credited'] += int(credit)
            summary['hits'] += n
    assert unchanged == {'order': 40, 'decline': 4}
    regular = {k: v for k, v in touched.items() if k != 'empty_comparison'}
    assert regular == read(PLAN / 'pathways.json')['VEPC']['lines']
    assert touched['empty_comparison']['hits'] > 0
    return dict(sha256=CANDIDATE, histories=len(counts), completed=actual['exact'],
                changed_prefixes=actual['changed'], credited_unchanged=unchanged,
                prefix_digest=pathways.matrix.fingerprint(actual), trace=touched)


if __name__ == '__main__':
    print(json.dumps(run(Path(sys.argv[1]), Path(sys.argv[2])), indent=2, sort_keys=True))
