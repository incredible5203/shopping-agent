"""Reconcile compiled bindings, use sites and computed accesses before and after the seven edits."""
from pathlib import Path
from collections import Counter
import ast,json,lzma,re,sys,runpy
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
D=J.parent/'v111-plan'
I=runpy.run_path(str(J/'implement-Codex.py'))
read,sha,F=map(I.get,('read','sha','F'))
spec=read(J/'edits-Codex.json')
def load(p):return json.loads(lzma.open(p/'graph-Codex.json.xz').read())
def remap(line):
    return line+sum(len(new)-len(old) for pos,old,new in spec['edits'] if pos+len(old)<=line)
def scope(key):
    return re.sub(r'@(\d+)',lambda m:'@'+str(remap(int(m[1]))),key)
def group(s):
    return s.split('@')[0].split('.<locals>')[0]
def flags(row,name):
    return [k for k in ('locals','captured','outer')if name in row[k]] or ['global']
def sites(tree):
    for v in ast.walk(tree):
        if isinstance(v,ast.Subscript):kind=type(v.ctx).__name__
        elif isinstance(v,ast.Call) and getattr(v.func,'attr','') in {'get','pop','setdefault','append','update','clear','extend','add','discard','remove','insert','sort'}:kind=v.func.attr
        elif isinstance(v,ast.Call) and getattr(v.func,'id','') in {'_ga','setattr','getattr','delattr','hasattr'}:kind=v.func.id
        elif isinstance(v,(ast.FunctionDef,ast.Lambda)):
            for a in v.args.defaults+v.args.kw_defaults:
                if a:yield [a.lineno,a.col_offset,'default',ast.unparse(a)]
            continue
        else:continue
        yield [v.lineno,v.col_offset,kind,ast.unparse(v)]
def reconcile(source,write):
    g,h=load(D),load(J)
    assert h['source']==sha(source)==I['PIN'] and g['source']==I['BASE']
    old,new=g['code'],h['code']
    seen=set()
    records=[]
    counts=Counter()
    edits={'Request.read_items','Interview.note_reply','CartFit.need_stated'}
    for k,row in old.items():
        dest=scope(k)
        assert dest in new,(k,dest)
        for name,refs in row['names'].items():
            alias=spec['names'].get(name,name) if group(k)=='Interview.note_reply' and flags(row,name)!=['global'] else name
            assert alias in new[dest]['names'],(k,dest,name,alias)
            assert (dest,alias) not in seen
            seen.add((dest,alias))
            ns=new[dest]['names'][alias]
            a,b=flags(row,name),flags(new[dest],alias)
            same=[(remap(l),op)for l,c,op in refs]==[(l,op)for l,c,op in ns] and a==b
            assert same or group(k) in edits,(k,alias)
            tag='edited' if not same else 'renamed' if alias!=name else 'moved' if refs!=ns else 'same'
            records.append([tag,k,name,a,refs,dest,alias,b,ns])
            counts[tag]+=1
    additions={}
    for dest,row in new.items():
        for name,ns in row['names'].items():
            if (dest,name) in seen:continue
            assert group(dest) in edits,(dest,name)
            records.append(['introduced',None,None,[],[],dest,name,flags(row,name),ns])
            additions.setdefault(dest,[]).append(name)
            counts['introduced']+=1
    assert len(records)==sum(len(v['names'])for v in new.values())
    original=ast.parse((F/'agent_v110.py').read_bytes())
    revised=ast.parse(source)
    for node in ast.walk(I['method'](original,'note_reply')):
        if isinstance(node,ast.Name):node.id=spec['names'].get(node.id,node.id)
    previous=sorted(sites(original))
    current=sorted(sites(revised))
    key=lambda x:(x[0],x[2],x[3])
    expected=Counter((remap(l),kind,text)for l,c,kind,text in previous)
    actual=Counter(map(key,current))
    changed=[(pos+sum(len(b)-len(a)for k,a,b in spec['edits'] if k<pos),len(rep)) for pos,before,rep in spec['edits']]
    changed_lines={line for start,n in changed for line in range(start,start+n)}
    assert all(l in changed_lines for l,_,_ in (expected-actual)|(actual-expected))
    assert g['mro']==h['mro']
    result=dict(source=h['source'],base=g['source'],counts=counts,added=additions,old_sites=sum(len(r[4])for r in records),
                new_sites=sum(len(r[8])for r in records),removed=0,unmatched=0,
                indirect=dict(old=len(previous),new=len(current),removed=sum((expected-actual).values()),introduced=sum((actual-expected).values())),
                fields_added=sorted(h['fields'].keys()-g['fields'].keys()),fields_removed=sorted(g['fields'].keys()-h['fields'].keys()))
    raw=json.dumps(dict(records=records,indirect_before=previous,indirect_after=current),separators=(',',':'),sort_keys=True).encode()
    result['digest']=sha(raw)
    dst=J/'reconciliation-Codex.json'
    payload=dst.with_suffix('.json.xz')
    if write:
        dst.write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
        payload.write_bytes(lzma.compress(raw,preset=3))
    assert lzma.decompress(payload.read_bytes())==raw and read(dst)==result
    return result
if __name__=='__main__':print(reconcile(Path(sys.argv[1]).read_bytes(),'--write' in sys.argv))
