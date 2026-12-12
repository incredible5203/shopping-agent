"""Survey tool names, observation keys and result sources per race (read-only)."""
import json, gzip, glob, collections, sys
RAWS = {49: '/work/_tensor/oro/harvest/race49-2026-12-10/raw', 50: '/work/_tensor/oro/harvest/race50-2026-12-11/raw',
        51: '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}
for race, raw in RAWS.items():
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    src = collections.Counter(); tools = collections.Counter(); obskeys = collections.defaultdict(collections.Counter)
    n = 0; missing = 0
    for a in sel:
        doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))['body']
        for k in ('generated_results', 'validator_results'):
            v = doc.get(k)
            if v:
                src[k] += len(v)
        for g in (doc.get('generated_results') or []) + (doc.get('validator_results') or []):
            items = (g.get('items') or {}).get('items') or [] if isinstance(g.get('items'), dict) else (g.get('items') or [])
            for it in items:
                eid = it.get('episode_result_id')
                if not eid: continue
                p = glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz")
                if not p:
                    missing += 1; continue
                n += 1
                if n > 400: continue
                body = json.load(gzip.open(p[0]))['body']
                for s in body.get('interaction') or []:
                    for c in s.get('calls') or []:
                        tn = c.get('tool_name'); tools[tn] += 1
                        o = c.get('observation')
                        if isinstance(o, dict):
                            obskeys[tn][tuple(sorted(o.keys()))] += 1
    print('race', race, 'agents', len(sel), 'sources', dict(src), 'episodes', n, 'missing feedback', missing)
    print('  tools', dict(tools))
    for tn, c in obskeys.items():
        print('   ', tn, dict(c.most_common(3)))
