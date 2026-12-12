import sys; sys.dont_write_bytecode=True
import os, pickle, collections, json, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reveals as R
race=int(sys.argv[1]); MIN=int(sys.argv[2]) if len(sys.argv)>2 else 5
voc=pickle.load(open(f'voc{race}.pkl','rb'))
rep,rtask,gen=pickle.load(open(f'replies{race}.pkl','rb'))
rows=[(t,r)+R.mask(r,voc[t]) for r in rep if r not in gen for t in rtask[r]]
ind=R.induce([x[2] for x in rows if x[2]])
tm=collections.Counter(ind[x[2]][0:3:2] for x in rows if x[2] in ind)
BADPRE=re.compile(r"\bat (?:most|least) $|\bat at $|\bthan at $|\bon at $|\bexcept at $")
BADSUF=re.compile(r"^ (?:inches|v|gb|heel|lights|us|mhz|megapixels|cm|w|mm|kg)\b")
def valid(k):
    pre,suf=k
    if pre is None or suf is None or ('{P}' not in pre and '{P}' not in suf): return False
    if re.search(r'\d',pre+suf) or R.REF.search(pre+suf): return False
    return not BADPRE.search(pre) and not BADSUF.search(suf)
canon={k:v for k,v in tm.items() if v>=MIN and valid(k)}
print('canonical templates',len(canon))
for k in sorted(canon): print('   ',repr(k[0]),'<V>',repr(k[1]))
parsed={}; bad=[]
for r in rep:
    if r in gen: continue
    for t in rtask[r]:
        x=R.parse(r,voc[t],canon)
        if x: parsed[(t,r)]=x
        else: bad.append((t,r))
print('parsed',len(parsed),'unparsed',len(bad))
for t,r in bad: print('  UNPARSED',t,r[:220])
pickle.dump((canon,parsed,bad),open(f'parsed{race}.pkl','wb'))
# per task needs
need=collections.defaultdict(set)
for (t,r),x in parsed.items(): need[t].add((x['prop'],x['item'],x['value'],x['ref']))
print('tasks with reveals',len(need))
for t in sorted(need)[:200]: print(t, sorted(need[t]))
