"""Coalesce adjacent terminal guards while preserving evaluation order and exact AST shape on expansion."""
from collections import Counter
import ast, dis, json, sys, types
from pathlib import Path
from hashlib import sha256

PIN = "0a2813d4f4967f5ee85071af0353de5f6c1bc0c7d23c7b56783772a17565c940"
EXCLUDE = {"think","context","call","compare_gap","gap_state","allowed","offer_choices","finish","total_agrees","title_value","proven_basket","pages_foreseen"}
def key(a):
    if (isinstance(a,ast.If) and not a.orelse and len(a.body)==1 and
        isinstance(a.body[0],(ast.Return,ast.Continue,ast.Break)) and
        a.lineno+1==a.body[0].lineno and a.end_lineno==a.lineno+1):
        return ast.dump(a.body[0])

def reserve(source, exclude=EXCLUDE):
    tree=ast.parse(source)
    raw=source.splitlines(keepends=True)
    names={}
    for n in ast.walk(tree):
        if isinstance(n,ast.FunctionDef):
            for i in range(n.lineno,n.end_lineno+1):
                names[i]=n.name
    changes=[]
    for parent in ast.walk(tree):
        for field,kids in ast.iter_fields(parent):
            if not isinstance(kids,list): continue
            idx=0
            while idx<len(kids):
                first=kids[idx]
                idx+=1
                token=key(first)
                if token is None or names[first.lineno] in exclude:continue
                batch=[first]
                while idx<len(kids) and key(kids[idx])==token and batch[-1].end_lineno+1==kids[idx].lineno:
                    batch.append(kids[idx]);idx+=1
                if len(batch)<2:continue
                begin,end=first.lineno-1,batch[-1].end_lineno
                indent=" "*first.col_offset
                guards=[]
                for b in batch:
                    header=raw[b.lineno-1]
                    assert header.startswith(indent+"if ") and header.endswith(":\n")
                    expr=header[len(indent)+3:-2]
                    if isinstance(b.test,(ast.BoolOp,ast.IfExp,ast.NamedExpr,ast.Lambda)):
                        expr="("+expr+")"
                    guards.append(expr)
                header=indent+"if "+" or ".join(guards)+":\n"
                if len(header)>165:
                    header=indent+"if ("+("\n"+indent+"    or ").join(guards)+"):\n"
                result=header+raw[end-1]
                before="".join(raw[begin:end])
                if len(result)>=len(before):continue
                new=ast.parse(result[len(indent):]).body[0]
                assert isinstance(new.test,ast.BoolOp) and isinstance(new.test.op,ast.Or)
                assert [ast.dump(b.test) for b in batch]==list(map(ast.dump,new.test.values))
                assert key(batch[-1])==ast.dump(new.body[0])
                changes.append((begin,end,before,result,names[first.lineno],batch))
    lines=raw.copy()
    for begin,end,before,result,_,_ in sorted(changes,reverse=True):
        assert "".join(lines[begin:end])==before
        lines[begin:end]=[result]
    candidate="".join(lines)
    expanded=ast.parse(candidate)
    out={}
    rows=[]
    shift=0
    restored=candidate.splitlines(keepends=True)
    for begin,end,before,result,name,batch in sorted(changes):
        start=begin+shift
        count=result.count("\n")
        out[start+1]=batch
        shift+=count-(end-begin)
        assert "".join(restored[start:start+count])==result
        rows.append(dict(caller=name,line=begin+1,new_line=start+1,guards=len(batch),saved=len(before.encode())-len(result.encode())))
    for row,(_,_,before,result,_,_) in reversed(list(zip(rows,sorted(changes),strict=True))):
        start=row["new_line"]-1
        restored[start:start+result.count("\n")]=[before]
    assert "".join(restored)==source
    class Inverse(ast.NodeTransformer):
        def visit_If(self,node):
            if node.lineno not in out:return self.generic_visit(node)
            batch=out.pop(node.lineno)
            assert not node.orelse and isinstance(node.test,ast.BoolOp) and isinstance(node.test.op,ast.Or)
            return [ast.If(test=test,body=node.body,orelse=[]) for test in node.test.values]
    assert ast.dump(Inverse().visit(expanded))==ast.dump(tree) and not out
    assert len(source.encode())-len(candidate.encode())==sum(x["saved"] for x in rows)
    return candidate,rows

def code_tree(s):
    def collect(c):
        yield c
        for const in c.co_consts:
            if isinstance(const,types.CodeType): yield from collect(const)
    return list(collect(compile(s,"<agent>","exec")))

def audit(a,b):
    ca,cb=code_tree(a),code_tree(b)
    diffs=[]
    for x,y in zip(ca,cb,strict=True):
        assert x.co_qualname==y.co_qualname
        for attr in ("co_argcount","co_posonlyargcount","co_kwonlyargcount","co_stacksize","co_nlocals",
                     "co_flags","co_varnames","co_freevars","co_cellvars"):
            assert getattr(x,attr)==getattr(y,attr),(x.co_qualname,attr)
        if x.co_code==y.co_code: continue
        def hist(z):
            def op(i):
                if i.opname in ("POP_JUMP_IF_TRUE","POP_JUMP_IF_FALSE"):return "POP_JUMP_IF_BOOL"
                if i.opname in ("POP_JUMP_IF_NONE","POP_JUMP_IF_NOT_NONE"):return "POP_JUMP_IF_NONE_OR_OTHER"
                return i.opname
            return Counter(map(op,dis.get_instructions(z)))
        ha,hb=hist(x),hist(y)
        diffs.append(dict(name=x.co_qualname,change=len(y.co_code)-len(x.co_code),added=dict(hb-ha),removed=dict(ha-hb)))
    return diffs

if __name__=="__main__":
    path=Path(sys.argv[1])
    s=path.read_text()
    assert sha256(s.encode()).hexdigest()==PIN
    changed,rows=reserve(s)
    diffs=audit(s,changed)
    Path(sys.argv[2]).write_text(changed)
    print(json.dumps(dict(control=PIN,built=sha256(changed.encode()).hexdigest(),saved=len(s.encode())-len(changed.encode()),
          size=len(changed.encode()),sites=rows,diffs=diffs),indent=2))
