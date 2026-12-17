"""Recheck the last independent controls after the previously unseen failures became public to the planner."""
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import compare_arms as ca
import new_store
import boundaries
import audit_final

original=ca.collect


def with_audit(agent):
    result=original(agent)
    result['cad_tx']=new_store.run(agent)
    result['boundary_tx']=boundaries.run(agent)
    result['audit_tx']=audit_final.run(agent)
    return result


if __name__=='__main__':
    ca.collect=with_audit
    out=ca.run(['v1','compact','named','amended','binding','bounded'])
    for filename in ('new_store.py','boundaries.py','audit_final.py'):
        out['fixtures'][filename]=ca.sha256((HERE/filename).read_bytes()).hexdigest()
    print(json.dumps(out,indent=2))
