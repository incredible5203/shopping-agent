import json, sys, os, glob, collections
sys.dont_write_bytecode = True
E='/work/_tensor/oro/private/oro/forks/fork_2/eval/'
briefs=0; steps=collections.Counter(); ep_with=collections.Counter(); files=0
endsteps=[]; ordersteps=[]
for d in sorted(os.listdir(E)):
    for f in glob.glob(E+d+'/events/*.json'):
        files+=1
        try: ev=json.load(open(f))
        except Exception: continue
        if not isinstance(ev,list): continue
        for x in ev:
            if isinstance(x,dict) and x.get('kind')=='brief':
                briefs+=1
                kinds=set()
                for p in (x['brief'].get('process') or []):
                    if not isinstance(p,dict): continue
                    w=str(p.get('when') or '').strip().lower()
                    w = w if w in ('choose','order','end') else 'order*'
                    m = p.get('messages') or 0
                    try: m=int(m)
                    except Exception: m=0
                    key=(w, 'msg' if m>0 else 'nomsg')
                    steps[key]+=1; kinds.add(key)
                    if w=='end': endsteps.append((d,os.path.basename(f),p))
                    if w in ('order','order*') and m>0: ordersteps.append((d,os.path.basename(f),p))
                for k in kinds: ep_with[k]+=1
print('event files', files, 'briefs', briefs)
print('process steps by (when, messages>0):', dict(steps))
print('episodes containing:', dict(ep_with))
print('end steps:', endsteps[:20])
print('order steps with messages:', ordersteps[:20])
