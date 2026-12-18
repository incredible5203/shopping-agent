"""Collect the six completed checks only. The strict prefix failure is stored separately."""
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy27 import v,ARM,PIN

def run():
    report={}
    for k in ('panels','matrix','interactions','decisions','trace','limits'):
        d=v.c.read(v.LAB/ARM/'source/source'/(k+'.json'))
        assert d['sha256']==PIN and d['test']==k
        report[k]=d['result']
    return dict(label=ARM,**v.c.info(v.variant(ARM)),checks=report,excluded={'prefixes':'strict comparison failed, see prefix27.json'})
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
