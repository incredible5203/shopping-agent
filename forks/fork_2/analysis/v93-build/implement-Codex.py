"""Rebuild the approved v93 bytes from the numbered v92 source and reverse each change."""
from pathlib import Path
from hashlib import sha256
from subprocess import check_output
import ast,sys,runpy,json
if not __debug__ or not sys.flags.isolated:raise SystemExit('Use python3 -IB')
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
F=J.parent.parent
E=J.parent/'v93-plan'
PLAN='1744d6d93d9c33989af48a421c0fa22d96d4ed44'
BASE='70071c96a756b067338fc9e318a4d62bc0edf5850b05f415f0e3b5b5fd528514'
PIN='e8c0894680d649aa424eebbe171a8e832c500e3499890788caaf020ae27bf314'
def read(p):return json.loads(Path(p).read_bytes())
def git(*args):return check_output(['git',*map(str,args)])
def build():
    files=[E,F/'update-plan-agent-v93-Codex-2026-12-21.md',F/'agent.py',F/'dist/agent.py']
    records=git('ls-tree','-r',PLAN,'--',*files).decode().splitlines()
    assert len(records)==79
    stable=[r for r in records if r.split('\t')[1]not in map(str,files[2:])]
    assert git('hash-object','--',*[r.split('\t')[1]for r in stable]).decode().splitlines()==[r.split()[2]for r in stable]
    raw=(F/'agent_v92.py').read_bytes()
    assert all(git('show',PLAN+':'+str(p))==raw for p in files[2:])
    assert sha256(raw).hexdigest()==BASE and len(raw)==899911
    assert read(F/'agent_v92.json')['artifact']==dict(bytes=len(raw),sha256=BASE)
    t=runpy.run_path(str(E/'trials-Codex.py'))
    assert t['proof']()==read(E/'sources-Codex.json')
    # Assemble the two operations independently of the selected build function.
    old=raw.decode()
    code=t['compact'](old).splitlines(True)
    pos=8195
    assert code[pos].strip()=='if self.cart_lines:' and 'self.note_exclusions(words)'in code[pos+1]
    code[pos:pos]=[t[k]for k in ('guard','pause','price')]
    source=''.join(code)
    assert source==t['build']('guard93')==t['compact'](t['apply'](old,'guard93'))
    new=source.encode()
    assert len(new)==899735 and sha256(new).hexdigest()==PIN
    assert code[7]=='from re import search as _scan\n'
    del code[pos:pos+3],code[7]
    assert ''.join(code).replace('_scan(','re.search(')==old
    tree=ast.parse(t['expand'](source))
    handler,=[f for f in ast.walk(tree)if isinstance(f,ast.FunctionDef)and f.name=='note_reply']
    node,=[n for n in ast.walk(handler)if isinstance(n,ast.If)and n.lineno==8195]
    assert [ast.unparse(b.targets[0])for b in node.body]==['self.cart_pause','self.pay_term']and not node.orelse
    parent,=[p for p in ast.walk(handler)if isinstance(getattr(p,'body',None),list)and node in p.body]
    parent.body.remove(node)
    assert ast.dump(tree)==ast.dump(ast.parse(old))
    compile(new,'agent.py','exec')
    return new
if __name__=='__main__':
    new=build()
    if sys.argv[1:]==['--install']:
        assert not any((F/n).exists()for n in ('agent_v93.py','agent_v93.json','dist/gate-v93.json'))
        assert (F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()==(F/'agent_v92.py').read_bytes()
        (F/'agent.py').write_bytes(new)
    else:assert not sys.argv[1:]
    print(len(new),PIN)
