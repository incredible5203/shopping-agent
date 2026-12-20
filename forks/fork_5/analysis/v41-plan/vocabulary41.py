"""Apply a fixed dispatch context to archived text. Do not infer the original request."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial41 import *
from answers41 import send
from field41 import prior

def generate(directory):
    _,store=setup(directory)
    mods={k:store.load(k) for k in ('B','V','H','J','Z','Y')}
    @lru_cache(None)
    def outcomes(text):
        return {k:send(m,text)['status'] for k,m in mods.items()}
    for n in (57,58,59):
        for pos,ep in enumerate(prior.feed(n)):
            w=ep['family']
            for e in ep['interaction']:
                if not e.get('shopper_message'):continue
                answer=e['shopper_message'].strip()
                label=prior.labels[n,w[:5],answer]
                yield dict(race=n,world=w,episode=pos,step=e['step_index'],category=label,
                           digest=sha(answer.encode())[:20],**outcomes(answer))

if __name__=='__main__':
    data=list(generate(Path(sys.argv[1])))
    assert len(data)==2998
    print(Counter((r['category'],r['Z']) for r in data))
    write('vocabulary.csv',table(data))
