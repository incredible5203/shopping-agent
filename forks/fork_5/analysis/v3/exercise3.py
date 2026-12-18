"""Re-run the selected v3 experiments on actual agent bytes, never on a trial variant."""
import ast
from collections import Counter
import json
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import controls
from controls import d
import limits3

def load(path):
    assert path.parent==d.FORK and path.name in ('agent.py','agent_v3.py') and not path.is_symlink()
    raw=path.read_bytes()
    assert len(raw)<900000 and d.sha(d.SOURCE)==d.SHA
    a=d.load(raw.decode('utf-8'))
    allowed=json.loads((HERE/'allowlist.json').read_bytes())['models']
    assert {a.LIGHT,a.HEAVY,a.SPARE}=={'anthropic/claude-haiku-5.5','anthropic/claude-sonnet-5.5','openai/gpt-6-luna'}<=set(allowed)
    return a

def changes(raw):
    def index(data):
        return {cls.name+'.'+fn.name:ast.dump(fn) for cls in ast.parse(data).body if isinstance(cls,ast.ClassDef)
                for fn in cls.body if isinstance(fn,ast.FunctionDef)}
    old,new=index(d.SOURCE),index(raw)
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

def validate(path):
    raw=path.read_bytes()
    a=load(path)
    changed=changes(raw)
    table=d.read('decision.json')
    table['limits']=d.read('limits.json')['trials']
    groups={
        'episodes':lambda:d.episodes.episodes(a),
        'fresh':lambda:{key:d.run(a,key) for key in d.ALL},
        'multi':lambda:{col+'/'+key:r for col in ('original','seller','vendor','brand','availability')
                        for key,r in d.mixed_rows(a,None if col=='original' else col).items()},
        'limits':lambda:{key:limits3.special(a,key) for key in d.one(table['limits'],d.FINAL)},
        'independent':lambda:controls.challenge(a),
    }
    out=dict(sha256=d.sha(raw),reference=d.SHA,changed=sorted(changed),target=d.FINAL,entrypoint={})
    coverage=set()
    for name,run in groups.items():
        rows,covered=run_group(run,changed)
        coverage.update(covered)
        group=dict(cases=len(rows),methods=covered)
        if name=='independent':
            group['results']=rows
        else:
            expected=d.one(table[name],d.FINAL)
            assert rows==expected,(name,[k for k in set(rows)|set(expected) if rows.get(k)!=expected.get(k)])
            group['matched_records']={k:d.sha(d.encode(row).encode()) for k,row in rows.items()}
            previous=d.one(table[name],'v2')
            if name in ('episodes','fresh'):
                assert rows.keys()==previous.keys()
                group['v2']=totals(previous)
                group['v3']=totals(rows)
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
    branches=d.e.normalized(d.focused(a))
    assert len(branches)==37 and branches==d.one(table['branches'],d.FINAL)
    out['branches']=branches
    out['prior']=d.regress(a)
    assert out['prior']==table['old_checks']['v2']
    return out

if __name__=='__main__':
    assert __debug__
    src=d.FORK/('agent_v3.py' if '--frozen' in sys.argv else 'agent.py')
    print(d.encode(validate(src)),end='')
