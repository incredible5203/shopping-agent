"""Replay each locally held v2 history only to its first changed request."""
from collections import Counter
import json
import os
from pathlib import Path
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
import variants as v
import replay as prior
tape=prior.tape


def records(base):
    os.environ['REPLICA_SHOPPER_SEED']='0'
    ref={(r['cell'],r['task']):r for r in v.read(v.e.PREV/'prefixes.json')['rows']}
    scenarios={}
    for folder in sorted(base.glob('*-v2-s0')):
        plan=v.read(folder/'plan.json')
        assert plan['artifacts']['X0'][1]==v.e.old.room.PIN and not plan['dry']
        calls={}
        with (folder/'calls.jsonl').open() as receipts:
            for r in map(json.loads,receipts):
                calls.setdefault(r['episode'],[]).append(r)
        for slot,task in plan['jobs']:
            k=folder.name[:-6],task
            world=v.read(folder/'worlds'/f'{slot}-{task}.json')
            receipts=calls[slot+':'+task]
            assert k not in scenarios and len(receipts)==ref[k]['logged']['models']
            assert len(world['calls'])==ref[k]['logged']['actions']
            scenarios[k]=(world,receipts)
    assert len(ref)==len(scenarios)==74
    return ref,scenarios


def run(base,tmp,arms):
    ref,scenarios=records(base)
    result={}
    for name in arms:
        a=tape.load(v.write(tmp,name))
        hits=Counter()
        close=prior.observe(a,hits,v.DEPTH[name[0]]) if name[0] in v.DEPTH else lambda:None
        changed=[]
        touched={}
        runs=[]
        credited=Counter()
        stops=Counter()
        exact=0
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
                if record['stop']:
                    stops[record['stop']]+=1
                if match and log['original_credit']:
                    credited[record['terminal']]+=1
                if record!=row['trial']:
                    changed.append(dict(cell=k[0],task=k[1],credit=log['original_credit'],
                                        v4=row['trial'],trial=record))
                for fn,n in hits.items():
                    val=touched.setdefault(fn,dict(episodes=0,credited=0,hits=0))
                    val['episodes']+=1
                    val['credited']+=int(log['original_credit'])
                    val['hits']+=n
        finally:
            close()
        result[name]=dict(sha256=a.source_digest,episodes=len(runs),digest=v.digest(runs),
                          exact=exact,credited=credited,stops=stops,changed=changed,reach=touched)
        if name=='v4':
            assert not changed and result[name]['digest']==v.read(v.Z/'out/source.json')['execution']['digest']
        print(name,exact,dict(credited),len(changed),file=sys.stderr,flush=True)
    return result


if __name__=='__main__':
    v.e.TMP.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=v.e.TMP) as tmp:
        print(json.dumps(run(Path(sys.argv[1]),tmp,sys.argv[2:] or v.ARMS),sort_keys=True,indent=2))
