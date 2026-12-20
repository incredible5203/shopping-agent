"""Install only the frozen v81 successor selected by the v82 review."""
from pathlib import Path
from hashlib import sha256
import ast,sys,json,runpy,subprocess
H=Path(__file__).parent
P=H.parent/'v82-plan'
F=Path('forks/fork_2')
assert P.parent.parent.resolve()==F.resolve()
T=runpy.run_path(str(P/'trials-Codex.py'))
read=lambda p:json.loads(p.read_bytes())
def git(*args):return subprocess.check_output(['git','--no-optional-locks',*args])
PLAN='ae392945cd87feffd733e540837bcd77a9ee0c7b'
PIN='384ae60e6ea76195ab0d2a1197cedf7df66e9c52d417d46ad7e0c370016ddbc6'
def build():
    raw=T['build']('scoped').encode()
    assert len(raw)==899989<900000 and sha256(raw).hexdigest()==PIN
    return raw
def validate(root):
    assert __debug__
    raw=build()
    paths=git('ls-tree','-r',PLAN,'--',str(P),str(F/'agent_v81.py'),str(F/'agent_v81.json'),
        str(F/'update-plan-agent-v82-Codex-2026-12-20.md')).decode().splitlines()
    assert len(paths)==35 and git('hash-object','--',*[r.split('\t')[1]for r in paths]).decode().splitlines()==[r.split()[2]for r in paths]
    q=root/'work'
    report=read(P/'audit-Codex.json')
    assert report['selected']=='scoped' and read(q/'local.json')==report['local']==T['proof']()
    for arm in T['arms']:
        b=T['build'](arm).encode()
        assert len(b)<900000 and b==(q/'arms'/(arm+'.py')).read_bytes()
        assert report['sources'][arm]==read(q/'sources.json')['trials'][arm]==dict(bytes=len(b),room=899999-len(b),sha256=sha256(b).hexdigest())
    reverse(raw)
    return raw
def reverse(raw):
    # Check the AST independently of the generator, then restore the frozen module.
    tree=ast.parse(raw)
    same=lambda a,b:ast.dump(a)==ast.dump(b)
    value=lambda s:ast.parse(s,mode='eval').body
    stmt=lambda s:ast.parse(s).body[0]
    method,=[n for n in ast.walk(tree)if isinstance(n,ast.FunctionDef)and n.name=='note_reply']
    nodes={(n.lineno,type(n)):n for n in ast.walk(tree)if isinstance(n,(ast.If,ast.Assign))}
    test=lambda line:nodes[line,ast.If].test
    bind=method.body[2]
    fields="('sender','role','speaker','author','from_role')"
    assert same(bind,stmt("turn,events,answer,actors=self.msg_used,self.order_events,_obs(reply),"+fields))
    method.body[2]=stmt('turn,events,answer=self.msg_used,self.order_events,_obs(reply)')
    delivery=nodes[7947,ast.Assign].value.elts[0]
    prefix='(how much will it cost to ship|how much (does|would) (shipping|delivery|postage) cost|how expensive is (shipping|delivery|postage)|can you tell me the (shipping|delivery|postage) fee|'
    assert delivery.value.startswith(prefix)
    delivery.value='('+delivery.value[len(prefix):]
    attr,=[n for n in test(8059).values if isinstance(n,ast.BoolOp)and isinstance(n.op,ast.Or)and same(n.values[0],value('active'))]
    assert same(attr.values.pop(),value("getattr(self,'delivery_turn',-1)==turn-1"))
    step=nodes[8062,ast.If]
    assert same(step,stmt("if getattr(self,'delivery_turn',-1)==turn-1:self.delivery_turn=turn"))
    nodes[8059,ast.If].body.remove(step)
    guard=test(8084).values[-1]
    assert isinstance(guard.op,ast.Or)
    assert same(guard.values.pop(0),value("""topic and '"' in self.cancelled_order and all(v.lower().startswith('cancel ') for v in past[:-1]) and full(delivery,instruction)"""))
    bridge=nodes[8175,ast.If]
    assert same(bridge,stmt("if self.reply_failed and getattr(self,'label_at',-1)==turn-1 and self.mandate=='hold': self.delivery_turn,self.delivery_term=turn,self.pay_term"))
    method.body.remove(bridge)
    check=nodes[8176,ast.If].body.pop(0)
    assert same(check,stmt("""if not self.reply_failed:
        known=received or isinstance(answer,dict) and answer.get('reply')==words and all(k=='reply' or k in actors and str(v).strip().lower() in ('buyer','customer','user') or k in ('sent','delivered','ok','success') and v is True for k,v in answer.items())"""))
    hold=test(8178).values[1]
    assert same(hold.values[-1].values.pop(0),value('not known'))
    hold.values.insert(0,value('received'))
    phrase=hold.values[-1].values[-1].values[-1].args[0]
    actor=r'[\w-]+(?: [\w-]+){0,2} (?:said|told me)'
    assert phrase.value.count(actor)==1
    phrase.value=phrase.value.replace(actor,'(?:recipient|supplier|manager|coworker|partner) (?:said|told me)')
    for pos in (8179,8180):
        assert same(test(pos).values[0],value('known'))
        test(pos).values[0]=value('direct')
    grant=test(8179).values[-1]
    assert isinstance(grant.op,ast.Or) and len(grant.values)==2
    assert same(grant.values[1],value(r"""full('(?:'+inscription+r')\. (?:i (?:(?:also )?approve (?:my|this) order|separately approve payment)\. )?(?:please|you may) pay now',instruction)"""))
    test(8179).values[-1]=grant.values[0]
    assert same(test(13142).values.pop(),value("""not (getattr(self,'checkout_blocked','') in ('Payment withheld','Conditional payment not verified') and self.msg_used and (getattr(self,'delivery_turn',-1)==self.msg_used or getattr(self,'pay_term',None)) and not (self.process or self.order_events or self.pending_write or self.checkout_pending or self.checkout_quote_pending or self.env.kept))"""))
    class Expand(ast.NodeTransformer):
        def visit_Name(self,n):
            return value(aliases[n.id])if n.id in aliases else n
    aliases={'actors':fields}
    assert sorted(n.lineno for n in ast.walk(method)if isinstance(n,ast.Name)and n.id=='actors')==[7907,7924,8202]
    Expand().visit(method)
    assert same(tree,ast.parse(T['build']('local')))
    method.body[2]=stmt('answer=_obs(reply)')
    aliases={'turn':'self.msg_used','events':'self.order_events'}
    for word,count in zip(aliases,[40,25]):
        names=[n for n in ast.walk(method)if isinstance(n,ast.Name)and n.id==word]
        assert len(names)==count and all(isinstance(n.ctx,ast.Load)for n in names)
    Expand().visit(method)
    assert same(tree,ast.parse((F/'agent_v81.py').read_bytes()))
if __name__=='__main__':
    root=Path(sys.argv[1])
    raw=validate(root)
    if '--apply'in sys.argv:
        assert (F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()==(F/'agent_v81.py').read_bytes()
        (F/'agent.py').write_bytes(raw)
    print(PIN,len(raw))
