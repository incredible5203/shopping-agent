import pickle,collections,sys
D=pickle.load(open('r52.pkl','rb')); R=D['runs']
# views agreement
agree=dis=0; ex=[]
for r in R:
    for s,v,c in r['views']:
        if v==c: agree+=1
        else: dis+=1; ex.append((r['agent'],r['task'],s,v,c))
print('views agree',agree,'disagree',dis); [print(' ',x) for x in ex[:8]]
print('term counts', collections.Counter(r['term'] for r in R).most_common())
A=['train','sasu_v8','Curlew2']
for a in A:
    rr=[r for r in R if r['agent']==a]
    print(a,len(rr),sum(r['passed'] for r in rr), {f[:6]:(sum(r['passed'] for r in rr if r['family']==f),sum(1 for r in rr if r['family']==f)) for f in sorted(set(r['family'] for r in rr))},
          collections.Counter(r['val'] for r in rr))
