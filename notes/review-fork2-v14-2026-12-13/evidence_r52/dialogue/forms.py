import pickle, sys, collections, re
runs = pickle.load(open('r52.pkl','rb'))
MSGTOOLS = {'ask_shopper','BuyerSay','message'}
Q = re.compile(r'^\s*(what|which) (.+?) would you like for (?:the |your |a )?(.+?)\?\s*$', re.I)
for ag in ('train','sasu_v8','Curlew2'):
    c=collections.Counter(); other=collections.Counter()
    for r in runs:
        if r['agent']!=ag: continue
        for s in r['steps']:
            for cl in s['calls']:
                if cl['tool'] in MSGTOOLS:
                    t=' '.join(str(v) for v in cl['args'].values() if isinstance(v,str))
                    if Q.match(t): c['what-X-would-you-like']+=1
                    else: other[t[:90]]+=1
    print(ag, dict(c), sum(other.values()))
    for t,n in other.most_common(15): print('    ',n,t)
