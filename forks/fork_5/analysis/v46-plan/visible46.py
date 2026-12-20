"""Apply text already visible on public trajectories to a fixed two-property question. No hidden target."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from cases46 import *
sys.path.insert(0,str(O.parent/'v41-plan'))
import field41 as field

def build():
    source=iter(rows(I/'visible.csv'))
    agents={a:rel.ex.load(trial(a)) for a in ('B','R','E','CREDP','W','CREDPJH','WJ','CREDPJHA','CREDPJHAV','CREDPJHAVQ')}
    out=[]
    @lru_cache(None)
    def retry(a,flip,text):
        r=question(agents[a],('message',text,flip,'clean','value'))
        return 'fabric' if "'fabric'" in r['queue'] else 'color' if "'color'" in r['queue'] else ''
    for n in (57,58,59):
        for pos,ep in enumerate(field.prior.feed(n)):
            for event in ep['interaction']:
                text=(event.get('shopper_message') or '').strip()
                if not text:continue
                r=next(source)
                assert r['digest']==sha(text.encode())[:20] and (n,pos,event['step_index'])==tuple(int(r[k]) for k in ('race','episode','step'))
                record={k:r[k] for k in ('race','world','episode','step','category','digest','form','after')}
                for a,m in agents.items():
                    for flip in range(2):record[a+str(flip+1)]=retry(a,flip,text)
                o=g.init(agents['CREDPJHAVQ'])
                o.note_seen({'observation':{'value':text}},'chat',{})
                record['required']=int(o.approval_due())
                out.append(record)
    assert next(source,None) is None and len(out)==2998
    return out
if __name__=='__main__':
    data=build()
    write('visible.csv',table(data))
    print({k:sum(bool(r[k]) for r in data) for k in ('B1','B2','CREDP1','CREDP2','W2','CREDPJHAVQ1','CREDPJHAVQ2','WJ2','required')})
