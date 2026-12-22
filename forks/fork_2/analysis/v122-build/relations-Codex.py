"""Match every old compiled binding to the new locations, including inlined comprehension targets."""
from pathlib import Path
from collections import Counter
import runpy,sys,difflib,json
K=Path(__file__).resolve().parent
J=K.parent/'v121-build'
M=runpy.run_path(str(J/'map-Codex.py'))
T=runpy.run_path(str(K.parent/'v122-plan/trials-Codex.py'))
D,C,E=M['D'],M['C'],M['E']
helpers=['Request.live_set','Item.active','CatalogRows.seen_ids','CatalogRows.stored_rows','Runtime.clean_request']
def main(q,out,arm):
    path=q/'arms'/(arm+'.py')
    meta=json.loads((q/'meta.json').read_text())
    a=(q/'arms/base.py').read_text()
    source=a.splitlines()
    b=path.read_text()
    assert E['sha'](a.encode())==T['PIN'] and E['sha'](b.encode())==meta[arm]['sha256']
    old=E['raw'](J/'graph-Codex.json.xz')
    assert old['source']==T['PIN'] and not old['unresolved']
    new,flow,idx=D['expand'](path)
    assert new['source']==meta[arm]['sha256'] and old['mro']==new['mro'] and not new['unresolved']
    assert old['fields'].keys()==new['fields'].keys()
    left,right=map(M['scopes'],(old,new))
    for group in (left,right):
        for entries in group.values():entries.sort(key=lambda t:(int(t.split('@')[1].rstrip('+')),t.count('+')))
    assert not left.keys()-right.keys()
    added_scopes=right.keys()-left.keys()
    assert all(n in helpers+['Ending.default_end'] or n.startswith('Runtime.act.')for n in added_scopes)
    lines={}
    for op,i,j,p,t in difflib.SequenceMatcher(None,a.splitlines(),b.splitlines(),autojunk=False).get_opcodes():
        if op=='equal':lines.update((n+1,p+1+n-i)for n in range(i,j))
    counts=Counter()
    mapping={};covered=set();edited=set()
    for root,xs in left.items():
        for x,y in zip(xs,right[root],strict=True):
            for name,sites in old['code'][x]['names'].items():
                targets=[y]if name in new['code'][y]['names']else[]
                locations={l for l,c,op in sites}
                for helper,(_,_,oldtext,_,_) in zip(helpers,T['rules'],strict=True):
                    if helper not in added_scopes:continue
                    target=right[helper][0]
                    if name in new['code'][target]['names']and any(oldtext in source[l-1]for l in locations if l not in lines):
                        targets.append(target)
                if root.endswith('.opening_queries')and 'stated,wanted=self.stated_wanted(item,True)'in b:
                    moved=next(v[0]for k,v in right.items()if k.endswith('.stated_wanted'))
                    if name in new['code'][moved]['names']and any(6773<=l<=6775 for l in locations):targets.append(moved)
                if 'Ending.default_end'in right and any('self.is_refuse(self.role(END),self.brief.get(NO_ARGS)or{})'in source[l-1]for l in locations):
                    moved=right['Ending.default_end'][0]
                    if name in new['code'][moved]['names']:targets.append(moved)
                assert targets,(root,name,sites)
                before=C['flags'](old['code'][x],name)
                after=[C['flags'](new['code'][k],name)for k in targets]
                same=targets==[y]and after==[before] and [[lines.get(l),c,op]for l,c,op in sites]==new['code'][y]['names'][name]
                kind='unchanged'if same else'moved'if y not in targets else'shared'if len(targets)>1 else'changed'
                if not same:edited.add(root)
                counts[kind]+=1
                mapping.setdefault(x,{})[name]=[kind,before,targets,after]
                covered.update((k,name)for k in targets)
    added=[(k,n)for k,v in new['code'].items()for n in v['names']if(k,n)not in covered]
    assert sum(counts.values())==20128 and len(covered)+len(added)==sum(len(c['names'])for c in new['code'].values())
    payload=dict(origin=mapping,added=added,source_lines=lines,flow=flow,index=idx,graph=new,fields=D['facts'](new))
    E['save'](out,'relations-'+arm,payload,dict(program=meta[arm],graph=D['N']['G']['metrics'](new),
          mapped=counts,added=added,added_scopes=sorted(added_scopes),edited=sorted(edited)))
    print(arm,counts,added,flush=True)
if __name__=='__main__':
    for arm in sys.argv[3:]:main(Path(sys.argv[1]),Path(sys.argv[2]),arm)
