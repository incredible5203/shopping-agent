"""Restrict a terminal response to an already held conditional denial or unsigned question."""
from pathlib import Path
import runpy,sys,json,ast
J=Path(__file__).resolve().parent
R=runpy.run_path(str(J/'recheck-Codex.py'))
T=R['T']
def add(s):
    old='if full(PAY_VETO,held.strip(),_i)and('
    more=r"""turn==self.msg_limit==1 and _n(self.process)==1 and not(self.process[0].get('conditional')or self.checkout_pending or self.checkout_quote_pending)and _mt(r"\s*(?:(?:please )?(?:do not|don'?t|never)|(?:can|could|will|would) you) (?:pay|buy|check out)\b.*\b(?:if|provided)\b",held,_i)"""
    return T['replace'](s,old,'if (full(PAY_VETO,held.strip(),_i)or '+more+')and(')
def generate(root):
    meta=T['read'](root/'meta.json')
    for arm,source in [('end','phrase'),('close','guard')]:
        raw=(root/f'arms/{source}.py').read_bytes()
        assert T['sha'](raw)==meta[source]['sha256']
        data=add(raw.decode()).encode()
        assert len(data)<900000,len(data)
        compile(data,'agent.py','exec')
        p=root/f'arms/{arm}.py'
        if p.exists():assert p.read_bytes()==data
        else:p.write_bytes(data)
        meta[arm]=dict(bytes=len(data),sha256=T['sha'](data),room=899999-len(data))
        print(arm,meta[arm],flush=True)
    (root/'meta.json').write_text(json.dumps(meta,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':generate(Path(sys.argv[1]))
