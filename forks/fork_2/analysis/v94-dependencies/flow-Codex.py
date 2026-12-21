"""Within each compiled scope, connect each load to possible prior bindings, including joins and loops."""
from collections import Counter,defaultdict
from pathlib import Path
from types import CodeType
import ast,dis,sys,json,lzma,runpy
J=Path(__file__).resolve().parent
G=runpy.run_path(str(J/'graph-Codex.py'))
def build():
    index=G['read']()
    raw=G['T']['base']
    functions=index['functions']
    flow={}
    def walk(co):
        key=co.co_qualname+'@'+str(co.co_firstlineno)
        while key in flow:key+='+'
        spec=index['code'][key]
        exact=co.co_qualname
        if exact not in functions:
            if exact+'.<body>'in functions:exact+='.<body>'
            else:
                possible=[f for f,v in functions.items()if v['start']<=co.co_firstlineno<=v['end']]
                exact=min(possible,key=lambda f:functions[f]['end']-functions[f]['start'])
        args={v for v,sites in spec['names'].items()if any(s[2]=='parameter'for s in sites)}
        ops=list(dis.get_instructions(co))
        prior=defaultdict(set)
        binding={}
        addresses={}
        for i,t in enumerate(ops):
            addresses[t.offset]=[t.positions.lineno or co.co_firstlineno,t.positions.col_offset,t.opname]
            if t.opcode in dis.hasjrel+dis.hasjabs:prior[t.argval].add(t.offset)
            if i+1<len(ops)and t.opname not in ('JUMP_FORWARD','JUMP_BACKWARD','JUMP_BACKWARD_NO_INTERRUPT','RETURN_VALUE','RETURN_CONST','RAISE_VARARGS','RERAISE'):
                prior[ops[i+1].offset].add(t.offset)
            if t.opname in ('STORE_FAST','STORE_DEREF','STORE_NAME','STORE_GLOBAL','DELETE_FAST','DELETE_DEREF','DELETE_NAME','DELETE_GLOBAL','LOAD_FAST_AND_CLEAR'):
                binding[t.offset]=t.argval
        for r in dis.Bytecode(co).exception_entries:
            prior[r.target].update(t.offset for t in ops if r.start<=t.offset<r.end)
        def origins(t):
            name=t.argval
            pending=list(prior[t.offset])
            seen=set()
            found=set()
            while pending:
                k=pending.pop()
                if k in seen:continue
                seen.add(k)
                if binding.get(k)==name:
                    found.add(k)
                elif prior[k]:pending.extend(prior[k]-seen)
                else:found.add(-1)
            if not found or -1 in found:
                found.discard(-1)
                fallback='parameter'if name in args else 'enclosing'if name in spec['outer']else 'module/builtin'if t.opname in ('LOAD_NAME','LOAD_GLOBAL')else 'entry'
                return [fallback]+sorted(found)
            return sorted(found)
        links=defaultdict(list)
        for t in ops:
            if t.opname in ('LOAD_FAST','LOAD_FAST_CHECK','LOAD_FAST_AND_CLEAR','LOAD_DEREF','LOAD_CLOSURE','LOAD_NAME','LOAD_GLOBAL','LOAD_FROM_DICT_OR_DEREF'):
                links[t.argval].append([t.offset,origins(t)])
        needed=set(binding)|{offset for group in links.values()for offset,_ in group}
        flow[key]=dict(owner=exact,feature=functions[exact]['feature'],reads=links,locations={str(k):addresses[k]for k in sorted(needed)})
        for child in co.co_consts:
            if isinstance(child,CodeType):walk(child)
    walk(compile(raw,'agent_v93.py','exec',dont_inherit=True))
    assert flow.keys()==index['code'].keys()
    return flow
def summary(flow):
    stats=Counter()
    for entry in flow.values():
        for group in entry['reads'].values():
            for offset,defs in group:
                op=entry['locations'][str(offset)][2]
                stats[op]+=1
                stats['multiple_origins']+=int(len(defs)>1)
                stats['loads']+=1
                stats['arcs']+=len(defs)
    return dict(scopes=len(flow),counts=stats,sha256=G['digest'](G['pack'](flow)))
def show(flow,name):
    for k,item in flow.items():
        loc=item['locations']
        for pos,src in item['reads'].get(name,[]):
            print(k,item['owner'],item['feature'],loc[str(pos)],'<-',*[loc.get(str(p),p)for p in src])
if __name__=='__main__':
    f=J/'flow-Codex.json.xz'
    dst=f.with_suffix('')
    if len(sys.argv)>1 and sys.argv[1]!='--check':
        show(json.loads(lzma.decompress(f.read_bytes())),sys.argv[1])
    else:
        flow=build()
        info=summary(flow)
        if len(sys.argv)==1:
            f.write_bytes(lzma.compress(G['pack'](flow),preset=4))
            dst.write_text(json.dumps(info,sort_keys=True,indent=1)+'\n')
        assert json.loads(lzma.decompress(f.read_bytes()))==flow and info==json.loads(dst.read_bytes())
        print(info)
