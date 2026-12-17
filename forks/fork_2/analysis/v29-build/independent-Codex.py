"""Independent structural delta and distribution check. No build transformations imported."""
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
from types import CodeType
import ast
import copy
import difflib
import json
import sys

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
BASE='47e93caf68b77011cdc2f0a736e63f5ebb07dca6e68defc6faa9520a70796b08'
FINAL='d0192b6c6b9622d72aafd0a59ec37557434fbe76ed3d5c5b7559d954cbcb4014'
TARGET={'Runtime.act','Interview.note_reply','Ending.refresh_checkout'}
H=lambda b:sha256(b).hexdigest()
finger=lambda obj:H(repr(obj).encode())
dump=lambda n:ast.dump(n,include_attributes=False)
defs=(ast.FunctionDef,ast.AsyncFunctionDef)


def index(tree):
    signatures=[]
    functions={}
    seen=defaultdict(list)
    for cls in [tree]+[item for item in tree.body if isinstance(item,ast.ClassDef)]:
        prefix='' if cls is tree else cls.name+'.'
        if cls is not tree:
            signatures.append((prefix,tuple(dump(n) for n in cls.bases+cls.keywords+cls.decorator_list)))
        for fn in cls.body:
            if not isinstance(fn,defs):continue
            key=prefix+fn.name
            assert key not in functions
            functions[key]=fn
            signatures.append((key,dump(fn.args),tuple(dump(n) for n in fn.decorator_list),dump(fn.returns) if fn.returns else None))
            for call in ast.walk(fn):
                if isinstance(call,ast.Call) and isinstance(call.func,ast.Attribute) and call.func.attr in ('note_reply','refresh_checkout','act'):
                    seen[call.func.attr].append((key,dump(call)))
    return signatures,functions,dict(seen)


def blocks(raw):
    root=compile(raw,'agent.py','exec',dont_inherit=True,optimize=0)
    counts=Counter()
    codes={}
    def atom(value):
        if isinstance(value,CodeType):return ('unit',value.co_qualname)
        if isinstance(value,tuple):return ('tuple',tuple(map(atom,value)))
        if isinstance(value,frozenset):return ('frozenset',tuple(sorted(map(repr,map(atom,value)))))
        return (type(value).__name__,repr(value))
    def visit(code):
        name=code.co_qualname
        counts[name]+=1
        key=name if counts[name]==1 else name+'#'+str(counts[name])
        const=tuple(atom(v) for v in code.co_consts)
        content=(code.co_name,name,code.co_code,code.co_exceptiontable,code.co_argcount,code.co_posonlyargcount,
                 code.co_kwonlyargcount,code.co_stacksize,code.co_nlocals,code.co_flags,code.co_varnames,
                 code.co_freevars,code.co_cellvars,code.co_names,const)
        codes[key]=finger(content)
        for v in code.co_consts:
            if isinstance(v,CodeType):visit(v)
    visit(root)
    return codes


