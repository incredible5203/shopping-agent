import gzip, json, glob, sys, os
sys.dont_write_bytecode = True
H='/work/_tensor/oro/harvest/'
for r in ['race50-2026-12-11/raw','race51-2026-12-12/raw','race52-2026-12-13/raw2']:
    sel=json.load(open(H+r+'/race-selection.json')); ag={a['agent_name']:a['agent_version_id'] for a in sel['agents']}
    for name in ('train','sasu_v8'):
        for f in glob.glob(H+r+f'/race/*/{ag[name]}/problems.json.gz'):
            b=json.load(gzip.open(f)); b=b.get('body',b)
            for g in b.get('generated_results',[]):
                for it in (g.get('items') or {}).get('items',[]):
                    eid=it['episode_result_id']; p=H+r+f'/feedback/{eid[:2]}/{eid}.json.gz'
                    if not os.path.exists(p): continue
                    fb=json.load(gzip.open(p)); fb=fb.get('body',fb)
                    if fb.get('termination_code')=='placed_order': continue
                    st=fb['interaction']; last=max(s['step_index'] for s in st)
                    for s in st:
                        if s.get('message') is not None and s['step_index']>last-4:
                            print(r[:6], name, it.get('item_id'), fb.get('termination_code'), s['step_index'], last, repr(s['message'][:140]), '->', repr((s.get('shopper_message') or '')[:80]))
