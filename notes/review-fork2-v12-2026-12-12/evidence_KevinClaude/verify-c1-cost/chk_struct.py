import json, gzip, sys, collections
for raw in sys.argv[1:]:
    sel = json.load(open(raw + '/race-selection.json'))
    agents = sel['agents']
    print(raw, 'agents', len(agents), 'keys', sorted(sel.keys()))
    for a in agents:
        doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
        body = doc.get('body') or {}
        gr = body.get('generated_results') or []
        vr = body.get('validator_results') or []
        n_gr = sum(len((g.get('items') or {}).get('items') or []) for g in gr)
        n_vr = sum(len((g.get('items') or {}).get('items') or []) if isinstance(g, dict) else 0 for g in vr) if vr else 0
        print('  %-16s gr_groups=%d gr_items=%d vr=%s vr_items=%d bodykeys=%s' % (a['agent_name'][:16], len(gr), n_gr, type(vr).__name__ + str(len(vr)), n_vr, sorted(body.keys())[:8]))
