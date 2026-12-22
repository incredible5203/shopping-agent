"""Use the numbered file directly. Reverse test order, retain both seller records and trace the first changed branch."""
from pathlib import Path
import runpy,lzma,sys,json
from collections import Counter
K=Path(__file__).resolve().parent
A=K.parent
D=runpy.run_path(str(K/'direction-Codex.py'))
E=D['E']
def observe(pair,c):
    obj=pair[0]
    rows=[]
    def monitor(frame,event,value):
        if frame.f_globals is not obj.agent_main.__globals__:return
        name=frame.f_code.co_name
        if name not in ('act','grows','cart_moves','review_requirement','note_cart','absorb','call','current_view','cart_sets','note_seen','record'):return
        if event not in ('call','return') and not(event=='line'and name in ('act','grows')):return monitor
        local=frame.f_locals
        state=vars(local['self'])if 'self'in local else{}
        snapshot={k:repr(state[k])[:210]for k in ('cart_at','cart_seen_at','cart_lines','cart_view','observed_attrs','stock_key','pending_write','mandate','edit_hold','rows_rev','cart_pause','checkout_permission','step')if k in state}
        args={k:repr(local[k])[:210]for k in ('i','q','v','x','r','name','args','off','a','p','ident','payable')if k in local}
        rows.append([name,event,frame.f_lineno,args,snapshot,str(bool(value))if event=='return'else''])
        return monitor
    sys.settrace(monitor)
    try:out=D['visit'](pair,c)
    finally:sys.settrace(None)
    return json.loads(E['pack'](out)),rows
def main(t):
    q,z=t/'proposed',t/'new'
    meta=json.loads((q/'meta.json').read_bytes())
    original=A.parent/'agent_v125.py'
    assert original.read_bytes()==(q/'arms/base.py').read_bytes()
    src=json.load(lzma.open(z/'direction-Codex.json.xz'))
    trace={};totals={}
    watch=['set/1/2/wrong/fresh','set/3/1/wrong/fresh','set/1/2/wrong/stale','set/0/1/revived/fresh',
           'set/1/2/changed/fresh','set/1/2/retired/fresh','ADD/1/1/wrong/reverse','Remove/3/1/wrong/reverse',
           'set/1/3/told/bool','set/1/3/told/duplicate','decrement/3/1/wrong/fresh','set/0/1/sparse/fresh']
    for arm,path in [('base',original),('combined',q/'arms/combined.py')]:
        assert E['sha'](path.read_bytes())==meta[arm]['sha256']
        pair=D['A']['FIX']['load'](str(path))
        known=src['rows']['base']|src['rows'][arm]
        counts=Counter()
        for key,c in reversed(src['inputs'].items()):
            got=json.loads(E['pack'](D['visit'](pair,c)))
            assert got==known[key],(arm,key)
            counts.update(n=1,correct=int(got['correct']))
        for key in watch:
            value,steps=observe(pair,src['inputs'][key])
            assert value==known[key]
            trace[arm+'/'+key]=steps
        totals[arm]=counts
        print(arm,counts,flush=True)
    E['save'](z,'confirm',trace,dict(programs={a:meta[a]for a in totals},totals=totals,traces=len(trace)))
if __name__=='__main__':main(Path(sys.argv[1]))
