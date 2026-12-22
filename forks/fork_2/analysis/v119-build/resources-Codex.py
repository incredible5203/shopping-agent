"""Replay each entry through agent_main. Alternate local transport exercises the normal budget, accounting and cache."""
from pathlib import Path
from collections import Counter
import sys,runpy,json,lzma,inspect,zipfile,types
J=Path(__file__).resolve().parent
U=J.parent/'v119-architecture'
X=runpy.run_path(str(U/'episodes-Codex.py'))
E=X['E']
def archived(name):
    with zipfile.ZipFile(U/'observations-Codex.zip')as z:
        h=json.loads(z.read('test/'+name+'-Codex.json'))['archive']
        raw=z.read('rows/'+h+'.json.xz')
        assert E['sha'](raw)==h
        return json.loads(lzma.decompress(raw))
def accounting():
    text=inspect.getsource(X['run'])
    a=text.index('        def ask_brief(s):')
    b=text.index('        def read_request(s):',a)
    text=text[:a]+'''            def send(t,seconds):
                request(t.kind,t.body)
                if t.kind=='loop':
                    if s.loop_calls>7:message={'content':'stop'}
                    else:
                        op='buy' if s.held_cart() else 'cart'
                        args=real.yes if op=='buy' else dict(item_id=ident,quantity=1)
                        if op=='cart' and real.delta:args.update(operation='add')
                        message={'tool_calls':[dict(function=dict(name=real.roles[op],arguments=args))]}
                else:
                    body=brief if t.kind.startswith('brief')else {'ask':[dict(item=1,label='width')]}if t.kind=='plan'else {}
                    message={'content':json.dumps(body)}
                usage=dict(cost=c.get('tariff',0.00015),prompt_tokens=max(1,len(str(t.body))//4),completion_tokens=35)
                t.result=types.SimpleNamespace(data=dict(choices=[dict(message=message)],usage=usage))
                t.done.set()
                return t
            s.models.send=send
''' +text[b:]
    text=text.replace('and not s.model_rows and not s.cost','and len(s.model_rows)==len(prompts)<=s.limits.all_calls and s.cost<=s.limits.spend_hard and s.clock()<s.limits.task_seconds')
    text=text.replace('return dict(errors=errors,actions=',"""return dict(account=dict(limit=s.limits.all_calls,charged=round(s.cost,8),cap=s.limits.spend_hard,clock_cap=s.limits.task_seconds,
                     calls=s.calls,loop=s.loop_calls,invocations=len(s.model_rows)),errors=errors,actions=""")
    env=dict(X,types=types)
    exec(text,env)
    return env['run']
def load(q,arm):
    path=q/f'arms/{arm}.py'
    assert E['sha'](path.read_bytes())==json.loads((q/'meta.json').read_text())[arm]['sha256']
    return X['api']['FIX']['load'](str(path))
def run(q,out,mode):
    summary={};reports={}
    for title in ('challenge','episodes'):
        old=archived(title)
        inputs=old['inputs']
        fn=accounting()if mode=='accounting'else X['run']
        rows={}
        for arm in ('base','reference','blind','selected'):
            pair=load(q,arm)
            obs={};by={}
            for k,c in inputs.items():
                t=json.loads(E['pack'](fn(pair,c,arm)))
                if mode=='resource'and arm in ('base','reference'):
                    assert t==old['rows']['base'if arm=='base'else'compiled_local_explicit_pause'][k],k
                b=rows.get('reference',rows.get('base',{})).get(k,t)
                base=rows.get('base',{}).get(k,t)
                n=len(t['prompts'])
                v=Counter(n=1,correct=int(not t['errors']),lost=int(not b['errors']and bool(t['errors'])),new=int(bool(set(t['errors'])-set(b['errors']))),
                   calls=n,more=int(n>len(b['prompts'])),more_base=int(n>len(base['prompts'])),contacts=len(t['messages']),steps=len(t['actions']),
                   actions=int(t['actions']!=b['actions']),unfinished=int(not t['end']),crash=len(t['faults']),changed=int(t['prompts']!=b['prompts']))
                v.update(t['errors'])
                for g in ('all',c['mode'],c['ending'],'budget/'+str(c['count']),k.split('/')[0]):
                    by.setdefault(g,Counter()).update(v)
                obs[k]=t
            rows[arm]=obs
            summary[title+'/'+arm]=by
            print(mode,title,arm,by['all'],flush=True)
        reports[title]=dict(inputs=inputs,rows=rows)
    E['save'](out,mode,reports,dict(by=summary))
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])
