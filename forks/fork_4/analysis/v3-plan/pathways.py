"""Separate each edit on the 74 old inputs. Measure executed lines without modifying the agent."""
from collections import Counter
import json
import os
from pathlib import Path
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE/'stock')]
import matrix
import recordings as tape


def observe(a,src,hits):
    monitor=sys.monitoring
    event=monitor.events.LINE
    key=monitor.PROFILER_ID
    loc={}
    for name in ('_aisle','_fields','_checkout_fields','by_measure','basket_effect','cap_keys','gate'):
        obj=getattr(a,name,None) or getattr(a.Heron,name)
        fn=obj.fget if isinstance(obj,property) else obj
        if fn.__code__.co_name=='within':
            # @_part tracks a stack. Count the body behind its wrapper.
            fn=dict(zip(fn.__code__.co_freevars,fn.__closure__,strict=True))['method'].cell_contents
        code=fn.__code__
        assert code.co_name==name
        loc[code]=name
    lines=src.splitlines()
    def seen(code,line):
        name=loc[code]
        s=lines[line-1].strip()
        if name=='cap_keys' and s=='return []' and "if tool!=self.roles.get('search')" in lines[line-2]:
            hits['dedicated_probe_block']+=1
        elif name=='gate' and 'No message left for the required step.' in s:
            hits['impossible_choice']+=1
        elif name=='basket_effect' and 'self.cart_total() if lines else 0' in s:
            hits['receipt_comparison']+=1
        elif name.startswith('_') or name=='by_measure':
            hits[name]+=1
    monitor.use_tool_id(key,'v3 planning')
    monitor.register_callback(key,event,seen)
    for code in loc:
        monitor.set_local_events(key,code,event)
    def close():
        for code in loc:
            monitor.set_local_events(key,code,0)
        monitor.register_callback(key,event,None)
        monitor.free_tool_id(key)
    return close


def run(base):
    matrix.check_pins()
    os.environ['REPLICA_SHOPPER_SEED']='0'
    panel=tape.read(HERE/'prefixes.json')
    ref={(r['cell'],r['task']):r for r in panel['rows']}
    scenarios={}
    for folder in sorted(base.glob('*-v2-s0')):
        plan=tape.read(folder/'plan.json')
        assert plan['artifacts']['X0'][1]==matrix.room.PIN and not plan['dry']
        calls={}
        with (folder/'calls.jsonl').open() as receipts:
            for r in map(json.loads,receipts):
                calls.setdefault(r['episode'],[]).append(r)
        for slot,task in plan['jobs']:
            k=folder.name[:-6],task
            scenarios[k]=(tape.read(folder/'worlds'/f'{slot}-{task}.json'),calls[slot+':'+task])
    assert len(ref)==len(scenarios)==74
    result={}
    matrix.TMP.mkdir(exist_ok=True,parents=True)
    spec=tape.read(HERE/'selected.json')
    with tempfile.TemporaryDirectory(dir=matrix.TMP) as tmp:
        for name in ('V','E','P','C','VEPC'):
            path=Path(tmp)/(name+'.py')
            src=matrix.trial(name,1)
            path.write_text(src)
            a=tape.load(path)
            assert a.source_digest==spec['arms'][name]['sha256']
            changes=[]
            touched={}
            hits=Counter()
            close=observe(a,src,hits) if name=='VEPC' else lambda:None
            runs=[]
            try:
                for k,case in scenarios.items():
                    hits.clear()
                    result_row=tape.run(a,*case)
                    runs.append(result_row)
                    row=ref[k]
                    if name=='VEPC':
                        assert result_row==row['trial']
                    if result_row!=row['control']:
                        assert not row['logged']['original_credit'] and name!='V'
                        changes.append(dict(cell=k[0],task=k[1],prefix=result_row))
                    for fn,n in hits.items():
                        e=touched.setdefault(fn,dict(episodes=0,credited=0,hits=0))
                        e['episodes']+=1
                        e['credited']+=int(row['logged']['original_credit'])
                        e['hits']+=n
            finally:
                close()
            if name=='VEPC':
                assert len(touched)==7, touched
            result[name]=dict(sha256=a.source_digest,episodes=len(runs),digest=matrix.fingerprint(runs),
                              changed=changes,lines=touched)
    return result


if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1])),indent=2,sort_keys=True))
