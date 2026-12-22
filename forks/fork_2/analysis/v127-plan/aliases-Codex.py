"""Enumerate receiver-agnostic item access sites and confirm actual receivers in real entry replays."""
from pathlib import Path
import ast,sys,runpy,json,lzma
from collections import Counter
K=Path(__file__).resolve().parent
Q=runpy.run_path(str(K/'quantity-Codex.py'))
R,E=Q['R'],Q['E']
attrs=set('items name shelf qty musts told dropped budget pick bound quantity'.split())
def inventory(path):
    source=path.read_text().splitlines()
    tree=ast.parse('\n'.join(source))
    parent={child:n for n in ast.walk(tree)for child in ast.iter_child_nodes(n)}
    rows=[]
    for n in ast.walk(tree):
        if not isinstance(n,ast.Attribute)or n.attr not in attrs:continue
        p=parent[n]
        if n.attr=='items'and isinstance(p,ast.Call)and p.func==n:continue
        role=type(n.ctx).__name__
        if isinstance(p,ast.Attribute)and p.attr in ('append','extend','update','clear','pop','remove','sort','add'):role='mutation/'+p.attr
        chain=[]
        while p in parent:
            if isinstance(p,(ast.ClassDef,ast.FunctionDef,ast.AsyncFunctionDef)):chain.append(p.name)
            p=parent[p]
        rows.append([n.attr,n.lineno,n.col_offset,role,'.'.join(reversed(chain))or'<module>',ast.unparse(n.value),source[n.lineno-1].strip()])
    return sorted(rows)
def main(q,z):
    original=json.loads(lzma.open(z/'quantity-Codex.json.xz').read())
    meta=json.loads((q/'meta.json').read_bytes())
    data={};counts={}
    for arm in ('base','clause'):
        pair=R['load'](q,arm)
        m=pair[0]
        names=m.agent_main.__globals__
        events=[]
        run=Q['exercise']()
        def trace(f,event,v):
            if f.f_globals is not names:return None
            if event not in ('call','return','line'):return trace
            local=f.f_locals
            s=local.get('self')
            if isinstance(s,m.Item):
                if f.f_code.co_name=='__init__'and event=='return':events.append(['created',f.f_lineno,s.qty])
            elif isinstance(s,m.Loom):
                found=[]
                for name,item in local.items():
                    if isinstance(item,m.Item):found.append([name,item.qty,item.name])
                state=[getattr(i,'qty',None)for i in vars(s).get('items',[])if isinstance(i,m.Item)]
                current=[state,found]
                if current!=last[0]or event=='call'and f.f_code.co_name in ('assignments_fit','purchase_hold','set_cart','act','note_cart','finish'):
                    events.append([f.f_code.co_name,event,f.f_lineno,current,dict(getattr(s,'cart_lines',{}))])
                    last[0]=current
            return trace
        sites=inventory(q/'arms'/(arm+'.py'))
        cases={}
        for name,c in original['inputs'].items():
            if c['product']!='jar'or c['needed']!=3 or c['ending']!='split':continue
            last=[None]
            events=[]
            sys.settrace(trace)
            try:w=json.loads(E['pack'](run(pair,c,'live')))
            finally:sys.settrace(None)
            assert w==original['rows'][arm][name]
            cases[name]=events
        counts[arm]=dict(n=len(cases),events=sum(map(len,cases.values())),sites=Counter(x[0]for x in sites))
        data[arm]=dict(sites=sites,paths=cases)
        print(arm,counts[arm])
    E['save'](z,'aliases',data,dict(by=counts,programs={a:meta[a]for a in data}))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
