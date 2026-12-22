"""Reconcile each disposable arm with all compiled v111 definitions and uses. Also index the selected source."""
from pathlib import Path
import runpy,lzma,json,difflib,re,sys,ast
from collections import Counter
K=Path(__file__).resolve().parent
B=K.parent/'v111-build'
J=K.parent/'v94-dependencies'
R=runpy.run_path(str(B/'reconcile-Codex.py'))
G=runpy.run_path(str(J/'graph-Codex.py'))
T=runpy.run_path(str(K/'trials-Codex.py'))
sha=T['sha']
def main(q,out):
    old=R['load'](B)
    base=(B.parents[1]/'agent_v111.py').read_text()
    assert old['source']==sha(base.encode())==T['PIN']
    meta=json.loads((q/'meta.json').read_bytes())
    all_rows={};summary={}
    sites=sorted(R['sites'](ast.parse(base)))
    for arm in ('compact','parse','scale','metric','cache','paired','edit','together','fresh','block','selected'):
        s=(q/f'arms/{arm}.py').read_text()
        assert sha(s.encode())==meta[arm]['sha256']
        lines=base.splitlines();other=s.splitlines()
        mapping={};hunks=[]
        for op,i,j,p,t in difflib.SequenceMatcher(None,lines,other,autojunk=False).get_opcodes():
            if op!='equal':hunks.append([i+1,j,p+1,t])
            for n in range(i,j):mapping[n+1]=p+1+min(n-i,t-p-1)
        if arm=='selected':
            g=runpy.run_path(str(K.parent/'v98-plan/aliases-Codex.py'))['index'](s)
            assert g['mro']==old['mro'] and g['fields'].keys()==old['fields'].keys()
            assert not g['unresolved']
            raw=G['pack'](g)
            (out/'graph-Codex.json.xz').write_bytes(lzma.compress(raw,preset=3))
            (out/'graph-Codex.json').write_text(json.dumps(dict(G['metrics'](g),sha256=sha(raw)),indent=1,sort_keys=True)+'\n')
            code=g['code']
        else:code=G['bytecode'](s)
        changed={};new={};removed_names={};checked=set();counts=Counter()
        for key,row in old['code'].items():
            dest=re.sub(r'@(\d+)',lambda m:'@'+str(mapping[int(m[1])]),key)
            for name,b in row['names'].items():
                assert (dest,name)not in checked
                if name not in code[dest]['names']:
                    assert arm in ('cache','paired','together') and name=='_n'and key.split('@')[0] in ('Follow.record_words','Follow.unit_sizes'),(arm,dest,name)
                    removed_names[key]=[name,b]
                    counts['removed']+=1
                    continue
                checked.add((dest,name))
                c=code[dest]['names'][name]
                assert R['flags'](row,name)==R['flags'](code[dest],name)
                if [[mapping[l],col,op]for l,col,op in b]!=c:
                    changed.setdefault(dest,{})[name]=c
                    counts['changed']+=1
                else:counts['matched']+=1
                counts['existing_uses']+=len(c)
        for key,row in code.items():
            for name,c in row['names'].items():
                if (key,name) not in checked:
                    new.setdefault(key,{})[name]=c
                    counts['added']+=1
                    counts['new_uses']+=len(c)
        assert counts['matched']+counts['changed']+counts['removed']==19168
        now=sorted(R['sites'](ast.parse(s)))
        a=Counter((mapping[l],op,v)for l,col,op,v in sites)
        b=Counter((l,op,v)for l,col,op,v in now)
        removed=list((a-b).elements())
        added=list((b-a).elements())
        assert all(any(start<=l<=end for _,_,start,end in hunks)for l,*_ in removed+added)
        all_rows[arm]=dict(hunks=hunks,changed=changed,new=new,removed=removed_names,removed_indirect=removed,added_indirect=added)
        summary[arm]=dict(counts,indirect_added=len(added),indirect_removed=len(removed),unmatched=0,
                          changed_scopes=sorted(changed),introduced={k:sorted(v)for k,v in new.items()})
        print(arm,counts,flush=True)
    b=lzma.compress(json.dumps(all_rows,sort_keys=True,separators=(',',':')).encode(),preset=3)
    (out/'bindings-Codex.json.xz').write_bytes(b)
    (out/'bindings-Codex.json').write_text(json.dumps(dict(programs=meta,archive=sha(b),summary=summary),sort_keys=True,indent=1)+'\n')
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
