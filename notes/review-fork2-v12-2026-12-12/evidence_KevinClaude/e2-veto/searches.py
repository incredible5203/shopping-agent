"""Free-text search strings per task and agent (race records). Read-only."""
import sys; sys.dont_write_bytecode=True
import os, pickle, collections, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine51 as E
TEXT_ARG=re.compile(r'keyword|terms|findq|text|query|words|freeq|qstring', re.I)
def task_searches(eps):
    S=collections.defaultdict(lambda: collections.defaultdict(list))
    for e in eps:
        b=e['body']
        if not b: continue
        for c in E.calls_of(b):
            if c['role']!='search': continue
            for k,v in c['args'].items():
                if isinstance(v,str) and TEXT_ARG.search(k) and v.strip():
                    S[b['task_id']][e['agent']].append(v.strip().lower())
    return S
if __name__=='__main__':
    race=int(sys.argv[1])
    eps=pickle.load(open(f'eps{race}.pkl' if race==51 else f'/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/rc3-data/eps{race}.pkl','rb'))
    S=task_searches(eps)
    pickle.dump({t:{a:l for a,l in d.items()} for t,d in S.items()},open(f'search{race}.pkl','wb'))
    for t in sys.argv[2:]:
        print('==',t)
        for a,l in S[t].items(): print('  ',a,collections.Counter(l).most_common(8))
