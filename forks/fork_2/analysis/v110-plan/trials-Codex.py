"""Generate disposable approval alternatives from the pinned source."""
from pathlib import Path
import ast,sys,runpy,json
J=Path(__file__).resolve().parent
A=J.parent
I=runpy.run_path(str(A/'v109-build/implement-Codex.py'))
read,sha=I['read'],I['sha']
def compact(data):
    tree=ast.parse(data)
    node=I['method'](tree,'note_reply')
    names=dict(full='fm',limit='ban',asking='ask',approval='auth',eligible='ok',priced_reply='priced')
    used={v.id for v in ast.walk(node)if isinstance(v,ast.Name)}
    assert not used.intersection(names.values())
    assert set(names)<={v.id for v in ast.walk(node)if isinstance(v,ast.Name)and isinstance(v.ctx,ast.Store)}
    rows=data.splitlines(True)
    points=sorted((v.lineno-1,v.col_offset,v.end_col_offset,v.id)for v in ast.walk(node)if isinstance(v,ast.Name)and v.id in names)
    for i,a,z,n in reversed(points):
        assert rows[i][a:z]==n.encode()
        rows[i]=rows[i][:a]+names[n].encode()+rows[i][z:]
    s=b''.join(rows)
    check=ast.parse(s)
    back={v:k for k,v in names.items()}
    for n in ast.walk(I['method'](check,'note_reply')):
        if isinstance(n,ast.Name)and n.id in back:n.id=back[n.id]
    assert ast.dump(tree)==ast.dump(check)
    return s.decode()
def sub(s,old,new):
    assert s.count(old)==1,old
    return s.replace(old,new)
def variants(data):
    assert sha(data)==I['PIN']
    s=compact(data)
    two=''.join(s.splitlines(True)[8217:8219])
    tail=two.split('):self.pay_term=lim;',1)[1].splitlines()[0]
    assert two.count(tail)==2
    exact=r'please (?:use|select|choose|pick) the [\w -]+ instead[.,] wait for my (approval|permission)'
    wider=r'(?:please )?(?:use|select|choose|pick|switch to) the [\w -]+ instead(?:[.,]| and) (?:wait for my (?:approval|permission|consent)|get my (?:approval|permission) first|check with me before you pay|ask me before checkout)'
    prefix=r'(?:please )?(?:use|select|choose|pick|switch to) the [\w -]+ instead'
    def trial(*flags):
        rx=wider if 'language'in flags else exact
        buyer="src or any(raw=={'reply':words,k:a}for k in actors for a in('buyer','user','customer'))" if 'actor'in flags else 'src'
        cond='lim'
        if 'empty'in flags:cond="(lim or self.request_scope(True)=='hold')"
        change=f"({buyer})and topic and ask and not(ev or self.process)and {cond} and fm(r'{rx}',msg)"
        if 'broad'in flags:change="topic and 'instead'in msg and ('wait'in msg or 'approval'in msg or 'permission'in msg)"
        state=bool(set(flags)&{'eta','cancel','reserve'})
        body=f"""            changed={change}
            if changed or priced and fm(r'(please )?wait for my (approval|permission)',msg):self.pay_term=lim;{tail}
"""
        if state:
            body+="""            if changed:self.swap_at=turn,self.cart_at
            elif priced and _ga(self,'swap_at',None)==(turn-1,self.cart_at):
                if pay:self.swap_at=turn,self.cart_at
"""
            if 'eta'in flags:
                body+=r"""                if fm(r'when (will|would) (it|the order|my order) arrive\??',msg):self.pay_term=lim;self.swap_at=turn,self.cart_at
"""
            if 'cancel'in flags:
                body+="""                if self.cancelled_order and fm(cancel_expr,msg):self.cart_pause=True
"""
            if 'reserve'in flags:
                body+="""                if _s(next_text,msg):self.copy_due=True;self.pay_term=lim;self.delivery_turn,self.delivery_term=turn,lim
"""
        if 'immediate'in flags:
            body+=fr"""            if priced and fm(r'{prefix}\. i approve this change\. please pay now',msg):self.pay_term=lim
"""
        x=sub(s,two,body)
        if 'reserve'in flags:
            k="            self.record_spending(words,'shopper reply')"
            x=sub(x,k,"""            if _ga(self,'copy_due',0)and raw in(words,{'reply':words}):self.copy_due=False;self.delivery_turn=turn;words=''
"""+k)
        return x
    results=dict(base109=data.decode(),compact=s)
    choices='language actor eta cancel immediate empty'.split()
    combined=choices[:-1]
    for k in ['merged','broad','reserve',*choices]:results[k]=trial(*([]if k=='merged'else [k]))
    results['paired']=trial('eta','cancel')
    results['bundle']=trial(*combined)
    results['unpriced']=trial(*choices)
    return results
def generate(path,q):
    data=path.read_bytes()
    (q/'arms').mkdir(parents=True,exist_ok=True)
    records={}
    for name,s in variants(data).items():
        raw=s.encode()
        assert len(raw)<900000,(name,len(raw))
        compile(raw,'agent.py','exec')
        f=q/'arms'/(name+'.py')
        if f.exists():assert f.read_bytes()==raw
        else:f.write_bytes(raw)
        records[name]=dict(bytes=len(raw),room=899999-len(raw),sha256=sha(raw))
        print(name,len(raw),flush=True)
    (q/'meta.json').write_text(json.dumps(records,indent=1,sort_keys=True)+'\n')
if __name__=='__main__':generate(Path(sys.argv[2])if len(sys.argv)>2 else I['F']/'agent_v109.py',Path(sys.argv[1]))
