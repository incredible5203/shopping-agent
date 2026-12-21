"""Reconstruct the approved v99 bytes from the numbered v98 file without running the plan constructor."""
from pathlib import Path
from hashlib import sha256
from subprocess import check_output
from collections import Counter
import ast,io,tokenize,sys,json
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
A=J.parent
F=A.parent
PLAN='532bef3daee32c4ae4069e34243b1a3fccf4a94d'
BASE='f96155de47f93d79647521846282b5f08667304ac503afa325f0743f35e1e4fa'
PLANNED='c4ddbfdb924d19cc1cebcd6d3849eb3ec95219ed0f210c8263ab26975b653311'
PIN='8310c5e64abaf87980747c6cc0c79693f96769e4148ec0b0a542e3e5d8d5345a'
META=dict(sha256=PIN,bytes=899924,room=75)
sha=lambda raw:sha256(raw).hexdigest()
read=lambda f:json.loads(f.read_bytes())
git=lambda *args:check_output(['git',*map(str,args)])
aliases={'_rxall':'_a','_rspl':'_r','_esc':'_e','_sub':'_u'}
def replace_names(raw,table):
    rows=raw.splitlines(True)
    edits=[]
    for t in tokenize.tokenize(io.BytesIO(raw).readline):
        if t.type!=tokenize.NAME:continue
        assert t.string not in table.values()
        if t.string in table:edits.append((t.start,t.string,table[t.string]))
    for (ln,col),old,new in reversed(edits):
        row=rows[ln-1].decode()
        assert row[col:col+len(old)]==old
        rows[ln-1]=(row[:col]+new+row[col+len(old):]).encode()
    return b''.join(rows)
def build():
    assert sys.version_info[:2]==(3,12)and sys.flags.isolated and __debug__
    p=A/'v99-plan'
    for f in (F/'agent_v98.py',F/'agent_v98.json',F/'update-plan-agent-v99-Codex-2026-12-21.md',p/'verified-Codex.json',p/'contrast-Codex.json',p/'trials-Codex.py'):
        assert git('show',PLAN+':'+str(f))==f.read_bytes()
    base=(F/'agent_v98.py').read_bytes()
    assert len(base)==899765 and sha(base)==BASE
    plan=read(p/'verified-Codex.json')
    pins=read(p/'contrast-Codex.json')['programs']
    assert plan['selected']=='carry' and plan['program']==pins['carry']==dict(bytes=899824,room=175,sha256=PLANNED)
    short=replace_names(base,aliases)
    back={v:k for k,v in aliases.items()}
    assert len(short)==899165 and sha(short)==pins['rename']['sha256'] and replace_names(short,back)==base
    rows=short.decode().splitlines(True)
    assert rows[8005].startswith('            if not literal and _s(')
    assert 'cart_rule' in rows[8221] and 'if fixed or edit or pause' in rows[8224]
    price="""                if p[1]and(m:=full(yes_cap,instruction)):
                    self.cart_rule=turn,True
                    self.pay_term=min(active,(int(m[2]),m[1]in('under','less than')),key=lambda z:(z[0],not z[1]))
"""
    fixed=r"""                fixed=fixed or p[1]and full(r'pay for the items already there\. do not add anything|use only the items in (the|my) (basket|cart)\. do not put anything else in it',instruction)
"""
    printed=r"""            printed=direct and topic and asking and not(events or self.process)and _ga(self,'delivery_turn',-1)==turn-1 and full(imprint+r'\. i (approve (this|my) order|separately approve payment)\. (please|you may) pay now',instruction)
"""
    rows[8224]=price+rows[8224]
    assert sha(''.join(rows).encode())==pins['link']['sha256']
    rows[8222]=fixed+rows[8222]
    rows[8005]=printed+rows[8005].replace('not literal and','not(literal or printed)and',1)
    raw=''.join(rows).encode()
    assert sha(raw)==PLANNED
    # Later answers can supersede an authorization or detach its price.
    # Limit the exception to the last available buyer message.
    assert raw.count(b'printed=direct and topic')==1
    raw=raw.replace(b'printed=direct and topic',b'printed=direct and topic and turn==self.msg_limit')
    assert sha(raw)=='ca8d95e8178c08c39e057c01d44acccc410915080775af89738874728076ea3d'
    # Require the explicit article used by inscription at price restoration.
    # An opening basket condition needs independent permission.
    rows=raw.decode().splitlines(True)
    rows[8005]=rows[8005].replace('and full(imprint+',r"""and not _s(r'\b(cart|basket)\b',brief)and _s(r'" on (my|the) ',instruction)and full(imprint+""")
    raw=''.join(rows).encode()
    assert len(raw)==META['bytes']and sha(raw)==PIN
    def parse(data):
        t=ast.parse(data)
        fn,=[n for n in ast.walk(t)if isinstance(n,ast.FunctionDef)and n.name=='note_reply']
        return t,fn
    old,src=parse(base)
    tree,new=parse(replace_names(raw,back))
    assert ast.dump(src)!=ast.dump(new)
    new.body=src.body
    assert ast.dump(tree)==ast.dump(old)
    assert not any(t.type==tokenize.COMMENT for t in tokenize.tokenize(io.BytesIO(raw).readline))
    compile(raw,'agent.py','exec')
    return raw
if __name__=='__main__':
    q=Path(sys.argv[1])
    raw=build()
    path=q/'arms/carry99.py'
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():assert path.read_bytes()==raw
    else:path.write_bytes(raw)
    if '--install'in sys.argv:
        assert not (F/'agent_v99.py').exists()
        current=(F/'agent.py').read_bytes()
        assert sha(current)==BASE and current==(F/'dist/agent.py').read_bytes()
        (F/'agent.py').write_bytes(raw)
    print(PIN,len(raw))
