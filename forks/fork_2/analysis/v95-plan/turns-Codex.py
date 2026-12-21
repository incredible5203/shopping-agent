"""Replay the same approval, then propose one purchase through the actual planning loop."""
from pathlib import Path
from collections import Counter
import inspect,json,sys,runpy,lzma
J=Path(__file__).resolve().parent
M=runpy.run_path(str(J/'compare-Codex.py'))
K,G,pack,sha=[M[n]for n in ('K','G','pack','sha')]
S=K['S']
def visitor():
    body=inspect.getsource(S['visitor'])
    old="    env=dict(N['visit'].__globals__)"
    injection="""    begin=body.index("    if c['route']=='direct'")
    end=body.index("    if not ep.finished:ep.finish()",begin)
    body=body[:begin]+'''    history=[]
    def propose(*args,**kwargs):
        history.append(ep.step)
        return dict(tool_calls=[dict(id='sale',type='function',function=dict(name=ep.role('buy'),arguments=json.dumps(shop.yes)))])
    ep.think=propose
    ep.turns(1,1)
    opening.update(proposals=history,held=ep.held_call,closed=bool(ep.finished),steps=ep.step)
'''+body[end:]
    env=dict(N['visit'].__globals__,json=json)"""
    assert body.count(old)==1
    env=dict(S)
    exec(compile(body.replace(old,injection),'single-proposal','exec'),env)
    return env['visitor']()
def cards():
    cs={k:c for k,c in S['cases']().items()if c['route']=='direct'and c['part']and c['gap']!=9}
    for k,c in K['openings']():
        if c['route']=='direct'and c['mode']=='set'and not c['sparse']:cs['extra/'+k]=c
    return cs
def run(q):
    visit=visitor()
    out={}
    cs=cards()
    for arm in ('base94','opening','combined'):
        pair=M['module'](q,arm)
        rows=out[arm]={}
        for k,c in cs.items():rows[k]=M['visit'](visit,pair,c)
        print(arm,len(rows),flush=True)
    return out
def report(data):
    cs=cards()
    result={}
    for arm,rows in data.items():
        stats=result[arm]={}
        assert rows.keys()==cs.keys()
        for k,c in cs.items():
            r=rows[k]
            counts=G['count'](c,data['base94'][k],r)
            a=r['opening']
            assert len(a['proposals'])==1 and r['contacts']==c['prompts']
            counts.update(ended=int(a['closed']),veto=int(a['held']=='Conditional payment not verified'),
                at_turn=a['steps'],proposed=len(a['proposals']))
            for tag in ('all','extra/'+c['script']if k.startswith('extra/')else '/'.join(k.split('/')[:4]),c['shape']):
                stats.setdefault(tag,Counter()).update(counts)
        print(arm,stats['all'])
    return dict(cases=sha(pack(cs)),results=result)
if __name__=='__main__':
    f=J/'turns-Codex.json.xz'
    if sys.argv[1]!='--check':
        q=Path(sys.argv[1])
        data=run(q)
        f.write_bytes(lzma.compress(pack(data),preset=3))
    record=dict(report(G['unpack'](f)),archive=sha(f.read_bytes()))
    if sys.argv[1]!='--check':f.with_suffix('').write_text(json.dumps(record,indent=1,sort_keys=True)+'\n')
    assert json.loads(f.with_suffix('').read_bytes())==record
