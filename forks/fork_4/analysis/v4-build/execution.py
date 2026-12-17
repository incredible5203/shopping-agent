"""Replay each historical request exactly and trace live predicate reads on the selected file."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stages import PLAN, plan, digest, read
import replay

tape = replay.tape


def run(candidate, recordings):
    assert __debug__
    reference = read(PLAN/'paired-replay.json')['DJ']
    rows = read(PLAN.parent/'v4-build/correction/matrix.json')
    pin = sha256(candidate.read_bytes()).hexdigest()
    name, = [k for k in ('DJ','combined','purchase','broad_neutral','neutral') if rows[k]['sha256']==pin]
    depth = {'DJ':2,'combined':4,'neutral':4,'purchase':6,'broad_neutral':6}[name]
    counts = []
    ordinary = tape.run

    def trace(agent, record, receipts):
        if agent.source_digest != pin:
            return ordinary(agent, record, receipts)
        assert Path(agent.__file__).samefile(candidate)
        hits = Counter()
        close = replay.observe(agent, hits, depth)
        try:
            outcome = ordinary(agent, record, receipts)
            counts.append(dict(hits))
            return outcome
        finally:
            close()

    tape.run = trace
    try:
        actual = tape.panel(recordings, candidate)
    finally:
        tape.run = ordinary
    expected = read(plan.PREV/'prefixes.json')
    assert actual['pins'] == [plan.old.room.PIN, pin]
    assert actual['rows'] == expected['rows'] and actual['exact'] == expected['exact']
    touched = {}
    unchanged = Counter()
    stops = Counter()
    for row, counters in zip(actual['rows'], counts, strict=True):
        credit = row['logged']['original_credit']
        attempt = row['trial']
        if attempt['stop']:
            stops[attempt['stop']] += 1
        if credit:
            assert row['control'] == attempt and not attempt['stop']
            unchanged[attempt['terminal']] += 1
        for name, n in counters.items():
            total = touched.setdefault(name, dict(episodes=0, credited=0, hits=0))
            total['episodes'] += 1
            total['credited'] += int(credit)
            total['hits'] += n
    assert unchanged == {'order': 40, 'decline': 4}
    oracle = reference
    assert {k:touched[k] for k in oracle['reach']} == oracle['reach']
    assert len(counts) == oracle['episodes'] == 74
    assert set(touched)=={spec[0] for spec in plan.space.SPECS[:depth]}, touched
    assert actual['exact']['trial'] == oracle['exact'] == 65
    assert digest([r['trial'] for r in actual['rows']]) == oracle['digest']
    return dict(sha256=pin, histories=len(counts), v3_differences=0, exact=oracle['exact'],
                stops=stops, credited_unchanged=unchanged, trace=touched,
                digest=oracle['digest'], rows_digest=digest(actual['rows']))


if __name__ == '__main__':
    print(json.dumps(run(Path(sys.argv[1]), Path(sys.argv[2])), indent=2, sort_keys=True))
