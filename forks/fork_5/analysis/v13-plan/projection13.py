"""Reconstruct observed shopper questions without ever reusing the buyer's answer."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core13 import *
from variants13 import variant, FINAL

def run(arms):
    records={r['task']:r for r in csv.DictReader((base.HERE/'questions.csv').read_text().splitlines())}
    controls=plan.read('projection.json')['tasks']
    agents={arm:ex.load(variant(arm)) for arm in arms}
    data={}
    for c,t in base.inputs():
        k=c['task']
        if k not in records:continue
        row=records[k]
        outcome={arm:plan.projection.examine(a,c,t,row) for arm,a in agents.items()}
        assert outcome['v12']==controls[k][SELECTED]
        data[k]=dict(turn=int(row['turn']),lines=int(row['lines']),quote=int(row['quote']),
                     message=row['message'],outcome=outcome)
    assert len(data)==137 and set(data)==set(records)
    return data
def stats(data):
    for arm in next(iter(data.values()))['outcome']:
        print(arm,dict(Counter(r['outcome'][arm]['generic'] for r in data.values())))
        if arm!='F':
            assert all(r['outcome'][arm]['generic']==r['outcome'][arm]['literal'] for r in data.values())
    print('Gains',[(k,v['message'][:105]) for k,v in data.items() if v['outcome']['v12']!=v['outcome'][FINAL]])
if __name__=='__main__':
    assert __debug__
    data=run(['v12','A','UC','UCA','F',FINAL])
    stats(data)
    write('projection.json',data)
