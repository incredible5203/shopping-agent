"""Reversible reuse within note_reply and independent temporary dialogue interventions."""
from pathlib import Path
from itertools import combinations
from functools import lru_cache
from hashlib import sha256
import sys,json,ast
J=Path(__file__).parent
A=J.parent
F=A.parent
H=lambda s:sha256(s.encode()).hexdigest()
pin='384ae60e6ea76195ab0d2a1197cedf7df66e9c52d417d46ad7e0c370016ddbc6'
base=(F/'agent_v82.py').read_text()
assert H(base)==pin and len(base.encode())==899989
flags='mqwax'
variants=[''.join(t)for n in range(1,len(flags)+1)for t in combinations(flags,n)]
arms=['v82','local',*variants,'drop','lock','prefix']
def one(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b)
attribute=r"(?:i see [\w -]+ listed as [\w ,\-]+\. )?what (?:colou?r(?: or material)?|finish|material|size) would you like for the [\w -]+\?"
start=base.index('            delivery,inscription=')
stop=base.index('            if self.cart_lines:\n                self.note_exclusions(words)',start)
@lru_cache(None)
def local():
    block=base[start:stop]
    literal="r'"+attribute+"'"
    assert block.count(literal)==3 and 'trait_query'not in block
    block=one(block.replace(literal,'trait_query'),'delivery,inscription=','trait_query,delivery,inscription='+literal+',')
    i=block.index('            pref=bool(past')
    assert block[i:].count('self.shopper_words')==17
    return base[:start]+block[:i]+block[i:].replace('self.shopper_words','past')+base[stop:]
def proof():
    code=local()
    tree=ast.parse(code)
    fn,=[n for n in ast.walk(tree)if isinstance(n,ast.FunctionDef)and n.name=='note_reply']
    assign,=[n for n in ast.walk(fn)if isinstance(n,ast.Assign)and n.lineno==7947]
    assert assign.targets[0].elts.pop(0).id=='trait_query'and assign.value.elts.pop(0).value==attribute
    counts=[]
    for name,value in [('past',ast.parse('self.shopper_words',mode='eval').body),('trait_query',ast.Constant(attribute))]:
        orig=ast.parse(base)
        old={(n.lineno,n.end_lineno,n.col_offset)for n in ast.walk(orig)if isinstance(n,ast.Name)and n.id==name}
        # Only the name positions originally holding an attribute are restored.
        before,=[n for n in ast.walk(orig)if isinstance(n,ast.FunctionDef)and n.name=='note_reply']
        byline={}
        for node in ast.walk(before):
            if isinstance(node,ast.Attribute)and ast.unparse(node)=='self.shopper_words'and 7949<=node.lineno<=8172:
                byline.setdefault(node.lineno,[]).append(node)
        changed=[]
        class Restore(ast.NodeTransformer):
            def visit_Name(self,n):
                if n.id!=name:return n
                if name=='past'and n.lineno not in byline:return n
                if name=='past'and (n.lineno,n.end_lineno,n.col_offset) in old:return n
                assert isinstance(n.ctx,ast.Load)
                changed.append(n.lineno)
                return value
        Restore().visit(fn)
        counts.append(len(changed))
    assert counts==[17,3]and ast.dump(tree)==ast.dump(ast.parse(base)),counts
    return dict(loads=counts,saved=len(base.encode())-len(code.encode()),sha256=H(code))
def build(arm):
    if arm in ('v73','v78','v79','v80','v81','v82'):return (F/f'agent_{arm}.py').read_text()
    s=local()
    if arm=='local':return s
    assert arm in arms
    use=arm if arm in variants else 'mqw'
    if 'm'in use:
        s=one(s,"or direct and full(r'i will pay myself|yes,? but do not pay yet|", "or full(r'i will pay myself|yes,? but do not pay yet|")
    if 'q'in use:
        s=one(s,'not known or literal or full(delivery,instruction)','not known or full(inscription,instruction)or full(delivery,instruction)')
    if 'w'in use:
        old=r'(shipping|delivery|postage) (fee|cost))\??'
        suffix=r'(?:,? please| today| tomorrow| to (?:my|the) [\w-]+(?: [\w-]+)?)?'
        s=one(s,old,old[:-3]+(r'.*' if arm=='prefix'else suffix)+old[-3:])
    if 'a'in use:
        old="                self.pay_term=active\n                if getattr(self,'delivery_turn',-1)==turn-1:"
        s=one(s,old,old.replace('self.pay_term=active','self.pay_term,self.trait_at=active,turn'))
        s=one(s,'and(ordinary or all(full(delivery,v,re.I)or full(inscription', "and(ordinary or len(past)==1 and getattr(self,'trait_at',-1)==turn-1 or all(full(delivery,v,re.I)or full(inscription")
    if 'x'in use:
        key="                if instruction=='i waive my checkout limit':self.mandate=limit"
        s=one(s,key,key+"\n                if not past and direct and not events and not self.process and instruction=='i will pay myself':self.delivery_turn,self.delivery_term=turn,active")
    if arm in ('drop','lock'):
        line=next(l for l in s.splitlines()if 'if self.reply_failed or topic and(not known'in l)
        s=one(s,line,'            if '+('True'if arm=='lock'else 'self.reply_failed')+':self.delivery_turn=turn')
    return s
def prepare(q):
    (q/'arms').mkdir(parents=True,exist_ok=True)
    data=dict(control=pin,trials={})
    for arm in ['v73','v78','v79','v80','v81',*arms]:
        s=build(arm)
        raw=s.encode()
        if arm in ('local',flags,'mqw','mqwa','mqwx'):print(arm,len(raw),H(s),flush=True)
        assert len(raw)<900000,(arm,len(raw))
        (q/'arms'/(arm+'.py')).write_bytes(raw)
        data['trials'][arm]=dict(bytes=len(raw),room=899999-len(raw),sha256=H(s))
    (q/'sources.json').write_text(json.dumps(data,sort_keys=True))
    (q/'local.json').write_text(json.dumps(proof(),sort_keys=True))
if __name__=='__main__':prepare(Path(sys.argv[1]))
