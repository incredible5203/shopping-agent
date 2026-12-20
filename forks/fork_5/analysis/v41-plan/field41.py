"""Follow the position of a repeated topic after a split request on public traces."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial41 import *
rel.planning()
sys.path.insert(0,str(J))
import field40 as prior
def scan():
    out=[]
    for n in (57,58,59):
        for pos,ep in enumerate(prior.feed(n)):
            w=ep['family']
            events=[]
            for e in ep['interaction']:
                if not e.get('shopper_message'):continue
                answer=e['shopper_message'].strip()
                label=prior.labels[n,w[:5],answer]
                kind,topics=prior.form(e['message'])
                events.append((e['step_index'],kind,topics,label,answer))
            for ix,(step,form,topics,label,answer) in enumerate(events):
                if label!='one_at_a_time':continue
                _,nextform,new,result,_=events[ix+1] if ix+1<len(events) else (None,'none',(),'none','')
                slot=0
                if form=='listed' and nextform=='plain' and new[0] in topics:slot=1+topics.index(new[0])
                cue='other'
                for name,pattern in [('later',r'\b(?:second|last|latter)\b'),('first',r'\bfirst\b'),('one',r'\b(?:one|single)\b')]:
                    if re.search(pattern,answer,re.I):
                        cue=name
                        break
                literal=bool(re.fullmatch(r'(?:please )?(?:just )?one (?:question|thing|topic) at a time(?:,? please)?[.!]?',answer.strip(),re.I))
                out.append(dict(race=n,world=w,episode=pos,step=step,task=ep['task_id'],words=cue,
                     exact=int(literal),digest=sha(answer.encode())[:20],initial=form,width=len(topics),following=nextform,slot=slot,reply=result))
    return out
if __name__=='__main__':
    data=scan()
    expected=[r for r in rows('../v40-plan/followups.csv') if r['answer']=='one_at_a_time']
    assert len(data)==len(expected)==516
    for x,y in zip(data,expected):
        assert all(str(x[k])==y[k] for k in ('race','world','episode','step','following'))
        assert bool(x['slot'])==bool(int(y['literal_subset'])) and x['reply']==y['next_reply']
    print(Counter((r['words'],min(2,r['slot']),r['reply']=='disclosure') for r in data))
    write('public.csv',table(data))
