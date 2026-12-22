"""Reconcile three shared literal definitions and every compiled use with the original token."""
from pathlib import Path
from collections import Counter
import ast,io,runpy,sys,tokenize,json,lzma
K=Path(__file__).resolve().relative_to(Path.cwd()).parent
T=runpy.run_path(str(K/'trials-Codex.py'))
def build():
    source=(T['F']/'agent_v116.py').read_text()
    shared=T['shared']
    names={v:k for k,v in shared.items()}
    old={}
    for t in tokenize.generate_tokens(io.StringIO(source).readline):
        if t.type!=tokenize.STRING or t.string[:1]!="'"or t.start[0]!=t.end[0]:continue
        value=ast.literal_eval(t.string)
        if value in names:old.setdefault((t.start[0],names[value]),[]).append(t.start[1])
    raw=json.loads(lzma.open(K/'final/bindings-Codex.json.xz').read())
    rows=[]
    for arm in ('factor','selected'):
        sites=raw[arm]['new']
        seen=Counter()
        for owner,entries in sites.items():
            for name,ops in entries.items():
                if name not in shared:
                    assert name in ("reported","recent")
                    continue
                for line,col,op in sorted(ops):
                    if op=='STORE_NAME':
                        assert owner=='<module>@1'and line==22+list(shared).index(name)
                        rows.append([arm,owner,name,op,line,col,'-','-',repr(shared[name])])
                        continue
                    assert op=='LOAD_GLOBAL'
                    orig=line-3-int(arm=="selected"and line>8027)-int(arm=="selected"and line>8038)
                    key=orig,name
                    before=old[key][seen[key]]
                    seen[key]+=1
                    rows.append([arm,owner,name,op,line,col,orig,before,repr(shared[name])])
        assert seen=={k:len(v)for k,v in old.items()}
    return 'trial\tscope\tname\toperation\tline\tbyte_offset\tv116_line\tv116_character\tconstant\n'+''.join('\t'.join(map(str,r))+'\n' for r in rows)
if __name__=='__main__':
    text=build()
    p=K/'literal-sites-Codex.tsv'
    if '--write'in sys.argv:p.write_text(text)
    assert p.read_text()==text
    print(Counter(r.split('\t')[2]for r in text.splitlines()if r.startswith('selected\t')and 'LOAD_GLOBAL'in r))
