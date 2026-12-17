"""Replay two pinned v2 histories locally and report only control-flow observations."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import os
import re

HERE=Path(__file__).resolve().parent
S=HERE.parents[1]/'v3-plan/stock'
sys.path.insert(0,str(S))
import recordings as tape
import controls as controls
variant=runpy.run_path(str(HERE/'trial.py'))['variant']
PIN='36e58fd653f5e3041bc779b36a9594e7069855d37af775e252f959481f683e3e'
BUILD='16531ebbd18bfb9d195cb27d45ab7217487c7c57'

def trace(a,world,receipts):
    old=a.Runtime.act
    expression,=[c for c in old.__code__.co_consts if isinstance(c,str) and 'sold[ -]out' in c]
    def gate(q,o):
        t=q.spoken(o)
        shape=o in (dict(ok=False,notice=t),dict(refusal=[t])) or any(
            o==dict(observation={k:True},refusal=[t]) for k in ('ok','fine','success','fine_flag','was_fine'))
        return dict(shape=shape,full_sentence=bool(re.fullmatch(expression,t.strip(),re.I)))
    mark=a.Heron.mark_gone
    find=a.Heron.find_sold
    log=[]
    snapshots=[]
    def state(q):
        return dict(step=q.step,lines=len(q.cart_lines),sold=sum(q.sold_out(i) for i in q.cart_lines),
                    hold=q.stale_order==q.cart_lines,same=bool(snapshots and snapshots[0]==q.cart_lines))
    def act(q,name,args):
        buy=name==q.roles.get('buy') and q.is_buy(name,args)
        if buy:
            if not snapshots:
                snapshots.append(q.cart_lines.copy())
            log.append(dict(event='purchase_attempt',**state(q)))
        result=old(q,name,args)
        if buy:
            data=(result or {}).get('observation') or {}
            log.append(dict(event='purchase_result',dispatched=result is not None,finished=q.finished,
                            has_refusal=isinstance(data,dict) and bool(data.get('refusal')),
                            capture=gate(q,data) if result and not q.finished else None,**state(q)))
        elif snapshots:
            role=next((k for k,v in q.roles.items() if v==name),'other')
            log.append(dict(event='intervening',role=role,**state(q)))
        return result
    def mark_gone(q,got,lines):
        ids=mark(q,got,lines)
        if snapshots:
            log.append(dict(event='classify',named=len(ids),signal=bool(q.note_sold),**state(q)))
        return ids
    def find_sold(q):
        step=q.step
        result=find(q)
        if snapshots:
            log.append(dict(event='identify',reads=q.step-step,**state(q)))
        return result
    a.Runtime.act=act
    a.Heron.mark_gone=mark_gone
    a.Heron.find_sold=find_sold
    try:
        result=tape.run(a,world,receipts)
    finally:
        a.Runtime.act=old
        del a.Heron.mark_gone,a.Heron.find_sold
    return dict(result=result,events=log)

def run(base):
    os.environ['REPLICA_SHOPPER_SEED']='0'
    raw=subprocess.check_output(['git','show',BUILD+':forks/fork_4/agent.py'],cwd=HERE)
    assert __debug__ and sha256(raw).hexdigest()==PIN and tape.read(base/'manifest.json')['paid']
    result={}
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        for arm in ('v5','sticky','model','RADK'):
            path=Path(tmp)/(arm+'.py')
            path.write_text(variant(raw.decode(),arm))
            a=tape.load(path)
            report={'sha256':a.source_digest}
            for cell in ('AE','KE6'):
                folder=base/(cell+'-v2-s0')
                plan=tape.read(folder/'plan.json')
                assert not plan['dry'] and plan['artifacts']['X0'][1]==tape.PIN
                slot,task=plan['jobs'][0]
                world=tape.read(folder/'worlds'/(slot+'-'+task+'.json'))
                with (folder/'calls.jsonl').open() as receipts:
                    calls=[r for r in map(json.loads,receipts) if r['episode']==slot+':'+task]
                report[cell]=trace(a,world,calls)
            check=tape.load(path)
            check.time=tape.Clock()
            rows=controls.exercise(check)
            if arm=='v5':
                ref=rows
            report['open']=dict(passed=sum(r['ok'] for r in rows.values()),
                gains=[k for k in rows if rows[k]['ok'] and not ref[k]['ok']],
                losses=[k for k in rows if not rows[k]['ok'] and ref[k]['ok']],
                resource_changes=[k for k in rows if any(rows[k][f]!=ref[k][f] for f in ('usd','calls','messages'))])
            result[arm]=report
    for name in ('AE','KE6'):
        assert result['v5'][name]==result['sticky'][name]==result['RADK'][name]
    assert result['model']['KE6']['result']['stop']=='model_end' and result['model']['open']['losses']
    assert all(r['AE']['result']['terminal']=='order' for r in result.values())
    return result

if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1])),indent=2,sort_keys=True))