def structure(base,updated):
    before,after=map(bytes.decode,(base,updated))
    old,new=map(ast.parse,(before,after))
    a,b,c=index(old)
    x,y,z=index(new)
    assert a==x and c==z and b.keys()==y.keys()
    delta={k for k in b if dump(b[k])!=dump(y[k])}
    assert delta==TARGET,delta
    start='        if self.mandate==\'stop\' and name==self.role(\'cart\') and not self.is_refuse(name,args):'
    oldlines,newlines=before.splitlines(keepends=True),after.splitlines(keepends=True)
    ops=[o for o in difflib.SequenceMatcher(None,oldlines,newlines,autojunk=False).get_opcodes() if o[0]!='equal']
    assert [(kind,j-i,r-l) for kind,i,j,l,r in ops]==[('replace',1,1),('insert',0,22),('insert',0,1)],ops
    changes=[]
    for name,(kind,i,j,l,r) in zip(('Runtime.act','Interview.note_reply','Ending.refresh_checkout'),ops,strict=True):
        assert y[name].lineno<=l+1<=r<=y[name].end_lineno
        changes.append(dict(method=name,lines=[l+1,r],bytes=len(''.join(newlines[l:r]).encode())-len(''.join(oldlines[i:j]).encode())))
    assert oldlines[ops[0][1]].rstrip()==start
    assert newlines[ops[0][3]].rstrip()==start.replace("self.mandate=='stop'","(self.mandate=='stop' or getattr(self,'cart_cancelled',False))")
    assert newlines[ops[2][3]].strip()=='if self.left()<=1 and (not self.process or self.msg_used>=self.msg_limit): return'
    assert sum(change['bytes'] for change in changes)==len(updated)-len(base)
    # Verify the exact execution scopes of both insertions, not only their textual locations.
    fresh=y['Interview.note_reply']
    gate,=[node for node in fresh.body if isinstance(node,ast.If) and ast.unparse(node.test)=='not self.reply_failed']
    chunk=[s for s in gate.body if ops[1][3]<s.lineno<=ops[1][4]]
    assert len(chunk)==4 and chunk[0].lineno==ops[1][3]+1 and chunk[-1].end_lineno==ops[1][4]
    first=gate.body.index(chunk[0])
    assert gate.body[first-1].end_lineno==chunk[0].lineno-1 and gate.body[first+4].lineno==chunk[-1].end_lineno+1
    assert 'self.cancelled_order =' in ast.unparse(gate.body[first-1])
    assert ast.unparse(gate.body[first+4].test)=='self.cart_lines'
    added=[node for stmt in chunk for node in ast.walk(stmt)]
    fields={n.attr for n in added if isinstance(n,ast.Attribute) and isinstance(n.ctx,ast.Store)}
    assert fields=={'cart_cancelled','order_dialogue'},fields
    calls=Counter(ast.unparse(n.func) for n in added if isinstance(n,ast.Call))
    assert set(calls)<=set(('isinstance','getattr','answer.get','re.fullmatch','re.escape','text.strip','bool','all','len',
        'words.lower','words.lower().split',"' '.join","' and '.join","' '.join(words.lower().split()).rstrip",
        'i.name.lower','self.request.lower','self.request.lower().split',"' '.join(self.request.lower().split()).rstrip",
        'self.items[0].name.lower')),calls
    assert not any(isinstance(n,(ast.Import,ast.ImportFrom,ast.Raise,ast.Return,ast.Yield,ast.YieldFrom,ast.Global,ast.Nonlocal,ast.Delete)) for n in added)
    reserve=y['Ending.refresh_checkout'].body[0]
    assert isinstance(reserve,ast.If) and reserve.lineno==ops[2][3]+1 and len(reserve.body)==1 and isinstance(reserve.body[0],ast.Return)
    target=next(n for n in y['Runtime.act'].body if n.lineno==ops[0][3]+1)
    assert isinstance(target.test.op,ast.And) and isinstance(target.test.values[0].op,ast.Or)
    def inventory(tree,kind):
        values=[n for n in ast.walk(tree) if isinstance(n,kind)]
        return [dump(n) for n in sorted(values,key=lambda n:(n.lineno,n.col_offset))]
    formats=inventory(old,ast.JoinedStr)
    assert formats==inventory(new,ast.JoinedStr)
    strings=lambda t:Counter(n.value for n in ast.walk(t) if isinstance(n,ast.Constant) and type(n.value)==str)
    prior_strings=strings(old)
    added_strings=strings(new)-prior_strings
    assert not prior_strings-strings(new)
    assert sum(added_strings.values())==sum(isinstance(n,ast.Constant) and type(n.value)==str for n in added)+1
    imports=inventory(old,(ast.Import,ast.ImportFrom))
    assert imports==inventory(new,(ast.Import,ast.ImportFrom))
    code0,code1=blocks(base),blocks(updated)
    changed={k for k,v in code0.items() if code1.get(k)!=v}
    extra=set(code1)-set(code0)
    assert changed==TARGET and not extra and len(code0)==len(code1)==2089,(changed,extra)
    # Undo exactly the verified guard operand and the two statement blocks on the parsed tree.
    target.test.values[0]=target.test.values[0].values[0]
    del gate.body[first:first+4]
    del y['Ending.refresh_checkout'].body[0]
    assert dump(old)==dump(new)
    # Spot hidden changes in prompts and code even if method names and signatures survive.
    broken=copy.deepcopy(new)
    literal=next(n for n in ast.walk(broken) if isinstance(n,ast.Constant) and type(n.value)==str and len(n.value)>500)
    literal.value+=' changed'
    assert dump(broken)!=dump(old) and prior_strings!=strings(broken)
    altered=updated.replace(b'if self.left()<=1 and (not self.process',b'if self.left()<=2 and (not self.process')
    comparison=blocks(altered)
    assert {k for k,v in code1.items() if comparison.get(k)!=v}=={'Ending.refresh_checkout'}
    return dict(control=H(base),source=H(updated),bytes=len(updated),increase=len(updated)-len(base),under_strict_limit=899999-len(updated),
                changes=changes,ast_after_reversal=finger(dump(new)),ast_original=finger(dump(old)),
                declarations=len(a),functions=len(b),signature_hash=finger(a),imports=len(imports),imports_hash=finger(imports),
                formatted_strings=len(formats),format_hash=finger(formats),old_string_occurrences=sum(prior_strings.values()),
                inserted_strings=sum(added_strings.values()),prior_strings_lost=0,
                sites={k:dict(count=len(v),from_methods=dict(Counter(name for name,call in v)),exact_calls=finger(v)) for k,v in c.items()},
                cancellation_fields=sorted(fields),cancellation_calls=calls,
                bytecode=dict(old=len(code0),new=len(code1),preserved=len(code0)-len(changed),changed=sorted(changed),added=sorted(extra),
                    control=finger(code0),working=finger(code1),ignores=['source path','first line','position and line tables']),
                detectors={'literal change':True,'two-action cutoff':True},python=sys.version.split()[0])


def main():
    old=(FORK/'agent_v28.py').read_bytes()
    path=Path(sys.argv[1]) if sys.argv[1:] else FORK/'agent.py'
    raw=path.read_bytes()
    assert H(old)==BASE and H(raw)==FINAL and len(raw)==895921
    result=structure(old,raw)
    if not sys.argv[1:]:
        assert old==(FORK/'agent_v28.py').read_bytes() and raw==path.read_bytes()==(FORK/'dist/agent.py').read_bytes()
        result['distribution_equals_working']=True
        (HERE/'independent-Codex.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:result[k] for k in ('bytes','changes','bytecode')},indent=2))


if __name__=='__main__':main()
