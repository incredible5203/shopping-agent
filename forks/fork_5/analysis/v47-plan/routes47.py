"""Follow the first divergence from physical search through terminal dispatch."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from fresh47 import *
import evidence38 as ev, exercise38 as ex38
original=lru_cache(None)(original)
def view(g,k,a,v,log):
    sent=[e for e in log if e['method']=='act' and e['sent']]
    assert [r['tool'] for r in sent]==[r['name'] for r in v['actions']]
    first=next((e for e in sent if e['tool']=='insert'),sent[-1])
    i=log.index(first)
    early=log[:i]
    late=log[i:]
    checks=[e for e in early if e['method']=='property_conflict']
    def mark(e):return f"{e['input'][0]}={e['decision']}"
    return dict(group=g,case=k,arm=a,outcome=v['result'],query=next((e['query'] for e in checks),''),
                probes=' '.join(mark(e) for e in checks if len(e['input'])>1 and e['input'][1] is True),
                secondary=' '.join(mark(e) for e in checks if len(e['input'])>1 and e['input'][1]==2),
                ranked=int(first['before']['ranked']),gap=int(first['before']['short']),
                chosen=' '.join(str(e['decision']) for e in early if e['method']=='eligible_price'),
                vetoes=sum(bool(e['decision']) for e in early if e['method']=='reconsider_edit'),
                first=first['tool'],sku=first['args'].get('sku',''),remaining=first['before']['left'],
                late=' '.join(sorted(set(mark(e) for e in late if e['method']=='property_conflict'))),
                blocked=sum(bool(e['decision']) for e in late if e['method']=='basket_issue'),
                actions=' '.join(e['tool'] for e in sent),order=v['actual'],expected=v['target_cart'],contacts=v['contacts'],
                steps=v['steps'],calls=v['requests'],cost=v['paid'],sha256=digest(v))
def work(a):
    mod=driver.fresh(trial(a))
    data={}
    for g,tags in dict(names38='sole only alternate folded',limits38='decimal tie tied cheap hidden active activeHidden partial stale pending pendingHidden previous conditional',stock38='gone single mixed',planner38='higher').items():
        for k in sorted(original(g)):
            t,mode,f,n,sh,p=k.split('/')
            if t not in tags.split() or f!='0':continue
            if (mode,n,sh) not in [('open','4','one'),('yes','10','pair'),('cancel','10','one'),('no','4','pair')] and not (g=='planner38' and mode=='yes' and sh=='pair'):continue
            v,events=ev.inspect_case(mod,g,k)
            if a=='B':assert v==original(g)[k]
            else:verify.stable(original(g)[k],v)
            data[g+'/'+k]=dict(outcome=v,trace=ev.comparable(events),row=view(g,k,a,v,events))
    return data
def locations(a):
    k='paths38'
    v=ex38.normalize(ex38.test(trial(a),k))
    return v
if __name__=='__main__':
    data={a:work(a) for a in ('B','NGJ')}
    write('routes.json.xz',data)
    write('routes.csv',table([row['row'] for name in sorted(data['B']) for row in (data['B'][name],data['NGJ'][name])]))
    logs={a:locations(a) for a in ('B','NGJ')}
    write('locations.json.xz',logs)
    print({k:ex38.digest('paths38',v) for k,v in logs.items()},flush=True)
