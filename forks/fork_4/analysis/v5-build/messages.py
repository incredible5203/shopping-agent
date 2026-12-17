"""Verify cancellation, mandatory messaging and actual receipt-gated entry paths offline."""
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stages import FILES, HERE, PIN, PLAN, digest, read, v
from receipts import c, examine, trace


def measure(path, arm, base=None):
    a = c.e.load(path)
    assert a.source_digest == (PIN if base else v.PIN) and Path(a.__file__).samefile(path)
    result = {}
    groups = {}
    expected = read(PLAN/'integrated.json')[arm]['approval']
    for label, fn in [('entry','entries'), ('seeded','seeded'), ('ending','ending')]:
        def run():
            return c.api[fn](a)
        actual, hits = trace(a, run) if base else (run(), {})
        groups[label] = actual
        record = c.api['summarize'](actual, base[label] if base else actual)
        assert not record['losses'] and record['digest'] == expected[label]
        if base:
            assert hits['cancel'] > 0
            for key, row in base[label].items():
                if row['passed']:
                    # The new persistent stop is recorded internally even on previously stopped orders.
                    assert all(row[field] == actual[key][field] for field in
                               ('wire','finished','requests','purchased','protocol','passed'))
        result[label] = dict(record, hits=hits)
    rows, hits = trace(a, lambda: c.run(a)) if base else (c.run(a), {})
    assert digest(rows) == read(PLAN/'closing.json')[arm]['digest']
    if base:
        assert not any(row['duplicate'] or row['unsafe'] or row['unproved'] for row in rows.values())
        assert hits['proof'] > 0 and hits['notice'] >= hits['proof']
        assert sum(row['passed'] is True for row in rows.values()) == 26
    result['closing'] = dict(hits=hits, digest=digest(rows), cases=len(rows),
                             graded=sum(row['passed'] is not None for row in rows.values()),
                             passed=sum(row['passed'] is True for row in rows.values()))
    return groups, result


def run():
    assert __debug__
    v.e.TMP.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=v.e.TMP) as folder:
        base, before = measure(v.write(folder, 'v4'), 'v4')
    report = read(HERE/'correction/receipts.json')['strict']
    result = []
    for path in FILES:
        _, current = measure(path, 'LWGV', base)
        receipts = examine(path, 'strict')
        assert receipts == report and receipts['sha256'] == PIN
        assert receipts['passed'] == 24 and receipts['ended'] == 2 and not receipts['purchases']
        assert all(g['hits']['cancel'] == 1 for g in receipts['rows'].values())
        result.append(dict(current, receipts=digest(receipts)))
    assert result[0] == result[1]
    return dict(v4=before, sha256=PIN, candidate=result[0], source_distribution_equal=True)


if __name__ == '__main__':
    print(json.dumps(run(), sort_keys=True, indent=2))
