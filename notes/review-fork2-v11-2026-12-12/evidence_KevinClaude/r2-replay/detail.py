"""Per unique field-accepted listing that any version rules out: need, clause, versions, instances; clause attribution by re-running one instance."""
import sys; sys.dont_write_bytecode=True
import os, json, pickle, collections, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E
R=[json.loads(l) for l in open('replay_all.jsonl')]
NE={49:pickle.load(open('needs49.pkl','rb')),50:pickle.load(open('needs50.pkl','rb'))}
EPS={r:{e['eid']:e for e in pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/rc3-data/eps{r}.pkl','rb'))} for r in (49,50)}
V={n:E.Version(n) for n in ('v0','v8','v11')}
def req(x): return bool(x) and not x.startswith('not read') and not x.startswith('ERR')
U=collections.defaultdict(lambda: {'inst':collections.Counter(),'gate':collections.Counter(),'need':collections.Counter(),'agents':set(),'n':0,'first':None})
tot=collections.Counter()
for r in R:
    for line,d in r['res']['lines'].items():
        key=(r['rs'],r['race'],r['task'],line)
        tot[key]+=1
        u=U[key]
        if r['ver']=='v0': u['n']+=1
        if req(d['ruled_out']):
            u['inst'][r['ver']]+=1; u['need'][d['ruled_out']]+=1; u['agents'].add(r['agent'])
            if u['first'] is None: u['first']=r
        gl=r['res']['ruled_lines_read']
        if isinstance(gl,list) and line in [x[0] for x in gl]: u['gate'][r['ver']]+=1
rows=[]
for key,u in U.items():
    if not u['inst']: continue
    rs,race,task,line=key; r=u['first']
    need=u['need'].most_common(1)[0][0]
    prop,_,value=need.partition(':'); prop=prop.strip(); value=value.strip()
    e=EPS[race][r['eid']]; calls=E.calls_of(e['body']); k=E.final_buy(calls)
    items=[(s.lower(),s,q,m) for s,q,m in r['items']]
    owners={l:int(n) for l,n in r['owners'].items()}; n=owners[line]
    clause={}
    for vn,ver in V.items():
        ep,_=E.build(ver,calls,k,items); E.set_cart(ep,r['cart'],calls[k]['step']-1)
        rec=ep.full.get(line) or {}
        keys=set(rec)|set(ver.m._fact_block(rec) or {})
        named=any(ver.m._names(ver.m._spelled(prop),ver.m._spelled(kk)) for kk in keys)
        own=ep.own_values(line,prop)
        ss=ep.shelf_states(n,prop)
        twin=E.safe(ep.held_under_twin,line,prop,ver.m._bare_value(value).strip(),n) if hasattr(ep,'held_under_twin') else '-'
        nn=ep.near_need(line,n,True)
        keep=ep.near_need; ep.near_need=lambda *a,**kw: None; alone=not ep.ruled_out(line,n); ep.near_need=keep
        c=('near_need own-attribute clause' if alone else 'key-absent (shelf_states) clause' if (ss and not named) else 'own-value mismatch clause' if own else 'other earlier clause')
        clause[vn]={'clause':c,'named_key':named,'own':own[:2],'shelf_states':ss,'twin_rescue':twin,'ruled':E.safe(ep.ruled_out,line,n) or '','read_n':len([i for i in ep.named_ids(n) if i in ep.full])}
        if vn=='v11':
            facts={kk:vv for kk,vv in (ver.m._fact_block(rec) or {}).items()}
            title=str(rec.get('title') or rec.get('name_line') or rec.get('heading') or rec.get('item_label') or '')[:90]
    kind='revealed' if need in NE[race][task]['RS1'].get(items[n-1][0],[]) else 'inferred'
    rows.append({'rs':rs,'race':race,'task':task,'listing':line,'need':need,'kind':kind,'instances':u['n'],'ruled_inst':dict(u['inst']),'gate_inst':dict(u['gate']),
                 'agents':sorted(u['agents']),'clause':clause,'facts':facts,'title':title})
pickle.dump(rows,open('detail.pkl','wb'))
for rs in ('RS1','RS2'):
    print('=====',rs)
    for x in sorted([x for x in rows if x['rs']==rs], key=lambda x:(x['race'],x['task'])):
        c=x['clause']
        print(f"{x['race']} {x['task']} {x['listing']} need='{x['need']}' [{x['kind']}] inst={x['instances']} ruled={x['ruled_inst']} gate={x['gate_inst']}")
        print('     v0:',c['v0']['clause'],'| v8:',c['v8']['clause'],c['v8']['twin_rescue'],'| v11:',c['v11']['clause'],'| own',c['v11']['own'],'| read',c['v11']['read_n'])
        print('     title:',x['title'],'| facts:',json.dumps(x['facts'])[:230])
