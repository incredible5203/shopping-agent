"""Separate pre-edit observations from revocation after a conditional edit."""
from pathlib import Path
import runpy,sys,json
J=Path(__file__).resolve().parent
R=runpy.run_path(str(J/'refine-Codex.py'))
read,sha=R['read'],R['sha']
def variants(programs):
    def one(s,a,b):
        assert s.count(a)==1
        return s.replace(a,b)
    def earlier(s):
        s=one(s,'                if limited and not self.free_seen:self.cart_pause=True\n','')
        return one(s,'            if result is False:\n                if all(type(n)is int and n>0 for n in held.values()):',"""            if write and _ga(self,'fee_turn',-1)==self.msg_used and not(result and self.free_shipping(body)):self.cart_pause=True
            if result is False:
                if all(type(n)is int and n>0 for n in held.values()):""")
    def empty(s):
        s=one(s,"instruction)and(self.cart_view is not None or self.cart_lines):\n                self.pay_term=active;self.free_due=True","instruction):\n                self.pay_term=active;self.free_due=True")
        return one(s,'if not(self.current_view()and self.free_shipping(self.cart_view)):self.cart_pause=True','if (self.cart_view is not None or self.cart_lines)and not(self.current_view()and self.free_shipping(self.cart_view)):self.cart_pause=True')
    p=programs['solid']
    return dict(base103=programs['base103'],early=earlier(p),empty=empty(p),renew=empty(earlier(p)))
if __name__=='__main__':
    q=Path(sys.argv[1])
    v=q.parent/'phase2'
    programs={k:(v/'arms'/(k+'.py')).read_text()for k in read(v/'meta.json')}
    assert all(sha(s.encode())==read(v/'meta.json')[k]['sha256']for k,s in programs.items())
    (q/'arms').mkdir(parents=True,exist_ok=True)
    meta={}
    for arm,s in variants(programs).items():
        raw=s.encode()
        compile(raw,'trial.py','exec')
        assert len(raw)<900000
        target=q/f'arms/{arm}.py'
        if target.exists():assert target.read_bytes()==raw
        else:target.write_bytes(raw)
        meta[arm]=dict(bytes=len(raw),sha256=sha(raw),room=899999-len(raw))
    (q/'meta.json').write_text(json.dumps(meta,sort_keys=True,indent=1)+'\n')
    print(meta)
