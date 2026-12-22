"""Uninstalled v121 alternatives on the frozen v120 source. Invert method extraction and check every original statement."""
from pathlib import Path
import runpy,ast,sys,json,symtable
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
B=J.parent/'v120-build'
P=J.parent/'v120-plan'
I=runpy.run_path(str(B/'implement-Codex.py'))
F,sha=I['F'],I['sha']
freeze='80e42c2101bcfdb6ea7b91ddf0669b5ff52d21f3'
inputs='raw,txt,text,ask,tn,ev,who,au,adj,waiting,hold_payment,er,fm,lim,paused,src,msg,req,tp'
outputs='ship,ins,got,yc'
def extract(s):
    start=s.index('            q=raw in(txt,{REPLY:txt},{VAL:txt})and tp')
    end=s.index("        elif _ga(self,'joint_at',-1)==tn-1:",start)
    pos=s.index('    def take_heard(',end)
    old=s[start:end]
    assert all(l.startswith('    ')for l in old.splitlines())
    helper='    def apply_instruction(self,'+inputs+'):\n'+''.join(l[4:]for l in old.splitlines(True))+'        return '+outputs+'\n'
    call='            '+outputs+'=self.apply_instruction('+inputs+')\n'
    result=s[:start]+call+s[end:pos]+helper+s[pos:]
    assert result.replace(helper,'').replace(call,old)==s
    tree=ast.parse(result)
    c=next(n for n in tree.body if isinstance(n,ast.ClassDef)and n.name=='Interview')
    f=next(n for n in c.body if isinstance(n,ast.FunctionDef)and n.name=='apply_instruction')
    assert [a.arg for a in f.args.args]==['self',*inputs.split(',')]
    c.body.remove(f)
    caller=next(n for n in c.body if isinstance(n,ast.FunctionDef)and n.name=='note_reply')
    sites=[(n,i)for n in ast.walk(caller)if isinstance(n,ast.If)for i,x in enumerate(n.body)
           if isinstance(x,ast.Assign)and isinstance(x.value,ast.Call)and getattr(x.value.func,'attr','')=='apply_instruction']
    assert len(sites)==1
    n,i=sites[0]
    assert [v.id for v in n.body[i].targets[0].elts]==[v.id for v in f.body[-1].value.elts]==outputs.split(',')
    n.body[i:i+1]=f.body[:-1]
    assert ast.dump(tree)==ast.dump(ast.parse(s))
    table=next(n for n in symtable.symtable(result,'agent.py','exec').get_children()if n.get_name()=='Interview')
    orig,added=[next(n for n in table.get_children()if n.get_name()==name)for name in ('note_reply','apply_instruction')]
    assert not set(added.get_globals())&set(orig.get_locals())
    return result
stop="""            if eligible and fm(r'(please )?(cancel|abort|stop|call off) (my |this |the )?(order|purchase)',msg)and not _s(r'\\b(reply|replies|text|wording|inscriptions?|messages?|answers?|print|write|engrave|tag|label|code|signal|phrase)\\b',' '.join([req]+pr),_i):
                self.mandate='stop'
                self.cart_pause=True"""
tail="            if self.cart_lines:\n                self.note_exclusions(txt)"
def edit(s,names):
    assert s.count(stop)==s.count(tail)==1
    if 'observe'in names:
        s=s.replace('(?:told|asked|advised|wants?) (?:me|us) to', '(?:told|asked|advised|wants?|wanted) (?:me|us) to').replace('(?:pay|check out|place the order)(?: now)?(?:(?:\\. |, (?:but )?)','(?:pay|check out|place the order|order it)(?: now| yesterday| tomorrow)?(?:(?:\\. |, (?:but )?)')
    if 'literal'in names:
        s=s.replace(stop,stop.replace("' '.join([req]+pr)","req if _ga(self,'copy_left',-1)==0 else ' '.join([req]+pr)"))
    if 'record'in names:
        a="                self.mandate='stop'\n                self.cart_pause=True\n            waived="
        assert s.count(a)==1
        s=s.replace(a,a.replace("            waived=","                self.cancelled_order=txt[:300];self.pay_term=lim\n            waived="))
    lines=[]
    if 'pause'in names:
        lines.append("""            if eligible and paused and ban=='stop'and fm(r'i (?:am (?:still )?deciding|decline|object)|(?:thank you|thanks)(?: for checking)?',msg):self.mandate=ban;self.cart_pause=True;self.pay_term=lim""")
    if 'wait'in names:
        lines.append("""            if pc and msg=='please wait'and ban!='stop':self.mandate='hold'""")
    if 'release'in names:
        lines.append("""            if eligible and self.cancelled_order:
                prior=_ga(self,'restart',None)
                if paused and ban=='stop'and lim and fm(r'(?:please )?prepare (?:the|my) (?:basket|cart) only',msg):
                    self.restart=tn,self.cart_at,lim;self.pay_term=lim;self.mandate='hold'
                elif prior and prior[:2]==(tn-1,self.cart_at):
                    if pay:self.cancelled_order='';self.pay_term=prior[2]
                    elif fm(ship,msg)or fm(er,msg)and msg!='please wait':self.restart=tn,self.cart_at,prior[2];self.pay_term=prior[2]""")
    if 'blind'in names:
        lines.append("            if eligible and pay:self.cancelled_order=''")
    if lines:s=s.replace(tail,'\n'.join(lines+[tail]))
    return s
allfix=['observe','record','pause','wait','literal','release']
arms=dict(base=[],split=[],blind=['blind'],**{n:[n]for n in allfix},paired=['record','release'],selected=allfix)
def build(q):
    data=(F/'agent_v120.py').read_bytes()
    assert data==I['git']('show',freeze+':forks/fork_2/agent_v120.py')and sha(data)==I['PIN']
    (q/'arms').mkdir(parents=True,exist_ok=True)
    records={}
    for key,names in arms.items():
        s=edit(data.decode(),names)
        if key!='base':s=extract(s)
        payload=s.encode()
        compile(payload,key,'exec')
        (q/'arms'/f'{key}.py').write_bytes(payload)
        records[key]=dict(bytes=len(payload),room=899999-len(payload),sha256=sha(payload))
        print(key,records[key]['bytes'],flush=True)
    (q/'meta.json').write_text(json.dumps(records,indent=1,sort_keys=True)+'\n')
    (q/'choice.json').write_text('"selected"\n')
    return records
if __name__=='__main__':build(Path(sys.argv[1]))
