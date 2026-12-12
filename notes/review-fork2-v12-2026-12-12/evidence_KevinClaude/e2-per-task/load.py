import json, gzip, os, sys, pickle
RACES = {
 49: '/work/_tensor/oro/harvest/race49-2026-12-10/raw',
 50: '/work/_tensor/oro/harvest/race50-2026-12-11/raw',
 51: '/work/_tensor/oro/harvest/race51-2026-12-12/raw',
}
def agents(race):
    root = RACES[race]
    sel = json.load(open(os.path.join(root, 'race-selection.json')))
    return sel['agents']

def items(race):
    """yield (agent_name, agent_id, validator, task, verdict, step_count, eid)"""
    root = RACES[race]
    for a in agents(race):
        p = os.path.join(root, 'race', a['race_id'], a['agent_version_id'], 'problems.json.gz')
        if not os.path.exists(p):
            continue
        d = json.load(gzip.open(p))['body']
        runs = []
        for gr in d.get('generated_results') or []:
            for it in (gr.get('items') or {}).get('items') or []:
                runs.append(it)
        if not runs:
            for pr in d.get('problems') or []:
                for vr in pr.get('validator_results') or []:
                    runs.append(vr)
        for it in runs:
            yield (a['agent_name'], a['agent_version_id'], it.get('validator_hotkey'), it.get('item_id'), it.get('verdict_status'), it.get('step_count'), it.get('episode_result_id'))

def feedback(race, eid):
    root = RACES[race]
    p = os.path.join(root, 'feedback', eid[:2], eid + '.json.gz')
    if not os.path.exists(p):
        return None
    return json.load(gzip.open(p))['body']
