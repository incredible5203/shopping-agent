"""Pin v2 and map functions and public observations. No archived agent is loaded."""
from pathlib import Path
import ast, csv, gzip, hashlib, json, re, subprocess, sys
from collections import Counter, defaultdict
HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
ROOT=FORK.parents[1]
sys.path.insert(0,str(HERE.parent/'v1-plan'))
import history
SHA='151deba5337e901925e7fb6acca8da8378e86c47916743b73f397b3f440034b8'
BUILD='60082c11745c28e7dfd720ed92e41b79b2caca0f'
FREEZE='ee64dfcf0f94dab92b484f4bceba231898a2346a'
SOURCE=(FORK/'agent_v2.py').read_bytes()
def sha(b):
    return hashlib.sha256(b).hexdigest()
def read(name):
    return json.loads((HERE/name).read_bytes())
def encode(value):
    return json.dumps(value,indent=1,sort_keys=True,allow_nan=False)+'\n'
def pin():
    assert sha(SOURCE)==SHA and len(SOURCE)==799014
    record=read('../../agent_v2.json')
    assert record['artifact']['sha256']==SHA and record['build_commit']==BUILD and record['gates']['ok']
    for name in ('agent_v2.py','agent.py','dist/agent.py','agent_v2.json'):
        path=FORK/name
        raw=path.read_bytes()
        assert not path.is_symlink() and (name.endswith('.json') or raw==SOURCE)
        rev=FREEZE if 'v2' in name else BUILD
        assert subprocess.check_output(['git','show',rev+':'+str(path.relative_to(ROOT))],cwd=ROOT)==raw
    assert read('../v2/checks.json')['sha256']==SHA
    return dict(build=BUILD,freeze=FREEZE,bytes=len(SOURCE),sha256=SHA)

def dependencies():
    tree=ast.parse(SOURCE)
    funcs={c.name+'.'+f.name:f for c in tree.body if isinstance(c,ast.ClassDef)
           for f in c.body if isinstance(f,ast.FunctionDef)}
    funcs.update({f.name:f for f in tree.body if isinstance(f,ast.FunctionDef)})
    names=defaultdict(set)
    for k in funcs:
        names[k.split('.')[-1]].add(k)
    incoming=defaultdict(set)
    fields=defaultdict(lambda:defaultdict(set))
    result={}
    for name,f in funcs.items():
        calls=set()
        rw=defaultdict(set)
        for node in ast.walk(f):
            if isinstance(node,ast.Attribute) and isinstance(node.value,ast.Name) and node.value.id in ('self','episode') and node.attr not in names:
                kind='write' if isinstance(node.ctx,ast.Store) else 'read'
                rw[kind].add(node.attr)
                fields[node.attr][kind].add(name)
            if not isinstance(node,ast.Call):
                continue
            fn=node.func
            dest=set()
            if isinstance(fn,ast.Name) and fn.id in funcs:
                dest={fn.id}
            if isinstance(fn,ast.Attribute):
                receiver=ast.unparse(fn.value)
                if receiver in ('self','episode','self.env','self.models'):
                    dest=names[fn.attr]
                    if receiver in ('self.env','self.models'):
                        prefix='_EnvLane.' if receiver=='self.env' else '_ModelLane.'
                        dest={k for k in dest if k.startswith(prefix)}
                if receiver.startswith('self.') and receiver.count('.')==1 and fn.attr in ('add','extend','update','append','setdefault','discard','pop','clear','remove'):
                    k=receiver[5:]
                    fields[k]['mutate'].add(name)
                    rw['mutate'].add(k)
            for d in dest:
                calls.add(d)
                incoming[d].add(name+'@'+str(node.lineno))
        result[name]=dict(lines=[f.lineno,f.end_lineno],calls=sorted(calls),**{k:sorted(v) for k,v in rw.items()})
    for k,v in result.items():
        v['callers']=sorted(incoming[k])
    return dict(control=pin(),functions=result,fields={n:{k:sorted(v) for k,v in row.items()} for n,row in fields.items()})

def records():
    for r in csv.DictReader(history.INDEX.open()):
        race,eid=r['race'],r['episode']
        parent=history.CACHE/(f'magic-2026-12-18/race{race}' if race!='54' else 'wesley-2026-12-15/race54/raw')
        raw=json.loads(gzip.decompress((parent/'feedback'/eid[:2]/(eid+'.json.gz')).read_bytes()))
        data=raw.get('body',raw)
        assert sha(json.dumps(data,sort_keys=True).encode())==r['feedback_sha256']
        yield r,data

def archive():
    modes=defaultdict(Counter)
    shapes=defaultdict(Counter)
    stats=defaultdict(Counter)
    tasks=defaultdict(list)
    terminal=defaultdict(set)
    cases=[]
    for r,d in records():
        turns=d['interaction']
        calls=[c for t in turns for c in t['calls']]
        end=calls[-1]
        family=r['family']
        terminal[family,end['tool_name']].add(r['terminal'])
        writes=[i for i,c in enumerate(calls) if c['tool_name'] in history.EDIT]
        args=end['args']
        modes[family+' '+r['terminal']][json.dumps({k:(str(v)[:20] if type(v) in (bool,int) or isinstance(v,str) and len(v)<=20 else type(v).__name__) for k,v in args.items()},sort_keys=True)]+=1
        reply=[]
        changed=0
        for i,c in enumerate(calls):
            t=next((x for x in turns if x.get('shopper_message') is not None and c in x['calls']),None)
            if not t:
                continue
            obs=c['observation']
            keys=','.join(sorted(obs)) if isinstance(obs,dict) else type(obs).__name__
            match=([k for k,v in obs.items() if isinstance(v,str) and v==t['shopper_message']] if isinstance(obs,dict) else ['literal'] if obs==t['shopper_message'] else [])
            shape=keys+' -> '+','.join(match)
            shapes[shape]['total']+=1
            shapes[shape]['passing']+=int(r['result']=='passed')
            reply.append(i)
            changed+=int(bool(history.SPLIT.search(t['shopper_message'])))
        edits_after=bool(writes and reply and writes[-1]>reply[-1])
        row=dict(episode=r['episode'],family=family,race=r['race'],task=r['task'],result=r['result'],
                 disposition=r['terminal'],tool=end['tool_name'],replies=len(reply),last_edit_after_reply=edits_after,
                 split=bool(changed),split_last=bool(reply and history.SPLIT.search(next(t['shopper_message'] for t in reversed(turns) if t.get('shopper_message') is not None))),
                 early_end_after_edit=bool(writes and len(calls)-1-writes[-1]<=2),query_visible=bool(d.get('query')))
        cases.append(row)
        tasks[r['race'],r['task']].append(row)
    for row in cases:
        row['shared']=len(terminal[row['family'],row['tool']])==2
        group=tasks[row['race'],row['task']]
        assert len(group)==2
        row['other_pass']=any(o is not row and o['result']=='passed' for o in group)
        for key in ('all',row['result'],row['family'],row['disposition']+'/'+row['result']):
            counts=stats[key]
            counts['episodes']+=1
            counts['replies']+=row['replies']
            for name,v in row.items():
                if type(v) is bool:
                    counts[name]+=int(v)
    assert len(cases)==720
    return dict(stats=stats,shapes=shapes,episodes=cases,shared_arguments={k:v for k,v in modes.items() if k.split()[0] in {r["family"] for r in cases if r["shared"]}})
if __name__=='__main__':
    assert __debug__
    pin()
    print(encode(archive() if '--raw' in sys.argv else dependencies()),end='')
