"""Replay local receipts through agent_main. Never supply a reply after a changed request."""
from collections import Counter
import json
import os
from pathlib import Path
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
import evaluate as e
from pathways import tape


def observe(agent,hits,depth):
    monitor=sys.monitoring
    event=monitor.events.PY_START
    key=monitor.PROFILER_ID
    loc={}
    names=[s[0] for s in e.space.SPECS[:depth] if s[0] not in e.OMIT]+(['depleted','shortage'] if hasattr(agent.Heron,'shortage') else [])
    for name in names:
        fn=getattr(agent,name,None) or getattr(agent.Heron,name)
        if isinstance(fn,property):
            fn=fn.fget
        if fn.__code__.co_name=='within':
            fn=dict(zip(fn.__code__.co_freevars,fn.__closure__,strict=True))['method'].cell_contents
        assert fn.__code__.co_name==name
        loc[fn.__code__]=name
    def seen(code,offset):
        hits[loc[code]]+=1
    monitor.use_tool_id(key,'v4 reach')
    monitor.register_callback(key,event,seen)
    for code in loc:
        monitor.set_local_events(key,code,event)
    def close():
        for code in loc:
            monitor.set_local_events(key,code,0)
        monitor.register_callback(key,event,None)
        monitor.free_tool_id(key)
    return close


def run(base,tmp):
    os.environ['REPLICA_SHOPPER_SEED']='0'
    panel=tape.read(e.PREV/'prefixes.json')
    ref={(r['cell'],r['task']):r for r in panel['rows']}
    scenarios={}
    for folder in sorted(base.glob('*-v2-s0')):
        plan=tape.read(folder/'plan.json')
        assert plan['artifacts']['X0'][1]==e.old.room.PIN and not plan['dry']
        calls={}
        with (folder/'calls.jsonl').open() as receipts:
            for r in map(json.loads,receipts):
                calls.setdefault(r['episode'],[]).append(r)
        for slot,task in plan['jobs']:
            k=folder.name[:-6],task
            world=tape.read(folder/'worlds'/f'{slot}-{task}.json')
            receipts=calls[slot+':'+task]
            assert k not in scenarios and len(receipts)==ref[k]['logged']['models']
            assert len(world['calls'])==ref[k]['logged']['actions']
            scenarios[k]=(world,receipts)
    assert len(ref)==len(scenarios)==74
    result={}
    prior=('v3','VRA','V','R','A','H','VRAH','G','T','VG','VTG')
    arms=(('v3','WUG','MG','U','G','W','M') if '--final' in sys.argv else prior)
    if '--direct' in sys.argv:
        arms=('v3','WKG','K')
    if '--paired' in sys.argv:
        arms=('v3','DJ','D','J')
    for name in arms:
        a=tape.load(e.write(tmp,name))
        hits=Counter()
        close=observe(a,hits,e.DEPTH[name[0]]) if name in ('VRA','VTG','VG','WUG','MG','WKG','DJ') else lambda:None
        changed=[]
        touched={}
        runs=[]
        exact=credited=0
        try:
            for k,case in scenarios.items():
                hits.clear()
                record=tape.run(a,*case)
                runs.append(record)
                row=ref[k]
                log=row['logged']
                match=(not record['stop'] and record['terminal'] is not None
                       and record['actions']==log['actions'] and record['models']==log['models'])
                exact+=int(match)
                credited+=int(match and log['original_credit'])
                if record!=row['trial']:
                    assert name not in ('v3','V','M','W','D')
                    changed.append(dict(cell=k[0],task=k[1],credit=log['original_credit'],
                                        v3=row['trial'],trial=record))
                for fn,n in hits.items():
                    val=touched.setdefault(fn,dict(episodes=0,credited=0,hits=0))
                    val['episodes']+=1
                    val['credited']+=int(log['original_credit'])
                    val['hits']+=n
        finally:
            close()
        result[name]=dict(sha256=a.source_digest,episodes=len(runs),digest=e.digest(runs),
                          exact=exact,exact_credited=credited,changed=changed,reach=touched)
        print(name,exact,credited,len(changed),file=sys.stderr,flush=True)
    return result


if __name__=='__main__':
    e.TMP.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=e.TMP) as tmp:
        print(json.dumps(run(Path(sys.argv[1]),tmp),sort_keys=True,indent=2))
