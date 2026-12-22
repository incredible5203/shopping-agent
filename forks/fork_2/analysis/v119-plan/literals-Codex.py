"""Reconcile thirteen shared literal definitions and every compiled use with the original token."""
from pathlib import Path
from collections import Counter
import ast,io,runpy,sys,tokenize,json,lzma
K=Path(__file__).resolve().relative_to(Path.cwd()).parent
T=runpy.run_path(str(K/'trials-Codex.py'))
def build():
    source=(T['F']/'agent_v118.py').read_text()
    shared=T['shared']
    names={v:k for k,v in shared.items()}
    old={}
    for t in tokenize.generate_tokens(io.StringIO(source).readline):
        if t.type!=tokenize.STRING or t.string[:1]!="'"or t.start[0]!=t.end[0]:continue
        value=ast.literal_eval(t.string)
        if value in names:old.setdefault((t.start[0],names[value]),[]).append(t.start[1])
    raw=json.loads(lzma.open(K/'final/bindings-Codex.json.xz').read())
    rows=[]
    for arm in ('compact','selected'):
        rec=raw[arm]
        sites=rec['new']
        # Expanding a key inside an f-string can change the quote style selected by ast.unparse.
        class Restore(ast.NodeTransformer):
            def visit_Name(self,n):
                return ast.Constant(shared[n.id])if n.id in shared else n
        def expression(expr):return ast.dump(Restore().visit(ast.parse(expr,mode='eval')))
        assert Counter((line,op,expression(expr))for line,op,expr in rec['added_indirect'])==Counter(
            (line,op,expression(expr))for line,op,expr in rec['removed_indirect'])
        seen=Counter()
        for owner,entries in sites.items():
            for name,ops in entries.items():
                assert name in shared
                for line,col,op in sorted(ops):
                    if op=='STORE_NAME':
                        assert owner=='<module>@1'and line==22+list(shared).index(name)
                        rows.append([arm,owner,name,op,line,col,'-','-',repr(shared[name])])
                        continue
                    assert op in ('LOAD_GLOBAL','LOAD_NAME')
                    orig=line-13-int(arm=='selected'and line>8268)
                    key=orig,name
                    assert key in old and seen[key]<len(old[key]),(key,seen[key],owner)
                    before=old[key][seen[key]]
                    seen[key]+=1
                    rows.append([arm,owner,name,op,line,col,orig,before,repr(shared[name])])
        assert seen=={k:len(v)for k,v in old.items()}
    return 'trial\tscope\tname\toperation\tline\tbyte_offset\tv118_line\tv118_character\tconstant\n'+''.join('\t'.join(map(str,r))+'\n' for r in rows)
if __name__=='__main__':
    text=build()
    p=K/'literal-sites-Codex.tsv'
    if '--write'in sys.argv:p.write_text(text)
    assert p.read_text()==text
    print(Counter(r.split('\t')[2]for r in text.splitlines()if r.startswith('selected\t')and 'LOAD_'in r))
