"""Controlled dispatch of fixed visible prefixes. Stop the replay at any rejected action."""
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import dispatch27 as d
from anatomy27 import v,ARM,PIN

def start():
    global agents
    agents={k:d.h.load(v.write(k)) for k in ('base',ARM)}
    assert agents[ARM].source_digest==PIN and agents['base'].source_digest==v.PIN

def task(data):
    c,r,a,g=data
    row=dict(group=g['v26_state'],change=g['change'])
    for k,agent in agents.items():
        for policy in ('single','group'):
            one=d.drive(agent,c,a[:-1],policy,tail='buy' if r['finish']=='order' else 'stop')
            assert one['same']
            row[k+'-'+policy]={f:one[f] for f in ('matched','ok','due','order','flags','cut','reason','verdict','messages')}
            row[k+'-'+policy]['attempted']=bool(one['rejected'])
            row[k+'-'+policy]['erased']=next((x['step'] for x in one['trace'] if x['before'] and not x['after']),0)
    return c['task'],row

def run(workers):
    data=list(d.h.panel())
    with ProcessPoolExecutor(max_workers=workers,initializer=start) as pool:
        rows={}
        for i,(k,row) in enumerate(pool.map(task,data,chunksize=6),1):
            rows[k]=row
            if i%60==0:print(i,file=sys.stderr,flush=True)
    stats={}
    for k,row in rows.items():
        section=stats.setdefault(row['group'],Counter())
        a,b,c,e=[row[code+'-'+policy] for code in ('base',ARM) for policy in ('single','group')]
        section.update(n=1,control_match=a['matched'],attempted=b['attempted'],base_erased=bool(b['erased']),
                       trial_erased=bool(e['erased']),control_buy=a['order'],group_buy=b['order'],
                       trial_buy=e['order'],changed=b!=e,trial_delta=a!=c,
                       restored={f:z for f,z in a.items() if f!='attempted'}=={f:z for f,z in e.items() if f!='attempted'},
                       lost=bool(b['order'] and not e['order']),new=bool(e['order'] and not b['order']))
    return dict(base=v.PIN,sha256=PIN,stats=stats,tasks=rows)

if __name__=='__main__':print(json.dumps(run(int(sys.argv[1])),sort_keys=True))
