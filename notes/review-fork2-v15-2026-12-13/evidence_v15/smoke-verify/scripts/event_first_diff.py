import json, glob, sys
E='/work/_tensor/oro/private/oro/forks/fork_2/eval/'
def ev(run, task):
    d=json.load(open(glob.glob(E+run+'*/events/X0-'+task+'.json')[0]))
    return [{k:v for k,v in e.items() if k!='at'} for e in d if e['kind']!='calls']
for a,b,t in [('run68','run72','t-6fd2a792df'),('run68','run72','t-3254025544'),('run70','run72','t-fa3dff6e42'),('run69','run73','t-2f74bb051d+t-3254025544+t-32cbbe307e+t-3553587b35'),('run71','run73','t-b47de9595e+t-b834e3e526+t-cfa0144fb0+t-dea5de2a48'),('run69','run73','t-56b3551396+t-58da11237f+t-6d9462687c+t-6fd2a792df')]:
    A,B=ev(a,t),ev(b,t)
    i=next((i for i,(x,y) in enumerate(zip(A,B)) if x!=y), None)
    print(a,b,t[:30],'first differing event', i, A[i]['kind'] if i is not None else None)
