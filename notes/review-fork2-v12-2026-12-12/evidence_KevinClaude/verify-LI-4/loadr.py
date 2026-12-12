import json, gzip, glob, os
RAW = {'r49': '/work/_tensor/oro/harvest/race49-2026-12-10/raw',
       'r50': '/work/_tensor/oro/harvest/race50-2026-12-11/raw',
       'r51': '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}
AG = {'train': '06b1a93e-1129-7e5d-8000-8f587de472cd', 'train2': '06b1c18e-4993-77b8-8000-9f3b3fb20d6a',
      'sasu_v8': '06b18422-cab0-7988-8000-c61201e76116'}

def episodes(race, vid):
    raw = RAW[race]
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    rid = next((a['race_id'] for a in sel if a['agent_version_id'] == vid), None)
    if rid is None:
        return
    doc = json.load(gzip.open(f'{raw}/race/{rid}/{vid}/problems.json.gz'))
    groups = doc['body'].get('generated_results') or doc['body'].get('validator_results') or []
    for g in groups:
        for item in (g.get('items') or {}).get('items') or []:
            eid = item.get('episode_result_id')
            if not eid:
                continue
            p = f'{raw}/feedback/{eid[:2]}/{eid}.json.gz'
            if os.path.exists(p):
                yield item.get('validator_hotkey', ''), json.load(gzip.open(p))['body']

def agents(race):
    raw = RAW[race]
    return [(a['agent_name'], a['agent_version_id']) for a in json.load(open(raw + '/race-selection.json'))['agents']]
