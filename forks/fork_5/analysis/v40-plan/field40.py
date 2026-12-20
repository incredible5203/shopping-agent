"""Visible interaction evidence only. Keep the task, world and episode denominators separate."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial40 import *
D=Path(sys.argv[1])
labels={}
for line in (D/'iso/problems/work/replies_by_class.txt').read_text().splitlines():
    label,_,n,w,_,a=line.split('\t',5)
    key=(int(n),w,a)
    assert key not in labels or labels[key]==label
    labels[key]=label

def feed(n):
    if n==59:
        for path in sorted((D/'official/r59/feedback').glob('*.json')):
            yield json.loads(path.read_bytes())
        return
    path='notes/race52-57-main-Codex/source/race57.jsonl.xz' if n==57 else 'winners/research/race58-2026-12-19/feedback.jsonl.xz'
    with lzma.open(path,'rt') as f:
        for line in f:
            if line.strip():
                r=json.loads(line)
                yield r.get('body',r)
def form(text):
    m=re.fullmatch(r'What ([^?]+?) would you like for the (.+)\?',text.strip(),re.I)
    if not m:return 'other',()
    keys=tuple(k.strip().casefold() for k in re.split(r'\bor\b|,',m[1]) if k.strip())
    return ('plain' if len(keys)==1 else 'listed'),keys

def measure():
    worlds=defaultdict(Counter)
    tasks=defaultdict(set)
    starts=defaultdict(lambda:defaultdict(Counter))
    changes=[]
    for n in (57,58,59):
        for pos,ep in enumerate(feed(n)):
            w=ep['family']
            stats=worlds[n,w]
            tasks[n,w].add(ep['task_id'])
            stats['episodes']+=1
            stats['query_visible']+=bool(ep.get('query'))
            turns=[]
            for e in ep['interaction']:
                if not e.get('shopper_message'):continue
                kind,topics=form(e['message'])
                label=labels[n,w[:5],e['shopper_message'].strip()]
                turns.append((kind,topics,label,e['step_index']))
                stats['answers']+=1
            if not turns:continue
            kind,topics,label,_=turns[0]
            starts[n,w,ep['task_id']][kind][label]+=1
            stats['first_'+kind]+=1
            stats['first_'+kind+'_disclosed']+=label=='disclosure'
            for i,(k,keys,label,step) in enumerate(turns):
                if label not in ('one_at_a_time','confused'):continue
                typ,new,reply,end=turns[i+1] if i+1<len(turns) else ('none',(),'none',-1)
                one=k=='listed' and typ=='plain' and new[0] in keys
                stats[label]+=1
                stats[label+'_last']+=typ=='none'
                stats[label+'_narrowed']+=one
                stats[label+'_narrowed_disclosed']+=one and reply=='disclosure'
                changes.append(dict(race=n,world=w,episode=pos,step=step,previous=k,answer=label,
                    following=typ,next_step=end,literal_subset=int(one),next_reply=reply))
    all_keys=sorted(set().union(*(s.keys() for s in worlds.values())))
    summary=[dict(race=n,world=w,tasks=len(tasks[n,w]),**{k:c[k] for k in all_keys}) for (n,w),c in sorted(worlds.items())]
    assert len(summary)==9 and sum(z['answers'] for z in summary)==2998
    save('worlds.csv',summary)
    save('followups.csv',changes)
    mixed=[]
    for (n,w,t),counts in sorted(starts.items()):
        if not counts['listed'] or not counts['plain']:continue
        mixed.append(dict(race=n,world=w,task=t,plain=counts['plain'].total(),plain_disclosures=counts['plain']['disclosure'],
            listed=counts['listed'].total(),listed_disclosures=counts['listed']['disclosure']))
    if mixed:save('paired-starts.csv',mixed)
    print('both first forms',len(mixed),'aggregate',sum(worlds.values(),Counter()))
if __name__=='__main__':measure()
