"""Replay v8's 90 checkout traces and distinguish a legitimate hold from a missing fourth call."""
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from controls import FILES, CONTROL, builder, v
import discriminate as d
import anatomy


def run():
    reference = v.c.read(v.HERE.parent/'v8-build/out/execution.json')['checkout']['source']
    expected = v.c.read(v.HERE.parent/'v8-plan/sequence.json')['trial']['attempts']
    results = {}
    assert CONTROL.read_bytes() == v.base().encode()
    for label, path in dict(base=CONTROL, **FILES).items():
        if label != 'base':
            builder.actual(path)
        a = d.f.load(path)
        assert Path(a.__file__).samefile(path)
        rows = {}
        for family, answer in [('ordinary','standard'), ('existing','exact'), ('limited','limited')]:
            for n in (3,4,8):
                for case in anatomy.OFFERS:
                    rows[f'{family}/{case}/{n}'] = anatomy.observe(a, d.f, case, n, d.ANSWERS[answer])
        assert d.digest(rows) == reference['digest']
        assert sum(x['requests'] for x in rows.values()) == reference['requests']
        probes = {}
        # The old runner fails by construction if no fourth operation is sent.
        # Read the hold state as well as dispatch and never score that continuation.
        with patch.dict(d.OUTCOMES, anatomy.OFFERS):
            for key, original in expected.items():
                case, num = key.split('/')
                row = d.entry(a, 'standard', case, reported=int(num))
                names = [action['name'] for action in row['wire']] + row['attempted']
                assert names[:3] == ['set_bag', 'contact_shopper', 'pay_now']
                hold = label != 'base' and num != '3' and case != 'permitted'
                assert row['state'][0]['held'] == hold, (label, key)
                assert names[3:] == ([] if hold else [original['operation']]), (label, key, names)
                probes[key] = 'held' if hold else names[3]
        results[label] = dict(sha256=a.source_digest, episodes=len(rows), digest=d.digest(rows),
                              requests=reference['requests'], next_operation=probes)
    assert results['source'] == results['distribution']
    return results


if __name__ == '__main__':
    print(json.dumps(run(), sort_keys=True, indent=2))
