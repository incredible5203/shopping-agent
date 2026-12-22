"""Reconcile each compiled name across the method boundary. Preserve origins, field paths and computed keys."""
from pathlib import Path
from collections import Counter,defaultdict
import re,sys,ast,runpy,json,difflib
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
B=J.parent/'v120-build'
D=runpy.run_path(str(J.parent/'v120-plan/dependencies-Codex.py'))
R=runpy.run_path(str(J.parent/'v121-plan/replay-Codex.py'))
E=D['E']
C=runpy.run_path(str(J.parent/'v111-build/reconcile-Codex.py'))
def scopes(g):
    d=defaultdict(list)
    for k in g['code']:
        root=k.split('@')[0]
        if root.startswith('Interview.apply_instruction.'):root=root.replace('Interview.apply_instruction.','Interview.note_reply.')
        d[root].append(k)
    def order(k):
        line=int(k.split('@')[1].rstrip('+'))
        section=0
        if k.startswith('Interview.apply_instruction.'):section=1
        elif k.startswith('Interview.note_reply.')and line>8042:section=2
        return section,line,k.count('+')
    for v in d.values():v.sort(key=order)
    return d
def main(q,out,arm):
    base=(B.parents[1]/'agent_v120.py').read_text()
    path=q/'arms'/(arm+'.py')
    source=path.read_text()
    old=R['raw'](B/'graph-Codex.json.xz')
    current=R['raw'](B/'flow-Codex.json.xz')
    assert old['source']==E['sha'](base.encode())
    new,flow,idx=D['expand'](path)
    assert new['source']==json.loads((q/'meta.json').read_text())[arm]['sha256']
    assert old['mro']==new['mro']and not new['unresolved']
    assert new['fields'].keys()-old['fields'].keys()=={'Loom.restart','Loom.renewed'}
    assert not old['fields'].keys()-new['fields'].keys()
    left,right=scopes(old),scopes(new)
    helper='Interview.apply_instruction'
    assert set(right)-set(left)=={helper} and not set(left)-set(right)
    origin={};mapped=set();count=Counter();outside=set()
    a=base.splitlines();b=source.splitlines()
    mapping={}
    for op,i,j,p,t in difflib.SequenceMatcher(None,[l.lstrip()for l in a],[l.lstrip()for l in b],autojunk=False).get_opcodes():
        if op=='equal':mapping.update((n+1,p+1+n-i)for n in range(i,j))
    for root,xs in left.items():
        for x,y in zip(xs,right[root],strict=True):
            for name,sites in old['code'][x]['names'].items():
                choices=[y]+(right[helper]if root=='Interview.note_reply'else[])
                targets=[k for k in choices if name in new['code'][k]['names']]
                assert targets,(x,name)
                flags=C['flags'](old['code'][x],name)
                flags2=[C['flags'](new['code'][k],name)for k in targets]
                same=(len(targets)==1 and flags==flags2[0] and x.split('@')[0]==targets[0].split('@')[0]
                      and [[mapping.get(l),col,op]for l,col,op in sites]==new['code'][targets[0]]['names'][name])
                label='unchanged'if same else'shared'if len(targets)>1 else'moved'if helper in targets[0]else'changed'
                if not same:outside.add(root.split('.<locals>')[0])
                count[label]+=1
                origin.setdefault(x,{})[name]=[label,flags,targets,flags2]
                mapped.update((k,name)for k in targets)
    added=[(k,n)for k,v in new['code'].items()for n in v['names']if(k,n)not in mapped]
    assert sum(count.values())==20063 and len(mapped)+len(added)==sum(len(c['names'])for c in new['code'].values())
    assert outside<={'Interview.note_reply','CartGate.refusal_stands','Interview','<module>','Interview.interview','Follow.note_self','Follow.same_pointer','Loom.call_reply','CartLines.note_cart'},outside
    baseidx=D['N']['idx'](old,current,base)
    assert json.loads(E['pack'](baseidx))==R['prior']('dependencies')['index']
    data=dict(mapped=origin,added=added,line_map=mapping,flow=flow,index=idx,graph=new,
              before=D['facts'](old),after=D['facts'](new))
    report=dict(control=D['N']['G']['metrics'](old),program=D['N']['G']['metrics'](new),
                stats=count,added=added,edited=sorted(outside),loads=D['N']['L']['summary'](flow)['counts'])
    E['save'](out,'map',data,report)
    print(count,added,sorted(outside),flush=True)
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])
