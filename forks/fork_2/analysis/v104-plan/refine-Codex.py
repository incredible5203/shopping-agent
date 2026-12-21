"""Recheck explicit seller proof after a conditional edit. Keep a distinct second comparison."""
from pathlib import Path
import runpy,sys,json
J=Path(__file__).resolve().parent
T=runpy.run_path(str(J/'trials-Codex.py'))
read,sha=T['read'],T['sha']
def variants(programs):
    def one(s,a,b):
        assert s.count(a)==1
        return s.replace(a,b)
    def proof(s):
        s=one(s,'self.pay_term=active;self.free_due=True','self.pay_term=active;self.free_due=True;self.fee_turn=turn')
        return one(s,"""            if not write:
                self.free_seen=receipt if self.free_shipping(body)else None
            if session or not write:""","""            limited=_ga(self,'fee_turn',-1)==self.msg_used
            if not write or limited:
                self.free_seen=receipt if self.free_shipping(body)else None
                if limited and not self.free_seen:self.cart_pause=True
            if session or not write or limited:""")
    def protect(s):
        return one(s,"all(_b(x,dict)and x.get('item_id')in self.rows","all(_b(x,dict)and _b(x.get('item_id'),str)and x.get('item_id')in self.rows")
    def held(s):
        return one(s,'self.pay_term=active;self.free_due=True','self.pay_term=active')
    return dict(base103=programs['base103'],proof=proof(programs['evidence']),solid=proof(protect(programs['target'])),
        limited=held(protect(programs['target'])),combined=proof(programs['joined']),snapshot=protect(programs['track']))
def build(q):
    catalog=read(q.parent/'meta.json')
    programs={k:(q.parent/'arms'/(k+'.py')).read_text()for k in catalog}
    assert all(sha(s.encode())==catalog[k]['sha256']for k,s in programs.items())
    (q/'arms').mkdir(parents=True,exist_ok=True)
    meta={}
    for arm,s in variants(programs).items():
        raw=s.encode()
        assert len(raw)<900000
        target=q/f'arms/{arm}.py'
        if target.exists():assert target.read_bytes()==raw
        else:target.write_bytes(raw)
        meta[arm]=dict(bytes=len(raw),sha256=sha(raw),room=899999-len(raw))
    (q/'meta.json').write_text(json.dumps(meta,sort_keys=True,indent=1)+'\n')
    print(meta)
if __name__=='__main__':build(Path(sys.argv[1]))
