"""Cross-check each original bytecode path against the coalesced guard version on Python 3.12."""
import dis,runpy,types,sys,json
from pathlib import Path
from collections import Counter
G=runpy.run_path(str(Path(__file__).with_name("guards-Codex.py")))
def compare(a,b):
    def operation(i):
        if i.opname in ('POP_JUMP_IF_TRUE','POP_JUMP_IF_FALSE'):return 'truth'
        if i.opname in ('POP_JUMP_IF_NONE','POP_JUMP_IF_NOT_NONE'):return 'none'
        if i.opcode in dis.hasjabs or i.opcode in dis.hasjrel:return i.opname
        if i.opcode in dis.hasconst:
            val=i.argval
            return (i.opname,type(val).__name__, val.co_qualname if isinstance(val,types.CodeType) else val)
        if i.opcode in dis.hasname:
            return (i.opname,i.argval,i.argrepr)
        return i.opname,i.arg
    def graph(c):
        inst=list(dis.get_instructions(c))
        upcoming={i.offset:j.offset for i,j in zip(inst,inst[1:])}
        nodes={i.offset:i for i in inst}
        def go(k):
            count=0
            extras=[]
            while nodes[k].opname in ('EXTENDED_ARG','NOP','JUMP_FORWARD','JUMP_BACKWARD'):
                count+=1
                extras.append(nodes[k].opname)
                k=nodes[k].argval if nodes[k].opname.startswith('JUMP') else upcoming[k]
                assert count<12
            i=nodes[k]
            if i.opname in ('RETURN_CONST','RETURN_VALUE','RAISE_VARARGS','RERAISE'):edges=[]
            elif i.opcode in dis.hasjrel or i.opcode in dis.hasjabs:
                edges=[i.argval,upcoming[k]]
                if i.opname in ('POP_JUMP_IF_FALSE','POP_JUMP_IF_NOT_NONE'): edges.reverse()
            else:edges=[upcoming[k]]
            for entry in dis.Bytecode(c).exception_entries:
                if entry.start<=k<entry.end:
                    edges.append(entry.target)
            return operation(i),edges,extras
        return go
    left,right=graph(a),graph(b)
    todo,visited=[(0,0)],set()
    extra=[]
    while todo:
        pair=todo.pop()
        if pair in visited:continue
        visited.add(pair)
        l,r=pair
        p,x,m=left(l)
        q,y,n=right(r)
        if p!=q or len(x)!=len(y):return dict(error=(l,r,str(p),str(q),len(x),len(y)))
        if len(n)>len(m):extra.append((l,r,m,n))
        todo.extend(zip(x,y,strict=True))
    return dict(pairs=len(visited),extra=extra)
def main(s,t):
    result={}
    for x,y in zip(G['code_tree'](s),G['code_tree'](t),strict=True):
        assert x.co_qualname==y.co_qualname
        if x.co_code!=y.co_code:result[x.co_qualname]=compare(x,y)
    return result
if __name__=='__main__':
    data=main(*[Path(p).read_text() for p in sys.argv[1:3]])
    print(json.dumps(data,indent=2))
