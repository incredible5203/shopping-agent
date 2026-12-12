import json, glob, collections, sys
EV='/work/_tensor/oro/private/oro/forks/fork_2/eval'
for run in sorted(glob.glob(EV+'/run5[3-9]*')+glob.glob(EV+'/run6*')+glob.glob(EV+'/run48*')+glob.glob(EV+'/run49*')):
    c=collections.Counter(); n=0; ex=[]
    for f in glob.glob(run+'/events/*.json'):
        d=json.load(open(f)); n+=1
        s=json.dumps(d)
        # find trace list
        def walk(o):
            if isinstance(o,dict):
                if o.get('kind')=='heard_ungrounded': yield o
                for v in o.values(): yield from walk(v)
            elif isinstance(o,list):
                for v in o: yield from walk(v)
        hits=list(walk(d))
        for h in hits:
            for x in h.get('dropped',[]):
                k = x.split(' ')[0] if x.startswith(('drop ','free ','budget ')) else 'need'
                c[k]+=1
                if len(ex)<12: ex.append(x)
        c['eps_with']+= bool(hits)
    print(run.split('/')[-1], n, dict(c))
    for x in ex: print('   ', x)
