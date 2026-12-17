"""Fresh CAD store, then a targeted comparison on the now-visible development set."""
from pathlib import Path
import json
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import compare_arms as ca
import new_store

original=ca.collect


def with_store(agent):
    result=original(agent)
    result['cad_tx']=new_store.run(agent)
    return result


if __name__=='__main__':
    ca.collect=with_store
    result=ca.run(['v1','candidate','amend','intent','core','trial'])
    result['fixtures']['new_store.py']=ca.sha256((HERE/'new_store.py').read_bytes()).hexdigest()
    print(json.dumps(result,indent=2))
