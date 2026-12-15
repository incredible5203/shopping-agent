"""C3's bars on the independent label set (c3_labels/labels.jsonl, committed before C3): the exclusion test called as
the agent calls it (the listing's fact block, the wording as the must). Bars: 0 accepts of an `excluded` pair; at least
75% of the `allowed` pairs accepted; `unclear` reported. Run for each agent file given.

usage (from private/oro): python3 -I -B forks/fork_3/analysis/v6-build/checks/c3_labels_check.py AGENT [AGENT ...]
"""
import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from load_agent import load  # noqa: E402

rows = [json.loads(line) for line in open(Path(__file__).parents[1] / 'c3_labels/labels.jsonl')]
for n, path in enumerate(sys.argv[1:]):
    m = load(path, f'agent{n}')
    tally = collections.Counter()
    wrong = []
    for r in rows:
        block = m._fact_block({'facts': r['facts']}) or r['facts']
        got = m._shuns_ok(block, r['wording'])
        tally[(r['label'], got)] += 1
        if r['label'] == 'excluded' and got is True:
            wrong.append((r['wording'], r['value'], r['id']))
    allowed = sum(v for (lab, _), v in tally.items() if lab == 'allowed')
    acc = tally[('allowed', True)]
    print(f'{path}: excluded accepted {tally[("excluded", True)]} of {sum(v for (lab, _), v in tally.items() if lab == "excluded")}; '
          f'allowed accepted {acc} of {allowed} ({100 * acc / allowed:.0f}%); unclear: '
          + ', '.join(f'{k[1]} {v}' for k, v in sorted(tally.items(), key=str) if k[0] == 'unclear'))
    print('   by label and verdict:', dict(sorted(((f'{k[0]}:{k[1]}', v) for k, v in tally.items()))))
    for w in wrong:
        print('   EXCLUDED ACCEPTED:', w)
    missed = collections.Counter((r['wording'], r['value']) for r in rows if r['label'] == 'allowed'
                                 and m._shuns_ok(m._fact_block({'facts': r['facts']}) or r['facts'], r['wording']) is not True)
    print('   allowed not accepted:', dict(missed))
