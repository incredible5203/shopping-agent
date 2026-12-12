import pickle, collections, json, gzip
RAW='/work/_tensor/oro/harvest/race50-2026-12-11/raw'
d=pickle.load(open('../paired50/dialog.pkl','rb'))['dlg']
sel=json.load(open(RAW+'/race-selection.json'))['agents']
meta={}; passed={}
for a in sel:
    doc=json.load(gzip.open(f"{RAW}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))['body']
    for run_i,g in enumerate(doc.get('generated_results') or []):
        for it in g['items']['items']:
            e=it.get('episode_result_id')
            if e: meta[e]=(a['agent_name'],run_i,it['item_id']); passed[e]=it.get('verdict_status')=='passed'
first=collections.defaultdict(dict)  # agent -> task -> set of first msgs
allmsgs=collections.defaultdict(dict)
for e,rows in d.items():
    if e not in meta or not rows: continue
    ag,run,t=meta[e]
    first[ag].setdefault(t,set()).add(rows[0]['msg'].strip())
    allmsgs[ag].setdefault(t,[]).append(tuple(r['msg'].strip() for r in rows))
for ag in sorted(first):
    if ag=='sasu_v8': continue
    common=[t for t in first[ag] if t in first['sasu_v8']]
    same=sum(1 for t in common if first[ag][t]&first['sasu_v8'][t])
    # full message sequence identical in at least one run pair
    full=sum(1 for t in common if set(allmsgs[ag][t])&set(allmsgs['sasu_v8'][t]))
    print(f"{ag:12s} tasks {len(common)} first-msg shared with sasu {same} ({same/len(common):.0%}) full-seq shared {full}")
print('--- split by item count (items from rc4-alt r50.pkl)')
items=pickle.load(open('../rc4-alt/r50.pkl','rb'))['items']
for ag in ['train','ORO8','WinWinWin','Tidewater','Star']:
    for band,cond in [('single',lambda n:n==1),('multi',lambda n:n>=2)]:
        ts=[t for t in first[ag] if t in first['sasu_v8'] and t in items and cond(items[t])]
        same=sum(1 for t in ts if first[ag][t]&first['sasu_v8'][t])
        ps=sum(passed[e] for e in meta if meta[e][0]==ag and meta[e][2] in ts)
        print(ag,band,len(ts),'first-msg shared',same, 'passes',ps)
ts=[t for t in first['sasu_v8'] if t in items]
for band,cond in [('single',lambda n:n==1),('multi',lambda n:n>=2)]:
    tt=[t for t in ts if cond(items[t])]
    print('sasu',band,len(tt),'passes',sum(passed[e] for e in meta if meta[e][0]=='sasu_v8' and meta[e][2] in tt))
