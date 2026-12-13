import pickle, sys, collections, re
runs = pickle.load(open('r52.pkl','rb'))
MSGTOOLS = {'ask_shopper','BuyerSay','message'}
def msgs(r):
    out=[]
    for s in r['steps']:
        for c in s['calls']:
            if c['tool'] in MSGTOOLS:
                t=' '.join(str(v) for v in c['args'].values() if isinstance(v,str))
                out.append((t, s['shopper']))
    return out
agent=sys.argv[1]; world=sys.argv[2]; lim=int(sys.argv[3])
k=0
for r in runs:
    if r['agent']==agent and r['world'].startswith(world):
        k+=1
        if k>lim: break
        print('==',r['task'],r['passed'],r['validator'][:6])
        for m,rep in msgs(r): print('   Q:',m,'\n   A:',rep)
