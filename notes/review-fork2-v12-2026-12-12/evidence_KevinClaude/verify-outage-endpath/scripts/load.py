"""Independent loader: map (race, agent_version, validator, task) -> feedback body. Read-only over harvests."""
import glob, gzip, json, os

RAW = {'49': '/work/_tensor/oro/harvest/race49-2026-12-10/raw',
       '50': '/work/_tensor/oro/harvest/race50-2026-12-11/raw',
       '51': '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}
TRAIN2 = '06b1c18e-4993-77b8-8000-9f3b3fb20d6a'
TRAIN1 = '06b1a93e-1129-7e5d-8000-8f587de472cd'
SASU = '06b18422-cab0-7988-8000-c61201e76116'


def selection(race):
    return json.load(open(RAW[race] + '/race-selection.json'))


def runs(race, version=None):
    """Yield (agent_name, version, validator_hotkey, item, body) for every episode."""
    raw = RAW[race]
    sel = selection(race)
    for a in sel['agents']:
        if version and a['agent_version_id'] != version:
            continue
        p = f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"
        if not os.path.exists(p):
            continue
        doc = json.load(gzip.open(p))
        body = doc.get('body') or {}
        groups = body.get('generated_results') or []
        if not groups:
            # older layout: problems[].validator_results
            groups = []
            for pr in body.get('problems') or []:
                for vr in pr.get('validator_results') or []:
                    groups.append({'items': {'items': [vr]}})
        for g in groups:
            for it in (g.get('items') or {}).get('items') or []:
                eid = it.get('episode_result_id')
                if not eid:
                    continue
                fp = f"{raw}/feedback/{eid[:2]}/{eid}.json.gz"
                if not os.path.exists(fp):
                    continue
                b = json.load(gzip.open(fp))['body']
                yield a.get('agent_name'), a['agent_version_id'], it.get('validator_hotkey'), it, b
