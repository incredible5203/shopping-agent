"""Generate temporary programs only. Check both local names by reversing every affected AST load."""
from pathlib import Path
from itertools import combinations
from functools import lru_cache
from hashlib import sha256
import sys,json,ast
J=Path(__file__).parent
A=J.parent
F=A.parent
H=lambda s:sha256(s.encode()).hexdigest()
pin='638a5d367ebd9fde9faaea157508779150d3daa8a462087429cb7fc3777cbd94'
base=(F/'agent_v81.py').read_text()
assert H(base)==pin and len(base.encode())==899316
flags='faspkrow'
selected='settled'
overbroad='verified'
final='scoped'
variants=[''.join(t)for n in range(1,len(flags)+1)for t in combinations(flags,n)]
arms=['v81','local',*variants,'block','trust','opaque',selected,'reads',overbroad,'channels',final,'pair']
def one(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b)
@lru_cache(None)
def local():
    start=base.index('        answer=_obs(reply)',base.index('    def note_reply('))
    stop=base.index('    def take_heard(',start)
    block=base[start:stop].replace('self.msg_used','turn').replace('self.order_events','events')
    return base[:start]+one(block,'answer=_obs(reply)','turn,events,answer=self.msg_used,self.order_events,_obs(reply)')+base[stop:]
def proof():
    code=local()
    tree=ast.parse(code)
    fn,=[n for n in ast.walk(tree)if isinstance(n,ast.FunctionDef)and n.name=='note_reply']
    bind=fn.body[2]
    assert ast.dump(bind)==ast.dump(ast.parse('turn,events,answer=self.msg_used,self.order_events,_obs(reply)').body[0])
    fn.body[2]=ast.parse('answer=_obs(reply)').body[0]
    counts={}
    for word,field in [('turn','msg_used'),('events','order_events')]:
        nodes=[n for n in ast.walk(fn)if isinstance(n,ast.Name)and n.id==word]
        assert all(isinstance(n.ctx,ast.Load)for n in nodes)
        counts[field]=len(nodes)
        class Restore(ast.NodeTransformer):
            def visit_Name(self,n):
                return ast.parse('self.'+field,mode='eval').body if n.id==word else n
        Restore().visit(fn)
    assert ast.dump(tree)==ast.dump(ast.parse(base))
    return dict(loads=counts,saved=len(base.encode())-len(code.encode()),sha256=H(code))
def alias_proof():
    # Reverse only the shared immutable key tuple. Leave the new protocol branch
    # untouched and compare the entire remaining module with the previous draft.
    new=build(overbroad)
    roles="('sender','role','speaker','author','from_role')"
    old=build(selected)
    assert 'actors' not in old[old.index('    def note_reply('):old.index('    def take_heard(')]
    change=next(l for l in new.splitlines() if 'if not self.reply_failed:known=' in l)
    assert change.count('in actors')==1
    draft=next(l for l in old.splitlines() if 'if not self.reply_failed:known=' in l)
    restored=one(new,change,draft)
    restored=one(restored,"turn,events,answer,actors=self.msg_used,self.order_events,_obs(reply),"+roles,"turn,events,answer=self.msg_used,self.order_events,_obs(reply)")
    assert restored.count("in actors")==3
    assert restored.replace("in actors","in"+roles)==old
    original=one(old,draft,change.replace("in actors","in"+roles))
    assert len(original.encode())-len(new.encode())==108
    return dict(uses=4,previous_uses=3,shared_bytes=len(original.encode())-len(new.encode()))
