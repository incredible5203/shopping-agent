import collections, pickle, sys, os, re
HERE=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE,'tools')); sys.path.insert(0,'/work/_tensor/oro/private/oro/notes/qualifying-replica')
import race_process_probe as P, shopper_replies as S
sys.path.insert(0, HERE)
from race_rule import item_of
for race in ('race49','race50','race51'):
    runs=pickle.load(open(os.path.join(HERE, race+('.pkl' if race!='race51' else '').replace('race51','r51')) if race!='race51' else os.path.join(HERE,'r51.pkl'),'rb'))
    spread=S.reply_spread(runs)
    by=collections.defaultdict(list)
    for r in runs: by[r['task']].append(r)
    vocab={t: sorted({p for r in g for m,_ in r['pairs'] for p in P.asked_properties(m) if 2<len(p)<40}, key=len, reverse=True) for t,g in by.items()}
    size={}
    for t,g in by.items():
        sizes=collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
        size[t]='several' if sizes and sizes.most_common(1)[0][0]>1 else 'one'
    heard={}
    for r in runs:
        h=set()
        for _,rep in r['pairs']:
            k,props=S.reply_class(rep,spread,vocab[r['task']])
            if k=='requirement': h|=props
        heard[id(r)]=h
    held={t:{p for p,n in collections.Counter(p for r in g for p in heard[id(r)]).items() if n>=2} for t,g in by.items()}
    for agent in ('sasu_v8','train'):
        rows=collections.defaultdict(lambda: collections.Counter())
        for r in runs:
            if r['agent']!=agent or size[r['task']]!='several': continue
            qs=[(m,rep,len(P.asked_properties(m))) for m,rep in r['pairs']]
            paced=any(n>=2 and S.reply_class(rep,spread,vocab[r['task']])[0]=='pacing' for m,rep,n in qs)
            g=rows['paced' if paced else 'not paced']
            g['runs']+=1; g['passed']+=r['passed']
            g['items']+=len({item_of(m) for m,_,n in qs if n>0 and item_of(m)})
            g['props']+=len({p for m,_,n in qs for p in P.asked_properties(m)})
            g['held']+=len(held[r['task']]); g['heard_held']+=len(heard[id(r)]&held[r['task']])
        for k in ('not paced','paced'):
            g=rows[k]
            if g['runs']:
                print(f"{race} {agent:8s} several-item {k:10s}: runs {g['runs']:3d} passed {g['passed']:3d} ({g['passed']/g['runs']:.0%}) items asked/run {g['items']/g['runs']:.2f} distinct props/run {g['props']/g['runs']:.2f} held-back heard {g['heard_held']}/{g['held']} ({g['heard_held']/max(1,g['held']):.0%})")
