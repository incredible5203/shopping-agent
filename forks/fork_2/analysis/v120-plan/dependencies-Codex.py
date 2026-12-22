"""Pin every frozen code scope and join field uses, direct callers, decision sites and measured entry traces."""
from pathlib import Path
from collections import Counter,defaultdict
import sys,runpy,json,difflib,re
J=Path(__file__).resolve().parent
T=runpy.run_path(str(J/'trials-Codex.py'))
A=T['B']
E=T['E']
N=runpy.run_path(str(A/'inventory-Codex.py'))
def reach(g,starts,reverse=False):
    edges=defaultdict(set)
    for a,b,*_ in g['edges']:
        if reverse:a,b=b,a
        edges[a].add(b)
    todo=list(starts)
    paths={k:[k]for k in starts}
    for v in todo:
        for x in sorted(edges[v]):
            if x not in paths:
                paths[x]=paths[v]+[x]
                todo.append(x)
    return paths
def read(n,p=A):return E['raw'](p/(n+'-Codex.json.xz'))
def facts(g):
    incoming=defaultdict(set);outgoing=defaultdict(set)
    for a,b,*_ in g['edges']:incoming[b].add(a);outgoing[a].add(b)
    order=reach(g,['agent_main','Loom.run','Ending.finish','Ending.bare_finish'])
    sink=reach(g,['Runtime.act','_EnvLane.call','_ModelLane.send','Ending.purchase_hold','Loom.end_episode','Interview.note_reply'],True)
    fields={}
    for name,sites in g['fields'].items():
        users=sorted({n for n,_,_,_ in sites})
        fields[name]=dict(sites=sites,functions={n:dict(callers=sorted(incoming[n]),callees=sorted(outgoing[n]),
                 entry=order.get(n),to_decision=sink[n][::-1]if n in sink else None,**g['functions'][n])for n in users})
    return fields
def expand(path):
    s=path.read_text()
    g=N['A']['index'](s)
    N['L']['G'].update(read=lambda:g,T=dict(base=s))
    flow=N['L']['build']()
    return g,flow,N['idx'](g,flow,s)
def run(q,out):
    base=T['F']/'agent_v119.py'
    old=read('graph')
    assert old['source']==T['I']['PIN']==E['sha'](base.read_bytes()) and not old['unresolved']
    flow=read('flow')
    frozen=read('inventory')['trial']
    assert json.loads(E['pack'](N['idx'](old,flow,base.read_text())))==frozen
    new,trial,idx=expand(q/'arms/selected.py')
    assert old['mro']==new['mro']and set(new['fields'])==set(old['fields'])and not new['unresolved']
    assert set(flow)==set(old['code'])and set(trial)==set(new['code'])
    assert E['sha'](N['G']['pack'](new))==json.loads((out/'bindings-Codex.json').read_text())['graph']
    groups={}
    for tag,g in [('v119',old),('proposal',new)]:
        use=facts(g)
        groups[tag]=use
    rows=['field\twriters\treaders\tfeatures\tcallsites\tfunctions_without_static_entry\tfunctions_without_static_path_to_sink']
    for key,u in sorted(groups['v119'].items()):
        v=u['functions']
        def listing(names):return ', '.join(sorted(set(names)))or'-'
        rows.append('\t'.join([key,listing(n for n,_,_,act in u['sites'] if 'read'not in act and act!='test'),listing(n for n,_,_,act in u['sites'] if 'read'in act or act=='test'),
               listing(x['feature'] for x in v.values()),str(len(u['sites'])),listing(n for n,x in v.items()if x['entry']is None),
               listing(n for n,x in v.items()if x['to_decision']is None)]))
    (out/'exposure-Codex.tsv').write_text('\n'.join(rows)+'\n')
    before=base.read_text().splitlines()
    after=(q/'arms/selected.py').read_text().splitlines()
    lines={}
    for op,i,j,p,t in difflib.SequenceMatcher(None,before,after,autojunk=False).get_opcodes():
        for l in range(i,j):lines[l+1]=p+1+min(l-i,t-p-1)
    def moved(fn):return re.sub(r'@(\d+)',lambda m:'@'+str(lines[int(m[1])]),fn)
    changes={}
    for field in old['fields']:
        def locations(g):return Counter(((moved(k)if g is old else k),mode) for k,l,c,mode in g['fields'][field])
        a,b=locations(old),locations(new)
        if a!=b:changes[field]=dict(added=list((b-a).elements()),removed=list((a-b).elements()))
    summary=dict(base=N['G']['metrics'](old),proposal=N['G']['metrics'](new),before=N['L']['summary'](flow),after=N['L']['summary'](trial),
                 changes=changes,counts=idx['counts'])
    E['save'](out,'dependencies',dict(fields=groups,index=idx,graph=new,flow=trial,lines=lines),summary)
    print(summary['proposal']['name_slots'],summary['after']['counts']['loads'],sorted(changes))
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
