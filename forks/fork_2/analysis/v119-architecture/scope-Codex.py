"""A bounded last-action restriction and a separate repair of missing explicit order duties."""
from pathlib import Path
import runpy,sys,json,hashlib
from multiprocessing import get_context
K=Path(__file__).resolve().parent
B=runpy.run_path(str(K/'branches-Codex.py'))
T,P,one=[B[k]for k in ('T','P','one')]
def source(s,features):
    if 'duty' in features:
        a="        self.mandate=self.request_scope()or('hold'if _ga(self,'price_hold',False)else'')"
        s=one(s,a,a+r"""
        if self.mandate=='hold'and not(self.process or self.forbidden or self.bound)and self.role('ask')and self.msg_limit and _n(self.items)==1 and _f(ORDER_HEAD+self.order_pattern()+r'(?: with [a-z]+: [\w-]+)?\. wait for my approval\.?',' '.join(self.request.lower().split())):
            self.read_process({'process':[dict(step='Ask me to approve the order.',when='order',messages=1)]})
            self.keep_messages()""")
    if 'stop' in features:
        a="            waived=_ga(self,'waived_swap',None)==self.cart_at"
        s=one(s,a,r"""            if eligible and fm(r'(please )?(cancel|abort|stop|call off) (my |this |the )?(order|purchase)',msg)and not _s(r'\b(reply|replies|text|wording|inscriptions?|messages?|answers?|print|write|engrave|tag|label|code|signal|phrase)\b',' '.join([req]+pr),_i):
                self.cancelled_order=txt[:300]
                self.cart_pause=True
"""+a)
    return s
ARMS=['stop','duty','stop_duty','joined_stop','joined_duty','joined_stop_duty']
def generate(q):
    meta=json.loads((q/'meta.json').read_text())
    for arm in ARMS:
        b=source((q/'arms'/('joined.py'if 'joined'in arm else 'compact.py')).read_text(),arm.split('_')).encode()
        compile(b,'trial.py','exec')
        (q/'arms'/f'{arm}.py').write_bytes(b)
        meta[arm]=dict(sha256=hashlib.sha256(b).hexdigest(),bytes=len(b),room=899999-len(b))
        print(arm,meta[arm],flush=True)
    (q/'meta.json').write_text(json.dumps(meta,sort_keys=True,indent=1)+'\n')
def run(arm):
    M['run'](q,out,arm)
    R['run'](q,out,arm)
if __name__=='__main__':
    q,out=map(Path,sys.argv[1:3])
    generate(q)
    M=runpy.run_path(str(P/'panels-Codex.py'))
    R=runpy.run_path(str(P/'revisions-Codex.py'))
    records=M['E']['groups']()
    M['E']['groups']=lambda:records
    with get_context('fork').Pool(4)as pool:pool.map(run,ARMS,chunksize=1)
    runpy.run_path(str(P/'timing-Codex.py'))['main'](q,out,*ARMS)
