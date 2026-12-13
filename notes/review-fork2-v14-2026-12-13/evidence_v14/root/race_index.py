"""From the race-52 harvest index (public race records): per race 48-52, train/sasu_v8 qualifying and race scores,
the incumbent and whether it was eliminated, and the lowest kept / highest eliminated raw race score."""
import gzip, json, glob
for f in sorted(glob.glob('/work/_tensor/oro/harvest/race52-2026-12-13/raw/index/races/*.json.gz')):
    b = (json.load(gzip.open(f)).get('body') or {}); r = b.get('race') or {}
    if not isinstance(r, dict) or r.get('race_number') not in (48, 49, 50, 51, 52): continue
    q = b['qualifiers']
    kept = sorted(x['race_score'] for x in q if not x['eliminated_at'] and x['race_score'] is not None)
    elim = sorted(x['race_score'] for x in q if x['eliminated_at'] and x['race_score'] is not None)
    print(f"race {r['race_number']} {r['status']} completed {r.get('race_completed_at')} qualifiers {len(q)} eliminated {sum(1 for x in q if x['eliminated_at'])}")
    print(f"   lowest kept raw {kept[:1]}  highest eliminated raw {elim[-1:]}")
    for x in q:
        if x['agent_name'] in ('train', 'sasu_v8') or x.get('qualification_type') == 'INCUMBENT':
            print(f"   {x['agent_name']:10} v{x['version_number']} {x['qualification_type']:9} qual {x['qualifying_score']} race {x['race_score']} eliminated_at {x['eliminated_at']}")
