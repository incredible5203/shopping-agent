"""Reproduce the v74 decision and the correction required by the independent basket panel."""
import runpy,sys,json,hashlib
from pathlib import Path
D=Path('forks/fork_2/analysis/v74-plan')
T=runpy.run_path(str(D/'trials-Codex.py'))
v73=T['base']
k=T['build']('k')
one=T['one']
assert hashlib.sha256(k.encode()).hexdigest()=='7d9936144ddd851a6715f57975123313d66266cfbae87a308ad33963606ba342'
def build():
    original=T['pack'](v73)
    short=T['pack'](v73,True)
    start="    def purchase_duty_hold("
    end="    def confirm_later("
    s=one(short,original[original.index(start):original.index(end)],k[k.index(start):k.index(end)])
    tag="            instruction=' '.join(words.lower().split()).rstrip('.!')"
    s=one(s,tag,tag+r"""
            if not self.process and direct and asking and instruction in ('yes','i approve')and not(self.pending_write or self.order_events or self.checkout_pending or self.checkout_quote_pending or self.env.kept or self.mandate or re.search(r'\b(?:code|phrase|signal|password)\b',self.request,re.I))and re.fullmatch(r'the (?:cart|basket|order) total is \d+ us cents[.] (?:may|can|shall|should) i place (?:the|your) order\?',text,re.I)and self.held_cart()and self.total_agrees(text,self.cart_total()):
                self.bill_grant=self.step,self.msg_used,self.cart_at,self.approval_context()""")
    mark="                return'the current checkout has no required shopper consent'\n            return''"
    return one(s,mark,"""                if not getattr(self,'bill_grant',None)or self.bill_grant!=(self.step,self.msg_used,self.cart_at,self.approval_context()):
                    return'the current checkout has no required shopper consent'
            return''""")
def write(root):
    folder=root/'arms'
    folder.mkdir(exist_ok=True,parents=True)
    pack=T['pack']
    T['T']['layout'].__globals__['pack']=lambda s:pack(s,True)
    proof=T['T']['layout'](v73)
    data={'control':T['pin'],'trials':{}}
    for arm,source in [('v73',v73),('original',k),('k',build())]:
        compile(source,'agent.py','exec')
        raw=source.encode()
        assert len(raw)<900000
        (folder/(arm+'.py')).write_bytes(raw)
        data['trials'][arm]=dict(sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw),room=899999-len(raw))
    (root/'sources.json').write_text(json.dumps(data,sort_keys=True))
    (root/'layout.json').write_text(json.dumps(proof,sort_keys=True))
    print(json.dumps(data['trials']['k']))
if __name__=='__main__':write(Path(sys.argv[1]))
