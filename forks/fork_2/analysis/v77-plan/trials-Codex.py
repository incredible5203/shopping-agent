"""Generate bounded successor experiments in a scratch directory. Keep source and frozen anchors explicit."""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
import runpy,sys,json,ast,tokenize,io,types
P=Path(__file__).parent
A=P.parent
F=A.parent
pin='8a639c26a8d89ada45e06c0f5ea3f04386ff996d34bdd3ae303a18f94d76e810'
base=(F/'agent_v76.py').read_text()
H=lambda s:sha256(s.encode()).hexdigest()
assert H(base)==pin
def one(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
def tokens(s):
    return tokenize.generate_tokens(io.StringIO(s).readline)
@lru_cache(None)
def layout(s):
    # Only NL tokens that occupy a complete, otherwise empty line after the recorded dialogue trace.
    drop=[t.start[0]for t in tokens(s)if t.type==tokenize.NL and t.line=='\n'and t.start[0]>=9050]
    assert len(drop)>400
    lines=s.splitlines(True)
    for i in drop:
        assert lines[i-1]=='\n'
        lines[i-1]=''
    return ''.join(lines)
def proof():
    compact=layout(base)
    def lex(s):return [(t.type,t.string)for t in tokens(s)if not(t.type==tokenize.NL and t.line=='\n')]
    assert lex(base)==lex(compact) and ast.dump(ast.parse(base))==ast.dump(ast.parse(compact))
    def props(c):
        return (c.co_name,c.co_qualname,c.co_code,c.co_flags,c.co_argcount,c.co_posonlyargcount,c.co_kwonlyargcount,
                c.co_names,c.co_varnames,c.co_freevars,c.co_cellvars,c.co_stacksize,c.co_exceptiontable,
                tuple(props(v)if isinstance(v,types.CodeType)else v for v in c.co_consts))
    left,right=[compile(s,'agent.py','exec')for s in (base,compact)]
    assert props(left)==props(right)
    def count(c):return 1+sum(count(v)for v in c.co_consts if isinstance(v,types.CodeType))
    return dict(saved=len(base)-len(compact),objects=count(left),layout=H(compact))
def build(name):
    if name in ('v76','v73'):return (F/f'agent_{name}.py').read_text()
    s=layout(base)
    if name=='layout':return s
    assert name in ('spaces','shared','both','cached','bounded','flag','answered','property','fact')
    if name in ('property','fact'):
        old='if need not in self.item(number).told:'
        key="x.lower().split(':')[0].replace('colour','color')" if name=='property' else (
            "m[1]if(m:=re.fullmatch(r'colou?r: (?:must be )?([a-z]+)',x.lower()))else None")
        return one(s,old,'value=lambda x:'+key+'\n            if need not in self.item(number).told and not(value(need) and any(value(x)==value(need)for x in self.item(number).told)):')
    line=s.splitlines()[8715]
    start=line.index(" or re.search(r'^[^.!?]")
    end=line.index(',self.request,re.I)',start)+len(',self.request,re.I)')
    match=line[start+4:end]
    if name in ('spaces','both','bounded','answered'):
        match=match.replace(',self.request,re.I)',",(' '.join(self.request.split())if self.msg_used==1 else self.request),re.I)")
    if name=='spaces':return one(s,line,line[:start]+' or '+match+line[end:])
    gate="direct and asking and instruction in ('yes','i approve')and "
    raw=line[:start]+line[end:]
    new=raw.replace('if not self.process', 'if not(limited:='+gate+match+')and not self.process')
    s=one(s,line,new)
    hook='elif self.total_agrees(text,approval[1]):'
    if name in ('shared','both'):
        return one(s,hook,'elif not limited and self.total_agrees(text,approval[1]):')
    condition='limited and self.msg_used==self.msg_limit==1 and len(self.process)==1 and not self.order_events'
    if name in ('flag','answered'):
        guard=condition+r" and re.search(r'\bwait for my (approval|permission|consent|confirmation)\b',self.request,re.I)"
        old='self.checkout_permission=approval,affirmative and approval==self.approval_context()'
        return one(s,old,old+'and not('+guard+')')
    branch="elif "+condition+":self.gate_no=self.cart_revision(),'the current checkout has no required shopper consent',self.step\n            "
    return one(s,hook,branch+hook)
def main(q,names):
    (q/'arms').mkdir(parents=True,exist_ok=True)
    records=dict(control=pin,trials={})
    for name in names:
        program=build(name)
        raw=program.encode()
        print(name,len(raw),H(program),flush=True)
        assert len(raw)<900000
        compile(raw,'agent.py','exec')
        (q/'arms'/(name+'.py')).write_bytes(raw)
        records['trials'][name]=dict(bytes=len(raw),room=899999-len(raw),sha256=H(program))
    (q/'sources.json').write_text(json.dumps(records,sort_keys=True))
    (q/'layout.json').write_text(json.dumps(proof(),sort_keys=True))
if __name__=='__main__':main(Path(sys.argv[1]),sys.argv[2:])
