import gzip, json, glob, collections, sys, os
sys.dont_write_bytecode = True
H='/work/_tensor/oro/harvest/'
RACES=['race50-2026-12-11/raw','race51-2026-12-12/raw','race52-2026-12-13/raw2']
tot=collections.Counter(); paired=collections.Counter()
for r in RACES:
    sel=json.load(open(H+r+'/race-selection.json'))
    ag={a['agent_name']:a['agent_version_id'] for a in sel['agents']}
    per=collections.defaultdict(dict)
    for name in ('train','sasu_v8'):
        for f in glob.glob(H+r+f'/race/*/{ag[name]}/problems.json.gz'):
            d=json.load(gzip.open(f)); b=d.get('body',d)
            for g in b.get('generated_results',[]):
                for it in (g.get('items') or {}).get('items',[]):
                    eid=it['episode_result_id']; p=H+r+f'/feedback/{eid[:2]}/{eid}.json.gz'
                    if not os.path.exists(p): continue
                    fb=json.load(gzip.open(p)); fb=fb.get('body',fb)
                    pm = fb.get('failure_category')=='process_requirement_missed'
                    tot[(r[:6],name,'process_missed')]+=pm
                    tot[(r[:6],name,'placed')]+= fb.get('termination_code')=='placed_order'
                    tot[(r[:6],name,'runs')]+=1
                    k=(it.get('item_id'), it.get('validator_hotkey'))
                    per[k].setdefault(name,[]).append(pm)
    for k,v in per.items():
        if 'train' in v and 'sasu_v8' in v:
            a=sum(v['train'])/len(v['train']); b=sum(v['sasu_v8'])/len(v['sasu_v8'])
            paired[(r[:6],'train_more' if a>b else 'sasu_more' if b>a else 'tie')]+=1
for k in sorted(tot): print(k, tot[k])
for k in sorted(paired): print(k, paired[k])
