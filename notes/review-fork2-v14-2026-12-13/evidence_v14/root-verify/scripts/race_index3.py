"""Per race 48-52 from the race-52 harvest index: incumbents, train/sasu rows, whether any race_score exists,
and kept/eliminated split using eliminated_at == this race's completion (vs. later)."""
import gzip, json, glob, collections
for f in sorted(glob.glob('/work/_tensor/oro/harvest/race52-2026-12-13/raw2/index/races/*.json.gz')):
    b = (json.load(gzip.open(f)).get('body') or {}); r = b.get('race') or {}
    if not isinstance(r, dict) or r.get('race_number') not in (48, 49, 50, 51, 52): continue
    q = b['qualifiers']; done = (r.get('race_completed_at') or '')[:16]
    nscore = sum(1 for x in q if x['race_score'] is not None)
    el_here = [x for x in q if x['eliminated_at'] and x['eliminated_at'][:16] == done]
    el_later = [x for x in q if x['eliminated_at'] and x['eliminated_at'][:16] != done]
    kept_here = [x for x in q if x not in el_here]
    ks = sorted(x['race_score'] for x in kept_here if x['race_score'] is not None)
    es = sorted(x['race_score'] for x in el_here if x['race_score'] is not None)
    print(f"race {r['race_number']} completed {done} qualifiers {len(q)} with race_score {nscore}; eliminated at this race {len(el_here)}, eliminated later {len(el_later)}")
    print(f"   kept-at-this-race lowest raw {ks[:3]}  eliminated-at-this-race highest {es[-3:]}")
    print('   qualification types', dict(collections.Counter(x['qualification_type'] for x in q)))
    for x in q:
        if x['agent_name'] in ('train', 'sasu_v8') or x.get('qualification_type') != 'SCORED':
            print(f"   {x['agent_name']:10} v{x['version_number']} {x['qualification_type']:9} qual {x['qualifying_score']} race {x['race_score']} elim {x['eliminated_at']}")
    if r['race_number'] == 52:
        print('   race keys', sorted(r.keys()))
        print('   qualifier keys', sorted(q[0].keys()))
