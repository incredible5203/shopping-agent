"""Replay only text already visible on the public trajectories, in isolated states."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from fields44 import *
sys.path.insert(0,str(Y.parent/'v41-plan'))
import field41 as field

def build():
    source=iter(rows(Y.parent/'v42-plan/public.csv'))
    agents={a:rel.ex.load(trial(a)) for a in ('B','Q','QLRS','N')}
    out=[]
    for n in (57,58,59):
        for pos,ep in enumerate(field.prior.feed(n)):
            for event in ep['interaction']:
                text=(event.get('shopper_message') or '').strip()
                if not text:continue
                r=next(source)
                assert r['digest']==sha(text.encode())[:20] and (n,pos,event['step_index'])==tuple(int(r[k]) for k in ('race','episode','step'))
                record={k:r[k] for k in ('race','world','episode','step','category','digest','form','after')}
                for a,m in agents.items():
                    o=make(m)
                    o.note_seen({'observation':{'value':text}},'chat',{})
                    record[a]=int(any(flags(o)))
                record['mentions']=int(bool(re.search(r'\b(?:contact|ask|questions?|messag\w*|stop|again|further|no more)\b',text,re.I)))
                out.append(record)
    assert next(source,None) is None and len(out)==2998
    return out
if __name__=='__main__':
    data=build()
    write('visible.csv',table(data))
    print({k:sum(r[k] for r in data) for k in ('B','Q','QLRS','N','mentions')})
