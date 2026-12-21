"""Reconstruct the approved bytes independently and undo all source changes before installation."""
from pathlib import Path
from hashlib import sha256
from subprocess import check_output
import ast,json,runpy,sys
if not __debug__ or not sys.flags.isolated:raise SystemExit('Use python3 -IB')
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
F=J.parent.parent
E=J.parent/'v94-dependencies'
PLAN='658d16440ed1269f4c34561ae140e49cf8d1fe38'
BASE='e8c0894680d649aa424eebbe171a8e832c500e3499890788caaf020ae27bf314'
PIN='a4d6f9f76ed1ce111e801fd548cf30d5f03f83bec8e4e0fbf44269afbd4e57cc'
def read(p):return json.loads(Path(p).read_bytes())
def git(*args):return check_output(['git',*map(str,args)])
def build():
    files=[E,F/'update-plan-agent-v94-Codex-2026-12-21.md']
    records=git('ls-tree','-r',PLAN,'--',*files).decode().splitlines()
    assert len(records)==65
    assert git('hash-object','--',*[r.split('\t')[1]for r in records]).decode().splitlines()==[r.split()[2]for r in records]
    raw=(F/'agent_v93.py').read_bytes()
    assert all(git('show',PLAN+':'+str(F/k))==raw for k in ('agent_v93.py','agent.py','dist/agent.py'))
    assert sha256(raw).hexdigest()==BASE and len(raw)==899735
    assert read(F/'agent_v93.json')['artifact']==dict(bytes=len(raw),sha256=BASE)
    old=raw.decode()
    code=old.splitlines(True)
    first,rest=code[8195].split('and(m:=',1)
    fixed=first.split('not(self.process or events)and ',1)[1]
    code.insert(8201,"        if self.reply_failed and(p:=getattr(self,'cart_rule',None))and p[0]==turn-1:self.cart_rule=turn,p[1]\n")
    code[8198:8198]="""                self.cart_rule=turn,True
            elif eligible and active and(p:=getattr(self,'cart_rule',None))and p[0]==turn-1:
                edit=full(r'(please|you may) (edit|change) (my|the) (cart|basket) (only|and pay now)',instruction)
                if fixed or edit or self.same_instruction(instruction)or full(r'please wait|(please|you may) pay( now)?|i approve|go ahead',instruction):
                    self.cart_rule=turn,bool(fixed or p[1]and not edit)
                    if self.cart_rule[1]:self.cart_pause=True
                    if edit and edit[5]=='only'or instruction=='please wait'or self.same_instruction(instruction)and getattr(self,'delivery_turn',-1)==turn-1:self.delivery_turn,self.delivery_term=turn,active
                    self.pay_term=active
""".splitlines(True)
    code[8195:8196]=['            eligible=direct and topic and not events\n','            fixed=eligible and '+fixed+'\n','            if turn==1 and not self.process and fixed and(m:='+rest]
    imports='from re import findall as _rxall\nfrom re import fullmatch as _full\n'
    code.insert(7,imports)
    source=''.join(code)
    for name,repl,count in [('re.fullmatch(','_full(',91),('re.findall(','_rxall(',62)]:
        assert source.count(name)==count and repl not in old
        source=source.replace(name,repl)
    new=source.encode()
    assert len(new)==899872 and sha256(new).hexdigest()==PIN
    assert source==runpy.run_path(str(E/'trials-Codex.py'))['build']('linked94')
    reverted=source.replace(imports,'').replace('_rxall(','re.findall(').replace('_full(','re.fullmatch(').splitlines(True)
    del reverted[8211],reverted[8200:8208]
    reverted[8195:8198]=[first+'and(m:='+rest]
    assert ''.join(reverted)==old
    tree=ast.parse(source)
    handler,=[f for f in ast.walk(tree)if isinstance(f,ast.FunctionDef)and f.name=='note_reply']
    assert sorted(n.lineno for n in ast.walk(handler)if isinstance(n,ast.Attribute)and n.attr=='cart_rule'and isinstance(n.ctx,ast.Store))==[8203,8207,8214]
    compile(new,'agent.py','exec')
    return new
if __name__=='__main__':
    new=build()
    if sys.argv[1:]==['--install']:
        assert not any((F/n).exists()for n in ('agent_v94.py','agent_v94.json','dist/gate-v94.json'))
        assert (F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()==(F/'agent_v93.py').read_bytes()
        (F/'agent.py').write_bytes(new)
    else:assert not sys.argv[1:]
    print(len(new),PIN)
