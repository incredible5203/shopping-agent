# Independent loader from the raw public harvest: per race, per task, the step counts of every run in the field,
# plus termination codes (from feedback) for train and sasu_v8. Read only.
import gzip, json, os, glob, collections, sys, pickle
H = '/work/_tensor/oro/harvest'
RACES = {'r49': 'race49-2026-12-10', 'r50': 'race50-2026-12-11', 'r51': 'race51-2026-12-12'}
AG = {'06b1a93e-1129-7e5d-8000-8f587de472cd': 'train', '06b1c18e-4993-77b8-8000-9f3b3fb20d6a': 'train',
      '06b18422-cab0-7988-8000-c61201e76116': 'sasu_v8'}

def load(race):
    root = f'{H}/{RACES[race]}/raw'
    fb = {}
    for p in glob.glob(f'{root}/feedback/*/*.json.gz'):
        fb[os.path.basename(p)[:-8]] = p
    runs = []
    for p in glob.glob(f'{root}/race/*/*/problems.json.gz'):
        body = json.load(gzip.open(p))['body']
        agent = body['agent_version_id']
        for res in (body.get('generated_results') or []):
            val = res['identity'].get('validator_hotkey')
            for it in res['items']['items']:
                runs.append({'agent': AG.get(agent, agent), 'agent_id': agent, 'task': it['item_id'], 'steps': it.get('step_count'),
                             'validator': val, 'passed': it.get('verdict_status') == 'passed', 'ep': it.get('episode_result_id')})
    return runs, fb

if __name__ == '__main__':
    out = {}
    for race in ('r50', 'r51'):
        runs, fb = load(race)
        out[race] = (runs, fb)
        tasks = collections.defaultdict(list)
        for r in runs:
            tasks[r['task']].append(r)
        print(race, 'runs', len(runs), 'tasks', len(tasks), 'agents', len({r['agent_id'] for r in runs}), 'feedback files', len(fb))
        tmax = {t: max((r['steps'] or 0) for r in g) for t, g in tasks.items()}
        hist = collections.Counter((m // 10) * 10 for m in tmax.values())
        print('  field max step count per task, by decade:', dict(sorted(hist.items())))
        top = collections.Counter(tmax.values()).most_common(8)
        print('  most common field max values:', top)
    pickle.dump(out, open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-2/race_runs.pkl', 'wb'))
