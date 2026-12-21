"""Count executed conditional loads and inspect simultaneous instances on the unchanged interpreter."""
import sys,dis,runpy,json,types
from collections import Counter,defaultdict
from copy import deepcopy
from pathlib import Path
J=Path(__file__).resolve().parent
R=runpy.run_path(str(J/'trace-Codex.py'))
mon=sys.monitoring
def sharing(mod,example):
    store=R['B']['W']['visit'].__globals__['Tidelog'](example)
    env=dict(policy_view=dict(query=example['request'],tools=store.tools,max_steps=example['limit']),binding={})
    a,b=[mod.Loom(dict(environment=deepcopy(env)))for _ in range(2)]
    def walk(v,top,seen):
        if id(v)in seen:return
        seen.add(id(v))
        if isinstance(v,(dict,set,list)):
            owners[id(v)].add(top)
            for x in v.values()if isinstance(v,dict)else v:walk(x,top,seen)
        if isinstance(v,tuple):
            for x in v:walk(x,top,seen)
        if type(v).__module__==mod.__name__ and hasattr(v,'__dict__'):walk(vars(v),top,seen)
    owners=defaultdict(set)
    for name,obj in [('first',a),('second',b)]:
        for key,v in vars(obj).items():walk(v,name+'.'+key,set())
    shared=sorted({tuple(sorted(keys))for keys in owners.values()if len(keys)>1})
    by_order=[pair for pair in shared if len({k.split('.')[0]for k in pair})>1]
    a.cart_lines['probe']=3
    a.checkout_pending['probe']={'price'}
    a.chat.append(dict(role='user',content='probe'))
    a.msg_used+=1
    assert 'probe'not in b.cart_lines and 'probe'not in b.checkout_pending and not b.chat and not b.msg_used
    return dict(objects=len(owners),shared=[list(p)for p in shared],cross=[list(p)for p in by_order])
def inspect(q,arm,deck):
    mod,client=R['G']['pair'](R['B']['W'],q,arm)
    keys={}
    counts=Counter()
    errors=[]
    def record(code,offset):
        if (k:=keys.get((id(code),offset))):counts[k]+=1
    def failure(code,offset,exc):
        if isinstance(exc,UnboundLocalError):errors.append([code.co_qualname,offset,str(exc)])
    token=mon.PROFILER_ID
    mon.use_tool_id(token,'conditional locals')
    mon.register_callback(token,mon.events.INSTRUCTION,record)
    mon.register_callback(token,mon.events.RAISE,failure)
    codes=[]
    for cls in mod.Loom.__mro__:
        for f in vars(cls).values():
            if not isinstance(f,types.FunctionType):continue
            co=f.__code__
            for op in dis.get_instructions(co):
                if op.opname=='LOAD_FAST_CHECK':
                    keys[id(co),op.offset]=(co.co_qualname,op.argval,op.positions.lineno,op.positions.col_offset,op.offset)
                    if co not in codes:codes.append(co)
    assert len(codes)==5
    try:
        mon.set_events(token,mon.events.RAISE)
        for co in codes:mon.set_local_events(token,co,mon.events.INSTRUCTION)
        for n,k,visit,c,expected in deck:
            assert json.loads(R['pack'](visit((mod,client),c)))==expected[arm],(arm,n,k)
    finally:
        mon.set_events(token,0)
        for co in codes:mon.set_local_events(token,co,0)
        for event in (mon.events.INSTRUCTION,mon.events.RAISE):mon.register_callback(token,event,None)
        mon.free_tool_id(token)
    assert not errors and counts
    data=[[*site,counts[site]]for site in sorted(keys.values())]
    return dict(sites=len(keys),executed=len(counts),reads=sum(counts.values()),exceptions=errors,access=data,
                aliases=sharing(mod,next(c for n,k,v,c,e in deck if n=='between')))
if __name__=='__main__':
    q=Path(sys.argv[1]).resolve()
    f=q/'locals-Codex.json'
    if q!=J:
        deck=R['sample']()
        data={arm:inspect(q,arm,deck)for arm in R['names']}
        f.write_text(json.dumps(data,sort_keys=True,indent=1)+'\n')
    data=json.loads(f.read_bytes())
    for arm,r in data.items():
        assert r['sites']==len(r['access'])and r['reads']==sum(t[-1]for t in r['access'])
        assert r['executed']==sum(bool(t[-1])for t in r['access']) and not r['exceptions']
        assert not r['aliases']['cross']
        print(arm,r['sites'],r['executed'],r['reads'],r['aliases'])
    assert data['base93']['sites']==91
