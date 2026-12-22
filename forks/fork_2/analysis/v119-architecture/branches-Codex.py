"""Disposable interventions on the actual merchant path. No network or edits to installed sources."""
import hashlib, json, runpy, sys
from pathlib import Path
from multiprocessing import get_context
K=Path(__file__).resolve().parent
P=K.parent/'v119-plan'
T=runpy.run_path(str(P/'trials-Codex.py'))
one=T['one']
def intervene(s,flags):
    # Reuse the production authentication, scheduled-order and copy checks.
    mark="            waived=_ga(self,'waived_swap',None)==self.cart_at"
    if 'sync' in flags:
        s=one(s,mark,r"""            if eligible and self.cancelled_order==txt and fm(r'(please )?(cancel|abort|stop|call off) (my |this |the )?(order|purchase)',msg):self.cart_pause=True
"""+mark)
    if 'blind' in flags:
        # Deliberately wrong. A payment refusal is not necessarily an edit refusal.
        s=one(s,"if(self.mandate=='stop'or self.held_grant or","if(self.cancelled_order or self.mandate=='stop'or self.held_grant or")
    if 'normalize' in flags:
        s=one(s,"msg if recent and fm(cx,msg)else txt,_i)and not _s(","msg if recent and fm(cx,msg)or fm(r'(please )?(cancel|abort|stop|call off) (my |this |the )?(order|purchase)',msg)else txt,_i)and not _s(")
        s=one(s,r"(?:cancel|stop|abort|withdraw|revoke)\b" + '",txt,_i):',r"(?:cancel|stop|abort|withdraw|revoke)\b"+'",msg,_i):')
    if 'literal' in flags:
        # Do not let a literal announcement erase an earlier hold or price. Do not invent a grant.
        a="if marked and (_ga(self,'grant_note',None)==(tn-1,self.cart_at)or _ga(self,'swap_at',None)==(tn-1,self.cart_at)and waiting(tn))and(m:=fm("
        s=one(s,a,"if (marked or eligible and src and (ban or self.cancelled_order))and(m:=fm(")
        s=one(s,"                self.copy_left=3 if m[1]", "                if ban:self.mandate=ban\n                self.copy_left=3 if m[1]")
    if 'limit' in flags:
        s=one(s,mark,r"""            if eligible and lim and self.pay_term is None and fm(r'(yes,? )?go ahead|i (approve|authorize this purchase)|please (wait|pay now)|i am (still )?deciding',msg):self.pay_term=lim
"""+mark)
    if 'restart' in flags:
        s=one(s,mark,r"""            if eligible and self.cancelled_order and fm(r'(please )?prepare (the|my) (basket|cart) only',msg):
                self.cancelled_order=''
                self.cart_pause=False
                self.mandate='hold'
"""+mark)
    return s
ARMS=['base','joined','control_sync','blind','sync','normalize','literal','limit','sync_normalize','sync_normalize_literal_limit','sync_normalize_literal_limit_restart']
def generate(q):
    T['main'](q,'joined')
    meta=json.loads((q/'meta.json').read_text())
    for arm in ARMS[2:]:
        src=(q/'arms'/('base.py' if arm.startswith('control') else 'joined.py')).read_text()
        b=intervene(src,arm.split('_')).encode()
        compile(b,'trial.py','exec')
        (q/'arms'/f'{arm}.py').write_bytes(b)
        meta[arm]=dict(sha256=hashlib.sha256(b).hexdigest(),bytes=len(b),room=899999-len(b))
    (q/'meta.json').write_text(json.dumps(meta,sort_keys=True,indent=1)+'\n')
def evaluate(arm):
    M['run'](q,out,arm)
    if arm not in ('base','joined','blind'):R['run'](q,out,arm)
if __name__=='__main__':
    q,out=map(Path,sys.argv[1:3])
    out.mkdir(exist_ok=True,parents=True)
    generate(q)
    M=runpy.run_path(str(P/'panels-Codex.py'))
    R=runpy.run_path(str(P/'revisions-Codex.py'))
    records=M['E']['groups']()
    M['E']['groups']=lambda:records
    evaluate('base')
    with get_context('fork').Pool(4)as pool:pool.map(evaluate,ARMS[1:],chunksize=1)
