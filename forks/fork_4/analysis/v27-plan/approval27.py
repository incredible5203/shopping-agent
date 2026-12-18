"""Branch at the actual approval slot with alternative scripted proposals."""
from pathlib import Path
import sys,json
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
import dispatch27 as d
from anatomy27 import v,ARM

def run():
    agents={k:d.h.load(v.write(k)) for k in ('base','A','W',ARM)}
    data=v.c.read(v.HERE/'out/paid27.json')['tasks']
    rows={}
    for c,r,a,g in d.h.panel():
        t=data[c['task']]
        if not t['approval'] or not t['consent']:continue
        pos=next(x for x in t['asks'][::-1] if x['grant'])
        i=pos['i']
        row=dict(group=t['group'],change=g['change'],asked=pos['order'],at=i,original=pos['phrase'])
        for k,agent in agents.items():
            row[k]=d.drive(agent,c,a[:i],tail='gate',proposal=pos['phrase'])
        row['precise']=d.drive(agents['base'],c,a[:i],tail='gate',proposal='May I place this order?')
        if not pos['order']:
            row['refused_read']=d.drive(agents[ARM],c,a[:i],policy='group',tail='gate',proposal=pos['phrase'])
        rows[c['task']]=row
    return dict(pins={k:a.source_digest for k,a in agents.items()},tasks=rows)

if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
