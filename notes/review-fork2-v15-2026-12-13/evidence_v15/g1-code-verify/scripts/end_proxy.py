import gzip, json, glob, collections, sys, os, re
sys.dont_write_bytecode = True
H='/work/_tensor/oro/harvest/'
RACES=['race50-2026-12-11/raw','race51-2026-12-12/raw','race52-2026-12-13/raw2']
MSG={'ask_shopper','BuyerSay','message','contact_customer','ask_customer','say_to_shopper','message_shopper'}
def agents(r):
    sel=json.load(open(H+r+'/race-selection.json'))
    return {a['agent_name']:a['agent_version_id'] for a in sel['agents']}
def episodes(r, av):
    out=[]
    for f in glob.glob(H+r+f'/race/*/{av}/problems.json.gz'):
        d=json.load(gzip.open(f)); b=d.get('body',d)
        for g in b.get('generated_results',[]):
            for it in (g.get('items') or {}).get('items',[]):
                out.append(it)
    return out
tot=collections.Counter()
examples=[]
for r in RACES:
    ag=agents(r)
    for name in ('train','sasu_v8'):
        av=ag[name]
        msgtools=set()
        for it in episodes(r, av):
            eid=it['episode_result_id']
            p=H+r+f'/feedback/{eid[:2]}/{eid}.json.gz'
            if not os.path.exists(p): continue
            b=json.load(gzip.open(p)); b=b.get('body',b)
            term=b.get('termination_code')
            steps=b['interaction']
            msgs=[(s['step_index'], s.get('message') or '') for s in steps if s.get('message') is not None]
            noorder = term!='placed_order'
            key=(r[:6],name)
            tot[key+('episodes',)]+=1
            if not noorder: continue
            tot[key+('no_order',)]+=1
            last=max((s['step_index'] for s in steps), default=0)
            late=[m for i,m in msgs if i>last-4]
            if late: tot[key+('no_order_msg_last4',)]+=1
            nonq=[m for m in late if '?' not in m]
            if nonq:
                tot[key+('no_order_nonq_last4',)]+=1
                examples.append((r[:6],name,it.get('item_id'),term,nonq[0][:160]))
            endlike=[m for i,m in msgs if re.search(r"could not find|couldn't find|without (a )?purchas|end(ing)? (the|this) (task|order)|no (suitable|matching)|unable to find", m, re.I)]
            if endlike:
                tot[key+('no_order_endlike_any',)]+=1
                examples.append((r[:6],name,it.get('item_id'),term,'ENDLIKE '+endlike[0][:160]))
            if b.get('failure_category')=='process_requirement_missed': tot[key+('no_order_process_missed',)]+=1
for k in sorted(tot): print(k, tot[k])
for e in examples[:40]: print(e)
