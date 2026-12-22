"""Measure whether a verified final refusal can avoid extra model turns after an excessive quote."""
from pathlib import Path
import runpy,sys,ast,json
J=Path(__file__).resolve().parent
T=runpy.run_path(str(J/'trials-Codex.py'))
read,sha=T['read'],T['sha']
def finish(s):
    k="(?: now)?[.!]?',self.checkout_terms.strip(),_i)"
    return T['replace'](s,k,k.replace('?[.!]','?(?: if .+)?[.!]'))
def smaller(s):
    assert 'live'not in [x.id for x in ast.walk(ast.parse(s)) if isinstance(x,ast.Name)and 7917<=x.lineno<8321]
    a,b=s.index('    def note_reply('),s.index('    def take_heard(')
    assert s[a:b].count('capped')==6
    return s[:a]+s[a:b].replace('capped','live')+s[b:]
def build(raw):
    variants=T['variants'](raw)
    return dict(stop=finish(variants['base107']),fast=finish(variants['wide']),both=finish(smaller(variants['bundle'])),live=smaller(variants['minimal']))
def generate(q,path):
    meta=read(q/'meta.json')
    b=path.read_bytes()
    def outside(s):
        tree=ast.parse(s)
        for f in ast.walk(tree):
            if isinstance(f,ast.FunctionDef)and f.name in ('note_reply','cap_stop'):f.body=[]
        return ast.dump(tree)
    ref=outside(b)
    for arm,s in build(b).items():
        raw=s.encode()
        assert len(raw)<900000 and outside(s)==ref
        compile(s,'agent.py','exec')
        meta[arm]=dict(bytes=len(raw),sha256=sha(raw),room=899999-len(raw))
        p=q/f'arms/{arm}.py'
        if p.exists():assert p.read_bytes()==raw
        else:p.write_bytes(raw)
        print(arm,meta[arm],flush=True)
    (q/'meta.json').write_text(json.dumps(meta,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':generate(Path(sys.argv[1]),Path(sys.argv[2])if len(sys.argv)>2 else T['F']/'agent_v107.py')
