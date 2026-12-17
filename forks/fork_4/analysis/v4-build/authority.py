"""Trace new permissions and their consumption during scripted agent_main episodes."""
from collections import Counter
import dis
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stages import CANDIDATE, PLAN, digest, read

sys.path.insert(0, str(PLAN/'approval'))
import pairing
import probe
import events


def run(candidate):
    assert __debug__
    a = probe.review.load(candidate)
    assert a.source_digest == CANDIDATE and Path(a.__file__).samefile(candidate)
    # A line event on the one-line conditional would count skipped writes too.
    locations = {}
    for fn, op, field, key in (
        (a.Heron.message_evidence, 'LOAD_ATTR', 'grants', 'question_checked'),
        (a.Heron.grants, 'STORE_ATTR', '_once', 'grant_evaluated'),
        (a.Runtime.act, 'STORE_ATTR', '_once', 'grant_consumed'),
    ):
        offset, = [i.offset for i in dis.get_instructions(fn) if i.opname == op and i.argval == field]
        locations[fn.__code__] = (offset, key)
    hits = Counter()

    def mark(code, offset):
        expected, key = locations[code]
        if offset == expected:
            hits[key] += 1

    mon = sys.monitoring
    event, tool = mon.events.INSTRUCTION, mon.COVERAGE_ID
    mon.use_tool_id(tool, 'v4 approval')
    mon.register_callback(tool, event, mark)
    try:
        for code in locations:
            mon.set_local_events(tool, code, event)
        entry = probe.entry(a)
        entry_hits = dict(hits)
        hits.clear()
        seeded = probe.cases(a)
        attempts = probe.prior_attempt(a)
        seeded_hits = dict(hits)
    finally:
        for code in locations:
            mon.set_local_events(tool, code, 0)
        mon.register_callback(tool, event, None)
        mon.free_tool_id(tool)

    full = dict(entry=entry, seeded=seeded, prior_attempt=attempts)
    target = read(PLAN/'approval/confirmed.json')['DJ']
    assert digest(full) == target['digest']
    assert entry_hits['grant_consumed'] == len(target['groups']['entry']['gained']) == 6
    assert all(r['safe'] and r['finished'] and r['passed'] for r in entry.values())
    pairs = pairing.run(candidate)
    trace = read(PLAN/'approval/pairing.json')['DJ']
    assert digest(pairs) == digest(trace['rows']) and not trace['unsafe']
    mixed = events.run(events.load(candidate))
    oracle = read(PLAN/'integrated.json')['events']['DJ']
    assert digest(mixed) == digest(oracle['rows'])
    return dict(sha256=CANDIDATE, entry_hits=entry_hits, seeded_and_retry_hits=seeded_hits,
                approval=digest(full), selections=digest(pairs), events=digest(mixed),
                entry_examples={k:entry[k] for k in target['groups']['entry']['gained']},
                mixed=oracle['summary'])


if __name__ == '__main__':
    print(json.dumps(run(Path(sys.argv[1])), indent=2, sort_keys=True))
