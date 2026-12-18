"""Measure the live peer inventory with the original fork audit and the delta from v2."""
import ast
import json
from pathlib import Path
import sys
HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
sys.path.insert(0, str(HERE.parent/'v1'))
import audit

def delta(data):
    prev = (FORK/'agent_v2.py').read_bytes()
    assert audit.digest(prev) == '151deba5337e901925e7fb6acca8da8378e86c47916743b73f397b3f440034b8'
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
    report['since_v2'] = delta(data)
    assert not any(report[k] for k in ('new_matches','unparsed','changes_unreachable','newly_dead'))
    assert not report['since_v2']['unreachable'] and not report['since_v2']['newly_dead']
    return report

if __name__ == '__main__':
    assert __debug__
    print(json.dumps(compare(),indent=1,sort_keys=True))
