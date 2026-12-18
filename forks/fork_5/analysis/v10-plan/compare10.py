"""In-memory delta against the pinned v9 peer inventory. A later build needs a live audit."""
import ast,json,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import trial10 as t
from trial10 import obs as o,FINAL
sys.path[:0]=[str(o.HERE.parent/'v1'),str(o.ROOT/'forks/fork_1')]
import audit,build_fork as b

def compare():
    o.pin()
    b.use_line('fork_5')
    code=t.trial(FINAL)
    data=code.encode()
    tree=ast.parse(code)
    assert len(data)<900000 and not b.security(tree)+b.dunder_strings(tree)+b.identities(code)+b.explanatory_text(code)
    assert not b.new_identity(tree)[0]
    def methods(src):
        funcs,_,_=audit.reachable(ast.parse(src))
        return {k:o.sha(ast.dump(f).encode()) for k,f in funcs.items()}
    old,new=methods(o.SOURCE),methods(data)
    delta=sorted(k for k in new if old.get(k)!=new[k])
    mine=audit.fingerprints(data)
    base=audit.fingerprints((o.FORK/'agent_v0.py').read_bytes())
    assert old.keys()<=new.keys() and set(mine['called'])==new.keys()
    fresh=set(mine['functions'])-set(base['functions'])
    paragraphs=set(mine['paragraphs'])-set(base['paragraphs'])
    key=o.sha(Path(audit.__file__).read_bytes()+Path(audit.cs.__file__).read_bytes()+Path(sys.modules['source_similarity'].__file__).read_bytes())
    cache=Path(tempfile.gettempdir())/('cart-comparisons-'+key[:18])
    peers=o.read('../v9/audit.json')
    assert peers['sha256']==o.SHA
    needed={r['sha256'] for r in peers['comparisons']}
    if any(not (cache/h).exists() for h in needed):
        for label,raw in audit.files():
            h=o.sha(raw)
            if h in needed and not (cache/h).exists():
                audit.make_entry((cache/h,raw))
    collisions={}
    for h in sorted(needed):
        row=json.loads((cache/h).read_bytes())
        shared=sorted(fresh.intersection(row['functions']))
        prompts=sorted(paragraphs.intersection(row['paragraphs']))
        if shared or prompts:collisions[h]=dict(functions=shared,paragraphs=prompts)
    assert not collisions,collisions
    return dict(control=o.pin(),trial=FINAL,bytes=len(data),sha256=o.sha(data),changed=delta,reachable=len(mine['called']),
                peers=len(needed),inventory=o.sha(o.encode(sorted(needed)).encode()),new_matches=collisions)

if __name__=='__main__':
    assert __debug__
    print(o.encode(compare()),end='')
