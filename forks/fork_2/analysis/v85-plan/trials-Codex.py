"""Generate disposable comparisons from the frozen source and verify each literal reuse."""
from pathlib import Path
from hashlib import sha256
import sys,json,ast,re
J=Path(__file__).parent
F=J.parent.parent
H=lambda t:sha256(t.encode()).hexdigest()
pin='9f6c716bc2e8f21a36d8acd0c57c3e8357342c33dc21b0735ef678cb27102cb5'
base=(F/'agent_v84.py').read_text()
assert len(base.encode())==899893 and H(base)==pin and __debug__
controls=['v73','v76','v77','v78','v79','v80','v81','v82','v83','v84']
arms=['v84','local','s','b','sb','p','sp','bp','sbp','r','sbpr','carry','always','reuse','priced','cost','pricedp','costr']
lines=base.splitlines(keepends=True)
literals={
    'detail_query':([7969,8084,8156],r"r'what \(finish[^']+'"),
    'next_text':([8132,8135],r"r'\\b\(\?:next[^']+'"),
    'no_charge':([7973,7994],r'r"\(\?:no\[,[^"]+"'),
    'cancel_expr':([7988,8069,8078],r"r'\(\?:please \)\?\(\?:cancel[^']+'"),
    'later_pay':([8165,8168],r"r'''\(yes.*?'''")}
for name,(uses,pattern) in list(literals.items()):
    m,=re.findall(pattern,lines[uses[0]-1])
    assert base.count(name)==0 and all(lines[i-1].count(m)==1 for i in uses)
    literals[name]=uses,m
recipient=r'(?:(?:it|this (?:order|purchase)) is|i am buying this) for my (?:(?:work|sports|school|project) )?(?:aunt|uncle|nephew|niece|son|daughter|mother|father|brother|sister|friend|colleague|partner|team|class|family|club)'
extra={'taste_rx':([7949,7969],r"r'(i prefer [\w-]+|yes, but do not pay yet)[.!]?'"),
       'past_stop':([7969,7969],"r'cancel (my |the )?(order|purchase)[.!]?'")}
def program(a,compact=True):
    guarded=a in ('reuse','priced','cost','pricedp','costr')
    if guarded:a={'reuse':'local','priced':'sbpr','cost':'sb','pricedp':'sbp','costr':'sbr'}[a]
    rows=lines.copy()
    def sub(i,old,new):
        assert rows[i-1].count(old)==1,(i,old)
        rows[i-1]=rows[i-1].replace(old,new)
    if compact:
        chosen=literals|extra if guarded else literals
        for n,(uses,s)in chosen.items():
            for i in set(uses):
                assert rows[i-1].count(s)==uses.count(i)
                rows[i-1]=rows[i-1].replace(s,n)
        sub(7947,'imprint=','imprint,'+','.join(chosen)+'=')
        sub(7947,'\n',','+','.join(v for _,v in chosen.values())+'\n')
    if a=='local':return ''.join(rows)
    if a=='carry':
        sub(2964,"return''","return scope")
        return ''.join(rows)
    if a=='always':
        sub(8088,'and not events and self.chosen and not limit and','and')
        return ''.join(rows)
    if 's'in a or 'b'in a:
        sub(2935,"mandate=''","mandate,recipient='',r'"+recipient+"'")
    if 's'in a:sub(2950,"or s in(","or "+("getattr(self,'price_hold',False)and "if guarded else "")+"re.fullmatch(self.recipient,s)or s in(")
    if 'b'in a:sub(2280,'and not re.fullmatch','and not re.fullmatch(self.recipient,x)and not re.fullmatch')
    if 'p'in a:
        sub(8156,'or literal):',"or literal or topic and direct and not self.process and instruction=='i will pay myself'):")
    if 'r'in a:
        sub(8088,'not events and self.chosen',"(not events and self.chosen or events and not self.process and instruction=='i will pay myself'and full(r'(please )?(buy|order) '+Runtime.order_pattern(self),brief))")
    return ''.join(rows)
def build(a):
    if a in controls:return (F/f'agent_{a}.py').read_text()
    assert a in arms
    return program(a)
def restore(line):
    for name,(uses,s)in (literals|extra).items():line=line.replace(name,s)
    return line
def proof(arm='local'):
    raw=program(arm)
    chosen=literals if arm=='local' else literals|extra
    node=ast.parse(raw)
    binding,=[n for n in ast.walk(node)if isinstance(n,ast.Assign)and n.lineno==7947]
    values={}
    for name in reversed(chosen):
        assert binding.targets[0].elts.pop().id==name
        values[name]=binding.value.elts.pop()
    used={k:[]for k in values}
    class Inline(ast.NodeTransformer):
        def visit_Name(self,n):
            if n.id in values:
                assert isinstance(n.ctx,ast.Load)
                used[n.id].append(n.lineno)
                return values[n.id]
            return n
    assert ast.dump(Inline().visit(node))==ast.dump(ast.parse(base))
    assert {k:sorted(v)for k,v in used.items()}=={k:v[0]for k,v in chosen.items()}
    for a in arms[1:]:
        r=program(a).splitlines(keepends=True)
        for i in {i for uses,_ in (literals|extra).values()for i in uses}:r[i-1]=restore(r[i-1])
        r[7946]=lines[7946]
        assert ''.join(r)==program(a,False)
    return 899893-len(raw.encode())
def describe(a):
    s=build(a)
    return dict(bytes=len(s.encode()),sha256=H(s),room=899999-len(s.encode()))
if __name__=='__main__':
    root=Path(sys.argv[1])
    assert (F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()==base.encode()or '--archive'in sys.argv
    (root/'arms').mkdir(parents=True,exist_ok=True)
    records={a:describe(a)for a in controls+arms}
    for a in arms:print(a,records[a]['room'],flush=True)
    for a,v in records.items():
        assert v['room']>=0
        (root/f'arms/{a}.py').write_text(build(a))
    (root/'sources.json').write_text(json.dumps(dict(control=pin,trials=records),sort_keys=True))
    print('Saved',proof(),proof('reuse'))