def build(arm):
    if arm in ('v73','v78','v79','v80','v81'):return (F/f'agent_{arm}.py').read_text()
    s=local()
    if arm=='local':return s
    assert arm in arms
    use='k' if arm=='pair' else 'o' if arm=='channels' else 'r'if arm=='reads'else arm if arm in variants else flags
    if 'f'in use:
        old="        elif getattr(self,'joint_at',-1)==turn-1:self.joint_at+=1"
        s=one(s,old,old+"\n        if self.reply_failed and getattr(self,'label_at',-1)==turn-1 and self.mandate=='hold':self.delivery_turn,self.delivery_term=turn,self.pay_term")
    if 'a'in use:
        s=one(s,"and(active or limit in('hold','stop'))and full(","and(active or limit in('hold','stop')or getattr(self,'delivery_turn',-1)==turn-1)and full(")
        old="                self.pay_term=active\n                if active and turn==getattr(self,'term_turn',0)+1:"
        s=one(s,old,old.replace('                if active','                if getattr(self,\'delivery_turn\',-1)==turn-1:self.delivery_turn=turn\n                if active'))
    if arm=='opaque':
        s=one(s,'if self.reply_failed or received and topic and(literal','if self.reply_failed or topic and(not received or literal')
    if 's'in use:
        s=one(s,'(?:recipient|supplier|manager|coworker|partner) (?:said|told me)',r'[\w-]+(?: [\w-]+){0,2} (?:said|told me)')
    if 'p'in use:
        old="not self.pay_term and instruction in('go ahead','i approve','please pay now','you may pay now')"
        s=one(s,old,old.replace('and instruction','and(instruction')+r"""or full('(?:'+inscription+r')\. (?:i (?:(?:also )?approve (?:my|this) order|separately approve payment)\. )?(?:please|you may) pay now',instruction))""")
    if 'k'in use:
        old="and self.request_scope()and(topic and full(r'(please )?(print|write|engrave)"
        s=one(s,old,old.replace('and(topic','and(topic and full(delivery,instruction)or topic'))
    if 'r'in use:
        old='if whole and len(self.cart_ids())>=2:'
        s=one(s,old,old[:-1]+" and not(getattr(self,'checkout_blocked','')in('Payment withheld','Conditional payment not verified')and self.msg_used==self.msg_limit and not(self.process or self.order_events or self.pending_write or self.checkout_pending or self.checkout_quote_pending)):")
    if 'o'in use and arm!='opaque':
        key="\n        if getattr(self,'delivery_turn',-1)==turn-1:"
        section=s[s.index(key):s.index('        if self.reply_failed and full(',s.index(key))]
        code=one(section,key,key+"\n            if not self.reply_failed:known=received or isinstance(answer,dict)and answer.get('reply')==words and all(k=='reply'or k in('role','sender')and v in('buyer','customer','user')or k in('sent','delivered')and v is True for k,v in answer.items())")
        code=one(code,'or received and topic and(literal','or topic and(not known or literal')
        assert code.count('elif direct and topic')==2
        s=one(s,section,code.replace('elif direct and topic','elif known and topic'))
    if 'w'in use and arm!='opaque':
        old='(how much is (shipping|delivery|postage)|what (will|does|would)'
        s=one(s,old,'(how much will it cost to ship|how much (does|would) (shipping|delivery|postage) cost|how expensive is (shipping|delivery|postage)|can you tell me the (shipping|delivery|postage) fee|'+old[1:])
    if arm in ('block','trust'):
        line=next(l for l in s.splitlines()if 'if self.reply_failed or topic and(not known or literal'in l)
        s=one(s,line,'            if '+('True'if arm=='block'else 'self.reply_failed')+':self.delivery_turn=turn')
    if arm=='opaque':s=one(s,"getattr(self,'checkout_blocked','')in('Payment withheld','Conditional payment not verified')","self.checkout_blocked in('Payment withheld','Conditional payment not verified')")
    if arm in (selected,'reads',overbroad,final):
        s=one(s,"and self.msg_used==self.msg_limit and not(self.process or self.order_events or self.pending_write or self.checkout_pending or self.checkout_quote_pending)):", "and self.msg_used and(getattr(self,'delivery_turn',-1)==self.msg_used or getattr(self,'pay_term',None))and not(self.process or self.order_events or self.pending_write or self.checkout_pending or self.checkout_quote_pending or self.env.kept)):")
    if arm in (overbroad,final,'channels'):
        roles="('sender','role','speaker','author','from_role')"
        assert s.count("in"+roles)==3
        s=s.replace("in"+roles,"in actors")
        s=one(s,"turn,events,answer=self.msg_used,self.order_events,_obs(reply)","turn,events,answer,actors=self.msg_used,self.order_events,_obs(reply),"+roles)
        s=one(s,"k in('role','sender')and v in('buyer','customer','user')or k in('sent','delivered')and v is True","k in actors and str(v).strip().lower()in('buyer','customer','user')or k in('sent','delivered','ok','success')and v is True")
    if arm in (final,'pair'):
        s=one(s,'and(topic and full(delivery,instruction)or topic', '''and(topic and'"'in self.cancelled_order and all(v.lower().startswith('cancel ')for v in past[:-1])and full(delivery,instruction)or topic''')
    return s
if __name__=='__main__':
    q=Path(sys.argv[1])
    (q/'arms').mkdir(parents=True,exist_ok=True)
    data=dict(control=pin,trials={})
    for arm in ['v73','v78','v79','v80',flags]+[a for a in arms if a!=flags]:
        s=build(arm)
        raw=s.encode()
        if arm in ('v81','local',flags,selected,final,'block','trust'):
            print(arm,len(raw),H(s),flush=True)
            compile(raw,'agent.py','exec')
        assert len(raw)<900000,(arm,len(raw))
        (q/'arms'/(arm+'.py')).write_bytes(raw)
        data['trials'][arm]=dict(bytes=len(raw),room=899999-len(raw),sha256=H(s))
    (q/'sources.json').write_text(json.dumps(data,sort_keys=True))
    (q/'local.json').write_text(json.dumps(proof(),sort_keys=True))
