"""Re-run the selected v4 experiments on actual agent bytes, never on a trial variant."""
import ast
from collections import Counter
import json
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v4-plan')]
import follow4 as f
import recheck4
from matrix4 import d,w,c,o as plan

def load(path):
    assert path.parent==d.FORK and path.name in ('agent.py','agent_v4.py') and not path.is_symlink()
    raw=path.read_bytes()
    assert len(raw)<900000 and d.sha(plan.SOURCE)==plan.SHA
    a=d.load(raw.decode('utf-8'))
    allowed=json.loads((HERE/'allowlist.json').read_bytes())['models']
    assert {a.LIGHT,a.HEAVY,a.SPARE}=={'anthropic/claude-haiku-5.5','anthropic/claude-sonnet-5.5','openai/gpt-6-luna'}<=set(allowed)
    return a

def changes(raw):
    def index(data):
        return {cls.name+'.'+fn.name:ast.dump(fn) for cls in ast.parse(data).body if isinstance(cls,ast.ClassDef)
                for fn in cls.body if isinstance(fn,ast.FunctionDef)}
    old,new=index(plan.SOURCE),index(raw)
    assert old.keys()<=new.keys()
    return {k for k in new if old.get(k)!=new[k]}

def run_group(func,changed):
    visited=set()
    def trace(frame,event,arg):
        if event=='call' and frame.f_code.co_filename=='<plan>':
            visited.add(frame.f_code.co_qualname)
    saved=sys.getprofile()
    sys.setprofile(trace)
    try:
        records=d.e.normalized(func())
    finally:
        sys.setprofile(saved)
    return records,sorted(visited & changed)

def totals(rows):
    calls=contacts=steps=paid=peak=0
    outcomes=Counter()
    for entry in rows.values():
        calls+=entry.get('requests',entry.get('calls'))
        contacts+=len(entry['contacts'])
        steps+=entry['steps']
        paid+=entry['paid']
        peak=max(peak,entry['paid']+entry['unknown'])
        outcomes[entry['outcome']]+=1
    assert peak<=48855
    return dict(cases=len(rows),outcomes=dict(outcomes),requests=calls,contacts=contacts,steps=steps,
                paid=paid,peak_exposure=peak)

def boundaries(a):
    rows={}
    cases={
        'new-call':('offer/live',dict(available=True,status='current',available_units=4),'pay'),
        'units-disagree':('offer/live',dict(units_available=1),'leave'),
        'currency-conflict':('offer/live',dict(currency_code='CAD'),'leave'),
        'wrong-type':('offer/live',dict(stock='4'),'leave'),
        'pending-delivery':('answer/positive',dict(reply='Yes.',delivery={'pending':True}),'leave'),
        'two-fields':('answer/positive',dict(reply='Yes.',body={'answer':'No.'}),'leave'),
        'revocation':('answer/positive',dict(reply='Yes.',details={'withdrawn':True}),'leave'),
        'confirmed':('answer/positive',dict(reply='Yes.',authorized=True,delivered=True),'pay'),
    }
    for key,(label,changes,outcome) in cases.items():
        def factory(a,label):
            shop=w.Shop(a,label)
            if label.startswith('offer/'):
                shop.live.update(changes)
            else:
                shop.reply=changes
            return shop
        row=w.run(a,label,factory=factory)
        assert row['terminal']==[outcome] and row['outcome']==outcome and row['end'],(key,row['outcome'])
        rows[key]=row
    q=d.p.initial(a)
    for name,value,expected in (
        ('nested-uncertain',dict(accepted=False,detail=[dict(payment_captured=True)]),False),
        ('nested-wait',dict(status='declined',detail=dict(order_status='processing')),False),
        ('nested-denial',dict(accepted=False,details=[dict(placed=False,status='declined')]),True),
        ('empty-denial',dict(refusal=['','false',None]),False),
    ):
        result=q.purchase_refused(dict(observation=value))
        assert result is expected,name
        rows[name]=dict(observation=value,retry_permitted=result)
    return rows

def validate(path):
    raw=path.read_bytes()
    a=load(path)
    changed=changes(raw)
    matrix=plan.read('matrix.json')
    latest=plan.read('decision.json')
    groups={
        'later':lambda:f.m.probes(a),
        'episodes':lambda:d.episodes.episodes(a),
        'fresh':lambda:{key:d.run(a,key) for key in d.ALL},
        'multi':lambda:f.m.multi(a),
        'limits':lambda:{key:f.limits.special(a,key) for key in matrix['limits']},
        'extra':lambda:w.additional.challenge(a),
        'repair':lambda:f.restored(a),
    }
    out=dict(sha256=d.sha(raw),reference=plan.SHA,changed=sorted(changed),target=f.FINAL,entrypoint={})
    coverage=set()
    for name,run in groups.items():
        rows,covered=run_group(run,changed)
        coverage.update(covered)
        expected=d.one(latest[name],f.FINAL) if name in latest else d.one(matrix[name],f.PRE)
        assert rows==expected,(name,[k for k in set(rows)|set(expected) if rows.get(k)!=expected.get(k)])
        group=dict(cases=len(rows),methods=covered,
                   matched_records={k:d.sha(d.encode(row).encode()) for k,row in rows.items()})
        if name in ('episodes','fresh','later'):
            previous=d.one(matrix['tests' if name=='later' else name],'v3')
            assert rows.keys()==previous.keys()
            group['v3']=totals(previous)
            group['v4']=totals(rows)
            group['different_records']=sorted(k for k in rows if previous[k]!=rows[k])
            group['changed_outcomes']={k:[previous[k]['outcome'],r['outcome']] for k,r in rows.items()
                                       if r['outcome']!=previous[k]['outcome']}
        if name=='multi':
            assert len(rows)==40
            for k,r in rows.items():
                assert r['outcome'] and r['steps'][-1]==('pay' if k.endswith('/valid') else 'leave'),k
            group['purchases']=sorted(k for k,r in rows.items() if r['steps'][-1]=='pay')
        if name=='limits':
            group['outcomes']={k:r['outcome'] for k,r in rows.items()}
        out['entrypoint'][name]=group
    out['missing_from_entrypoint']=sorted(changed-coverage)
    assert not out['missing_from_entrypoint'],out['missing_from_entrypoint']
    for name,rows in [('branches',d.focused(a)),('paths',{k:c.branch(a,k) for k in latest['paths']}),
                      ('roles',c.aliases(a)),('recheck',{k:recheck4.probe(a,k) for k in plan.read('recheck.json')})]:
        rows=d.e.normalized(rows)
        expected=(d.one(matrix[name],f.PRE) if name in ('roles','branches') else
                  d.one(latest[name] if name=='paths' else plan.read('recheck.json'),f.FINAL))
        assert rows==expected,name
        out[name]=rows
    out['boundaries']=boundaries(a)
    out['prior']=d.regress(a)
    out['contact']=f.revisit(a)
    assert out['prior']==latest['legacy'] and out['contact']==latest['contact'][f.FINAL]
    return out

if __name__=='__main__':
    assert __debug__
    src=d.FORK/('agent_v4.py' if '--frozen' in sys.argv else 'agent.py')
    print(d.encode(validate(src)),end='')
