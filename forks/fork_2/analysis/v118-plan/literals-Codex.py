"""Reconcile six shared literal definitions and every compiled use with the original token."""
from pathlib import Path
from collections import Counter
import ast,io,runpy,sys,tokenize,json,lzma
K=Path(__file__).resolve().relative_to(Path.cwd()).parent
T=runpy.run_path(str(K/'trials-Codex.py'))
def build():
    source=(T['F']/'agent_v117.py').read_text()
    shared=T['shared']
    names={v:k for k,v in shared.items()}
    old={}
    for t in tokenize.generate_tokens(io.StringIO(source).readline):
        if t.type!=tokenize.STRING or t.string[:1]!="'"or t.start[0]!=t.end[0]:continue
        value=ast.literal_eval(t.string)
        if value in names:old.setdefault((t.start[0],names[value]),[]).append(t.start[1])
    raw=json.loads(lzma.open(K/'final/bindings-Codex.json.xz').read())
    # CPython emits the two BODY loads at both the entry and the back edge of this loop.
    assert len(old[1657,'BODY'])==2 and source.splitlines()[1656].lstrip().startswith('while last>0')
    old[1657,'BODY']*=2
    rows=[]
    for arm in ('compact','selected'):
        rec=raw[arm]
        sites=rec['new']
        def expand(expr):
            import re
            return re.sub(r'\b('+'|'.join(shared)+r')\b',lambda m:repr(shared[m[0]]),expr)
        assert Counter((line,op,expand(expr))for line,op,expr in rec['added_indirect'])==Counter(map(tuple,rec['removed_indirect']))
        seen=Counter()
        for owner,entries in sites.items():
            for name,ops in entries.items():
                if name not in shared:
                    assert name in ("_u","_n","_f","_ga","ORDER_HEAD","_i")
                    continue
                for line,col,op in sorted(ops):
                    if op=='STORE_NAME':
                        assert owner=='<module>@1'and line==22+list(shared).index(name)
                        rows.append([arm,owner,name,op,line,col,'-','-',repr(shared[name])])
                        continue
                    assert op=='LOAD_GLOBAL'or (owner,name,line,op)==('<module>@1','CHEAP',259,'LOAD_NAME')
                    orig=line-6
                    key=orig,name
                    before=old[key][seen[key]]
                    seen[key]+=1
                    rows.append([arm,owner,name,op,line,col,orig,before,repr(shared[name])])
        assert seen=={k:len(v)for k,v in old.items()}
    return 'trial\tscope\tname\toperation\tline\tbyte_offset\tv117_line\tv117_character\tconstant\n'+''.join('\t'.join(map(str,r))+'\n' for r in rows)
if __name__=='__main__':
    text=build()
    p=K/'literal-sites-Codex.tsv'
    if '--write'in sys.argv:p.write_text(text)
    assert p.read_text()==text
    print(Counter(r.split('\t')[2]for r in text.splitlines()if r.startswith('selected\t')and 'LOAD_'in r))
