"""Compare the two isolated edits and the two real files on the fixed planning inputs."""
from collections import Counter
import json
from pathlib import Path
import runpy
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
import checks as b
import capacity as c
import anatomy
import economy
import sequence

def materialize(folder):
    base=c.git(b.BASE,'agent.py')
    assert base==c.git(b.BASE,'dist/agent.py')==c.reduced().encode()
    retry=anatomy.build(False)
    issue=economy.apply(base.decode(),'issue')
    combined=economy.apply(retry,'issue')
    assert c.info(retry)['sha256']==c.read(b.PLAN/'retry/comparison.json')['arms']['retry']['sha256']
    assert c.info(issue)['sha256']==c.read(b.PLAN/'economy.json')['issue']['sha256']
    assert combined==anatomy.build(True) and c.info(combined)==c.read(b.PLAN/'trial.json')
    paths={}
    for name,text in [('base',base.decode()),('retry',retry),('issue',issue)]:
        path=folder/(name+'.py')
        path.write_bytes(text.encode())
        paths[name]=path
    for name in b.FILES:
        path,data=b.target(name)
        assert data==combined.encode()
        paths[name]=path
    return paths

def checkout(f,path,arm):
    agent=f.load(path)
    assert Path(agent.__file__).samefile(path)
    retry=arm not in ('base','issue')
    reference='trial' if retry else 'base'
    expected=c.read(b.PLAN/'dispatch.json')[reference]
    probes=c.read(b.PLAN/'sequence.json')[reference]
    records={}
    hits=Counter()
    def enter(code,offset):
        hits[code.co_qualname]+=1
    mon=sys.monitoring
    tool=mon.COVERAGE_ID
    mon.use_tool_id(tool,'v8 checkout')
    try:
        mon.register_callback(tool,mon.events.PY_START,enter)
        if retry:
            for name in ('simple_sale','stale_checkout'):
                mon.set_local_events(tool,getattr(agent.Heron,name).__code__,mon.events.PY_START)
        for family,answer in [('ordinary','Yes, please place this order.'),
                              ('existing','Place this order if the total is exactly 11 USD.'),
                              ('limited','Buy it if the total stays below 12 USD.')]:
            for n in (3,4,8):
                for case in anatomy.OFFERS:
                    records[f'{family}/{case}/{n}']=anatomy.observe(agent,f,case,n,answer)
    finally:
        mon.register_callback(tool,mon.events.PY_START,None)
        mon.free_tool_id(tool)
    digest=c.sha256(json.dumps(records,sort_keys=True).encode()).hexdigest()
    assert dict(hits)==expected['calls'],(arm,hits)
    assert all(records[k]==v for k,v in expected['traces'].items()),arm
    if arm not in ('retry','issue'):
        assert digest==expected['digest'],(arm,digest)
    requests=sum(r['requests'] for r in records.values())
    assert requests==(793 if arm in ('base','retry') else 781),(arm,requests)
    for k,outcome in probes['attempts'].items():
        case,step=k.split('/')
        assert sequence.probe(f,agent,case,int(step))==outcome
    return dict(sha256=agent.source_digest,episodes=len(records),digest=digest,calls=hits,
                requests=requests,sequence_probes=len(probes['attempts'])),records

def paired(rows):
    assert rows['source']==rows['distribution']
    changed=[]
    saved={}
    for key,base in rows['base'].items():
        retry,issue,both=(rows[k][key] for k in ('retry','issue','source'))
        assert retry['requests']==base['requests'],key
        if issue!=base:
            assert retry==base and both==issue,key
            assert dict(base,requests=issue['requests'])==issue,key
            assert any(attempt['hold'] for attempt in issue['dispatch']),key
            saved[key]=base['requests']-issue['requests']
            assert saved[key]>0
        else:
            assert both==retry,key
        if retry['actions']!=base['actions']:
            assert retry['actions'][:3]==base['actions'][:3],key
            assert retry['actions'][3]==dict(name='skip_sale',args={})
            assert base['actions'][3]==dict(name='pay_now',args={})
            changed.append(key)
    assert changed==c.read(b.PLAN/'dispatch.json')['trial']['changed']
    assert sum(saved.values())==12
    return dict(prevented=changed,saved_after_hold=saved)

def run():
    assert __debug__
    b.LAB.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=b.LAB) as work:
        paths=materialize(Path(work))
        f=runpy.run_path(str(b.PLAN.parent/'v7-build/trace.py'))['f']
        checks,rows={},{}
        for k,path in paths.items():
            checks[k],rows[k]=checkout(f,path,k)
        comparison=paired(rows)
        costs=economy.exercise(paths)
        expected=c.read(b.PLAN/'economy.json')
        for k,path in paths.items():
            pin=c.sha256(path.read_bytes()).hexdigest()
            ref='base' if k in ('retry','base') else 'issue' if k=='issue' else 'combined'
            wanted=dict(expected[ref],sha256=pin)
            if k=='retry':
                # A non-control arm also reports deltas when both values are zero.
                wanted['totals']=dict(wanted['totals'],more_requests=0,saved_micros=0)
            assert costs[k]==wanted,k
            assert checks[k]['sha256']==pin
        assert checks['source']==checks['distribution'] and costs['source']==costs['distribution']
        return dict(checkout=checks,scheduling=costs,paired=comparison)

if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
