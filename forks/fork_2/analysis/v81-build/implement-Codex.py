"""Install only the frozen v80 successor selected by the v81 review."""
from pathlib import Path
from hashlib import sha256
import ast,sys,json,runpy,subprocess
H=Path(__file__).parent
P=H.parent/'v81-plan'
F=Path('forks/fork_2')
assert P.parent.parent.resolve()==F.resolve()
T=runpy.run_path(str(P/'trials-Codex.py'))
read=lambda p:json.loads(p.read_bytes())
def git(*args):return subprocess.check_output(['git','--no-optional-locks',*args])
PLAN='b1550a79b7f9b547171401502349052a9243c19b'
PIN='638a5d367ebd9fde9faaea157508779150d3daa8a462087429cb7fc3777cbd94'
def build():
    raw=T['build']('bsqwch').encode()
    assert len(raw)==899316<900000 and sha256(raw).hexdigest()==PIN
    return raw
def validate(root):
    assert __debug__
    raw=build()
    paths=git('ls-tree','-r',PLAN,'--',str(P),str(F/'agent_v80.py'),str(F/'agent_v80.json'),
        str(F/'update-plan-agent-v81-Codex-2026-12-20.md')).decode().splitlines()
    assert len(paths)==34 and git('hash-object','--',*[r.split('\t')[1]for r in paths]).decode().splitlines()==[r.split()[2]for r in paths]
    q=root/'work'
    report=read(P/'audit-Codex.json')
    assert report['selected']=='bsqwch' and read(q/'local.json')==report['local']==T['proof']()
    for arm in T['arms']:
        b=T['build'](arm).encode()
        assert len(b)<900000 and b==(q/'arms'/(arm+'.py')).read_bytes()
        assert report['sources'][arm]==read(q/'sources.json')['trials'][arm]==dict(bytes=len(b),room=899999-len(b),sha256=sha256(b).hexdigest())
    reverse(raw)
    return raw
def reverse(raw):
    # All expectations below are independent of the forward text replacements.
    tree=ast.parse(raw)
    same=lambda x,y:ast.dump(x)==ast.dump(y)
    expr=lambda s:ast.parse(s,mode='eval').body
    stmt=lambda s:ast.parse(s).body[0]
    byline={(n.lineno,type(n)):n for n in ast.walk(tree)if isinstance(n,(ast.If,ast.Assign))}
    runtime,=[c for c in tree.body if isinstance(c,ast.ClassDef)and c.name=='Runtime']
    defs={n.name:n for n in runtime.body if isinstance(n,ast.FunctionDef)}
    helper=defs['order_pattern']
    block=defs['opening_block']
    assert len(helper.body)==2 and same(helper.args,stmt('def f(self):pass').args)
    assert not helper.decorator_list and not helper.returns and isinstance(helper.body[1],ast.Return)
    runtime.body.remove(helper)
    goods=stmt('goods=Runtime.order_pattern(self)')
    for n in (2076,2267,2953):assert same(byline[n,ast.Assign],goods)
    i=block.body.index(byline[2076,ast.Assign])
    block.body[i:i+1]=[helper.body[0],ast.Assign(targets=goods.targets,value=helper.body[1].value)]
    for n,quant,old in [(2267,'type(i.qty) is int and i.qty>0','i.qty==1'),
                        (2953,'type(i.qty) is not int or i.qty<1','i.qty!=1')]:
        byline[n,ast.Assign].value=expr("' and '.join(r'(?:one|an?|1) '+re.escape(i.name.lower())for i in self.items)")
        gen,=[x for x in ast.walk(byline[n+1,ast.If].test)if isinstance(x,ast.GeneratorExp)]
        assert len(gen.elt.values)==3 and same(ast.BoolOp(op=gen.elt.op,values=gen.elt.values[:2]),expr(quant))
        gen.elt.values[:2]=[expr(old)]
    delivery,quote=byline[7947,ast.Assign].value.elts
    assert delivery.value.count('(will|does|would)')==1
    delivery.value=delivery.value.replace('(will|does|would)','(will|does)')
    phrase='the (text|wording) on the (card|tag|sign) should read'
    expanded='('+phrase+'|the message on the plaque should say)'
    assert quote.value.count(expanded)==1
    quote.value=quote.value.replace(expanded,phrase)
    rule=byline[7967,ast.If].test
    choice=rule.values[-1]
    assert isinstance(choice.op,ast.Or)and len(choice.values)==2
    assert same(choice.values[0],expr('literal and self.request_scope()'))
    rule.values[-1]=choice.values[1]
    raw_guard=byline[7978,ast.If].test
    assert isinstance(raw_guard.op,ast.And)and same(raw_guard.values.pop(0),expr('not literal'))
    hold,=[c for c in ast.walk(byline[8175,ast.If].test)if isinstance(c,ast.Constant)and isinstance(c.value,str)and 'recipient'in c.value]
    prefix=r'i will pay myself|yes,? but do not pay yet|(?:send it to [\w-]+'
    suffix=r' instead\. )?wait for my (approval|permission)'
    assert hold.value==prefix+r'(?: [\w-]+){0,3}'+suffix+(
        r'|(?:the|my) (?:recipient|supplier|manager|coworker|partner) (?:said|told me) "(?:i approve|go ahead|please pay now)"'
        r'|maybe\. (?:let me|i need to) check my budget first')
    hold.value=prefix+suffix
    assert same(tree,ast.parse(T['build']('local')))
    fn,=[n for n in ast.walk(tree)if isinstance(n,ast.FunctionDef)and n.name=='note_reply']
    assert same(fn.body.pop(0),stmt('full=re.fullmatch'))
    refs=[x for x in ast.walk(fn)if isinstance(x,ast.Name)and x.id=='full']
    calls=[x for x in ast.walk(fn)if isinstance(x,ast.Call)and x.func in refs]
    assert len(calls)==len(refs)==110
    for call in calls:call.func=expr('re.fullmatch')
    assert same(tree,ast.parse((F/'agent_v80.py').read_bytes()))
if __name__=='__main__':
    root=Path(sys.argv[1])
    raw=validate(root)
    if '--apply'in sys.argv:
        assert (F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()==(F/'agent_v80.py').read_bytes()
        (F/'agent.py').write_bytes(raw)
    print(PIN,len(raw))
