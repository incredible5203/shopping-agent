"""Measure the live peer inventory with the original fork audit and the delta from v7."""
import ast
import json
from pathlib import Path
import sys
HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
sys.path.insert(0, str(HERE.parent/'v1'))
import audit

def delta(data):
    prev = (FORK/'agent_v7.py').read_bytes()
    assert audit.digest(prev) == '2db9f1e14fa37b78d51eff21e834889f2232fd70769132fb1fc317b9bce199e7'
    def index(raw):
        funcs, reachable, _ = audit.reachable(ast.parse(raw))
        return {k:ast.dump(f) for k,f in funcs.items()}, reachable
    old, used = index(prev)
    new, current = index(data)
    changed = {k for k in new if new[k] != old.get(k)}
    return dict(reference=audit.digest(prev), changed=sorted(changed), removed=sorted(old.keys()-new.keys()),
                unreachable=sorted(changed-current), newly_dead=sorted((used & new.keys())-current))

def compare():
    data = (FORK/'agent.py').read_bytes()
    assert len(data) < 900000
    report = audit.inspect()
    assert report['sha256'] == audit.digest(data)
    report['since_v7'] = delta(data)
    assert not any(report[k] for k in ('new_matches','unparsed','changes_unreachable','newly_dead'))
    assert not report['since_v7']['unreachable'] and not report['since_v7']['newly_dead']
    return report

if __name__ == '__main__':
    assert __debug__
    print(json.dumps(compare(),indent=1,sort_keys=True))
