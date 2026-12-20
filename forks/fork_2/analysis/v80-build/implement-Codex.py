"""Install only the frozen v79 successor selected by the v80 review."""
from pathlib import Path
from hashlib import sha256
import ast,sys,json,runpy,subprocess
H=Path(__file__).parent
P=H.parent/'v80-plan'
F=Path('forks/fork_2')
assert P.parent.parent.resolve()==F.resolve()
T=runpy.run_path(str(P/'trials-Codex.py'))
read=lambda p:json.loads(p.read_bytes())
def git(*args):return subprocess.check_output(['git','--no-optional-locks',*args])
PLAN='01050fdab4cba1efac89506c1600a5bdecf76e7d'
PIN='7628e9763fd3389ec495c692073c552db9cbc91fee3fa50aa24188f0ff381541'
def build():
    raw=T['build']('ftnvp').encode()
    assert len(raw)==899871<900000 and sha256(raw).hexdigest()==PIN
    return raw
def validate(root):
    assert __debug__
    raw=build()
    paths=git('ls-tree','-r',PLAN,'--',str(P),str(F/'agent_v79.py'),str(F/'agent_v79.json'),
        str(F/'update-plan-agent-v80-Codex-2026-12-20.md')).decode().splitlines()
    assert len(paths)==30 and git('hash-object','--',*[r.split('\t')[1]for r in paths]).decode().splitlines()==[r.split()[2]for r in paths]
    q=root/'work'
    report=read(P/'audit-Codex.json')
    assert report['selected']=='ftnvp' and read(q/'layout.json')==report['layout']==T['proof']()
    for arm in T['arms']:
        b=T['build'](arm).encode()
        assert len(b)<900000 and b==(q/'arms'/(arm+'.py')).read_bytes()
        assert report['sources'][arm]==read(q/'sources.json')['trials'][arm]==dict(bytes=len(b),room=899999-len(b),sha256=sha256(b).hexdigest())
    # Verify a reverse transformation independently from the forward generator.
    layout=T['build']('layout')
    tree=ast.parse(raw)
    def single(kind,where):
        item,=[node for node in ast.walk(tree)if isinstance(node,kind) and where(node)]
        return item
    same=lambda a,b:ast.dump(a)==ast.dump(b)
    fn=single(ast.FunctionDef,lambda x:x.name=='note_reply')
    def stmt(text):return ast.parse(text).body[0]
    def assignment(line):return single(ast.Assign,lambda x:x.lineno==line)
    fee,quote=assignment(7944).value.elts
    branch='|what is (the )?(shipping|delivery|postage) (fee|cost)'
    text='|the (text|wording) on the (card|tag|sign) should read "[^"]{1,160}"'
    assert fee.value.count(branch)==1 and quote.value.endswith(text)
    fee.value=fee.value.replace(branch,'')
    quote.value=quote.value.removesuffix(text)
    receipt="direct or answer in ({'data':{'reply':words}},{'reply':{'reply':words}})"
    pattern="r'yes,? if the total is (under|less than|at most|up to) ([0-9]{1,9}) us cents'"
    for line,old,new in [(7945,'past=self.shopper_words','past,received=self.shopper_words,'+receipt),
                         (7948,'limit=self.mandate','limit,yes_cap=self.mandate,'+pattern)]:
        node=assignment(line)
        assert same(node,stmt(new))
        node.targets,node.value=stmt(old).targets,stmt(old).value
    renew,=[x for x in fn.body if x.lineno==8171]
    expected=stmt(r"""if getattr(self,'delivery_turn',-1)==self.msg_used-1:
    if self.reply_failed or (received and topic and (literal or re.fullmatch(delivery,instruction) or (direct and re.fullmatch(r'i will pay myself|yes,? but do not pay yet|(?:send it to [\w-]+ instead\. )?wait for my (approval|permission)',instruction)))):
        self.delivery_turn=self.msg_used
    elif direct and topic and not self.pay_term and instruction in ('go ahead','i approve','please pay now','you may pay now'):
        self.pay_term=self.delivery_term
    elif direct and topic and not self.pay_term and (m:=re.fullmatch(yes_cap,instruction)):
        cap=int(m[2]),m[1] in ('under','less than')
        self.pay_term=min(self.delivery_term or cap,cap,key=lambda z:(z[0],not z[1]))""")
    assert same(renew,expected)
    target=renew.body[0]
    target.orelse[0].orelse=[]
    target.test.values[1].values[0]=ast.Name(id='direct',ctx=ast.Load())
    target.test.values[1].values[2].values.pop()
    class Expand(ast.NodeTransformer):
        def visit_Name(self,n):
            if n.id=='received':
                assert n.lineno in (7966,8152,8158)
                return ast.parse(receipt,mode='eval').body
            if n.id=='yes_cap':
                assert n.lineno==8164
                return ast.parse(pattern,mode='eval').body
            return n
    Expand().visit(fn)
    assert same(tree,ast.parse(layout))
    return raw
if __name__=='__main__':
    root=Path(sys.argv[1])
    raw=validate(root)
    if '--apply'in sys.argv:
        assert (F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()==(F/'agent_v79.py').read_bytes()
        (F/'agent.py').write_bytes(raw)
    print(PIN,len(raw))
