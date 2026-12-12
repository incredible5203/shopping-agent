"""Own raw loader (read-only): per race, per agent run: task, passed, validator, message (text, reply) pairs in order,
and the step index of the first cart-add-like call. Writes a pickle per race into this folder."""
import gzip, json, os, pickle, sys, glob, collections
RACES = {49: '/work/_tensor/oro/harvest/race49-2026-12-10/raw', 50: '/work/_tensor/oro/harvest/race50-2026-12-11/raw',
         51: '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}
OUT = os.path.dirname(os.path.abspath(__file__))
WANT = set(sys.argv[1:]) or None   # agent names to keep (default all)

def text_of(args):
    best = ''
    def walk(x):
        nonlocal best
        if isinstance(x, str):
            if len(x) > len(best): best = x
        elif isinstance(x, dict):
            for v in x.values(): walk(v)
        elif isinstance(x, list):
            for v in x: walk(v)
    walk(args)
    return best

for race, raw in RACES.items():
    sel = json.load(open(os.path.join(raw, 'race-selection.json')))['agents']
    names = {a['agent_version_id']: a['agent_name'] for a in sel}
    runs = []
    for rid in os.listdir(os.path.join(raw, 'race')):
        for av in os.listdir(os.path.join(raw, 'race', rid)):
            name = names.get(av, av)
            if WANT and name not in WANT:
                continue
            p = json.load(gzip.open(os.path.join(raw, 'race', rid, av, 'problems.json.gz')))['body']
            eids = []
            for g in p.get('generated_results') or []:
                for it in ((g.get('items') or {}).get('items') or []):
                    if it.get('episode_result_id'):
                        eids.append((it['episode_result_id'], it.get('validator_hotkey')))
            for prob in p.get('problems') or []:
                for vr in prob.get('validator_results') or []:
                    e = vr.get('episode_result_id')
                    if e: eids.append((e, vr.get('validator_hotkey')))
            seen = set()
            for eid, vk in eids:
                if eid in seen: continue
                seen.add(eid)
                fs = glob.glob(os.path.join(raw, 'feedback', eid[:2], eid + '.json.gz'))
                if not fs: continue
                b = json.load(gzip.open(fs[0]))['body']
                msgs = []
                tools = collections.Counter()
                for st in b.get('interaction') or []:
                    sm = st.get('shopper_message')
                    for c in st.get('calls') or []:
                        tools[c.get('tool_name')] += 1
                        if sm is not None:
                            obs = c.get('observation')
                            rep = obs.get('value') if isinstance(obs, dict) else None
                            msgs.append({'step': st.get('step_index'), 'tool': c.get('tool_name'), 'text': text_of(c.get('args')), 'reply': rep if rep is not None else sm})
                runs.append({'race': race, 'agent': name, 'av': av, 'eid': eid, 'validator': vk, 'task': b.get('task_id'), 'passed': b.get('passed'),
                             'term': b.get('termination_code'), 'fail': b.get('failure_category'), 'steps': b.get('step_count'), 'msgs': msgs})
    pickle.dump(runs, open(os.path.join(OUT, f'msgs{race}.pkl'), 'wb'))
    c = collections.Counter(r['agent'] for r in runs)
    print(race, len(runs), 'runs;', 'sasu_v8', c.get('sasu_v8'), 'train', c.get('train'))
