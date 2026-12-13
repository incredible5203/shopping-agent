"""Independent loader over race harvests (read-only). Caches a compact pickle per race in ../cache."""
import gzip, json, os, pickle, sys, glob

H = '/work/_tensor/oro/harvest'
RACES = {50: 'race50-2026-12-11/raw', 51: 'race51-2026-12-12/raw', 52: 'race52-2026-12-13/raw2', 49: 'race49-2026-12-10/raw'}
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'cache')
os.makedirs(CACHE, exist_ok=True)


def load(race):
    cp = os.path.join(CACHE, f'r{race}.pkl')
    if os.path.exists(cp):
        return pickle.load(open(cp, 'rb'))
    root = os.path.join(H, RACES[race])
    sel = json.load(open(os.path.join(root, 'race-selection.json')))
    names = {}
    for a in sel['agents']:
        names[a['agent_version_id']] = a['agent_name']
    runs = []
    for p in glob.glob(os.path.join(root, 'race', '*', '*', 'problems.json.gz')):
        avid = p.split('/')[-2]
        d = json.load(gzip.open(p))
        for g in d['body']['generated_results']:
            for it in g['items']['items']:
                eid = it.get('episode_result_id')
                rec = dict(race=race, agent=names.get(avid, avid), avid=avid, task=it['item_id'], world=it['family'],
                           val=it.get('validator_hotkey'), verdict=it.get('verdict_status'), eid=eid, steps=None)
                fp = os.path.join(root, 'feedback', (eid or 'xx')[:2], f'{eid}.json.gz') if eid else None
                if fp and os.path.exists(fp):
                    b = json.load(gzip.open(fp))['body']
                    rec['passed'] = b.get('passed')
                    rec['term'] = b.get('termination_code')
                    rec['end_reason'] = b.get('end_reason')
                    rec['fail_cat'] = b.get('failure_category')
                    rec['step_count'] = b.get('step_count')
                    st = []
                    for s in b.get('interaction') or []:
                        calls = []
                        for c in s.get('calls') or []:
                            obs = c.get('observation')
                            calls.append((c.get('tool_name'), c.get('args'), json.dumps(obs)[:1500] if obs is not None else None))
                        st.append(dict(i=s.get('step_index'), calls=calls, msg=s.get('message'), reply=s.get('shopper_message')))
                    rec['steps'] = st
                runs.append(rec)
    pickle.dump(runs, open(cp, 'wb'))
    return runs


if __name__ == '__main__':
    for r in [int(x) for x in sys.argv[1:]]:
        runs = load(r)
        from collections import Counter
        c = Counter((x['agent'], x['steps'] is not None) for x in runs)
        print(r, len(runs), 'with feedback', sum(1 for x in runs if x['steps'] is not None))
        for a in ('train', 'sasu_v8'):
            print(' ', a, sum(v for (ag, ok), v in c.items() if ag == a), 'fb', c.get((a, True), 0))
