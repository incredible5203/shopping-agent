"""Read-only scan of fork_2 local eval event traces: brief process steps, fork vs source reserve formula."""
import json,glob,collections,os,re
EV='/work/_tensor/oro/private/oro/forks/fork_2/eval'
rows=[]
for f in glob.glob(EV+'/*/events/*.json'):
    try: d=json.load(open(f))
    except Exception: continue
    if not isinstance(d,list): continue
    b=next((e.get('brief') for e in d if isinstance(e,dict) and e.get('kind')=='brief'),None)
    if not isinstance(b,dict): continue
    proc=[p for p in (b.get('process') or []) if isinstance(p,dict)]
    lim=b.get('messages')
    def cnt(x):
        try: return max(0,int(x or 0))
        except Exception: return 0
    most={s:max([cnt(p.get('messages')) for p in proc if str(p.get('when') or '').lower()==s and cnt(p.get('messages'))] or [0]) for s in ('choose','order','end')}
    try: L=int(lim) if lim is not None else 3
    except Exception: L=3
    fork=min(most['choose']+max(most['order'],most['end']),L)
    talk=[cnt(p.get('messages')) for p in proc if (str(p.get('when') or '').lower() or 'order')=='order' and cnt(p.get('messages'))]
    src=min(max(talk),L) if talk else 0
    rows.append((f.split('/eval/')[1].split('/')[0],os.path.basename(f),L,fork,src,[(p.get('when'),p.get('messages'),str(p.get('step'))[:70]) for p in proc]))
print('event files with brief',len(rows))
print('fork reserve > source reserve:',sum(1 for r in rows if r[3]>r[4]),' equal:',sum(1 for r in rows if r[3]==r[4]))
print('briefs with any process step:',sum(1 for r in rows if r[5]))
c=collections.Counter((p[0],p[1]) for r in rows for p in r[5]); print('process step (when,messages):',c.most_common())
print('runs by eval dir with fork>src:',collections.Counter(r[0] for r in rows if r[3]>r[4]).most_common(10))
for r in [r for r in rows if r[3]>r[4]][:25]: print('  ',r[0],r[1][:40],'lim',r[2],'fork',r[3],'src',r[4],r[5])
