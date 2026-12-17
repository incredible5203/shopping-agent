"""Grade the first changed follow-up and every lost terminal on the selected local panel."""
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import probes as p
from anatomy10 import ARM, PIN, v


def compare():
    old, trial = p.measure('base'), p.measure(ARM)
    saved = v.c.read(v.HERE/'out/typed.json')
    assert list(old) == list(trial) and len(old) == 406
    for arm, rows in [('base',old),(ARM,trial)]:
        assert json.loads(json.dumps(p.summarize(arm,rows,old))) == saved[arm]
    changes, opened, modes = Counter(), Counter(), Counter()
    for key, before in old.items():
        group, rule, _, _, notice, shape = key
        after = trial[key]
        if before == after:
            continue
        def actions(r):
            return [x['name'] for x in r['wire']] + r['attempted']
        a, b = actions(before), actions(after)
        assert before['wire'][:3] == after['wire'][:3] and after['calls'] <= before['calls']
        assert rule in ('hold','exit','block') and a.count('pay_now')==2 and b.count('pay_now')==1, key
        closes = rule=='exit' or (rule=='block' and group!='refresh')
        assert b == a[:-1] + (['skip_sale'] if closes else []), (key,a,b)
        assert a[-1]=='pay_now' and len(after['attempted'])<=1
        mode = 'prescribed' if group=='refresh' else 'attempt_only' if shape=='wrong' else 'entry'
        modes[mode] += 1
        changes['/'.join((group,rule,notice))] += 1
        if before['finished'] and not after['finished']:
            assert rule=='hold' and notice in ('direct','all') and mode=='entry'
            opened[notice] += 1
    assert sum(changes.values())==76 and sum(opened.values())==23
    return dict(sha256=PIN, modes=modes, changes=changes, additional_open=opened)


if __name__=='__main__':
    print(json.dumps(compare(),sort_keys=True,indent=2))
