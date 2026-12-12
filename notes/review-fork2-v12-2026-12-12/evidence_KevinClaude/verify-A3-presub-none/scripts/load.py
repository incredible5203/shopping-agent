"""Independent loader for races 49-51 public feedback (read-only). Yields (race, agent_name, version, validator, body)."""
import glob, gzip, json, os, re

RAWS = {'49': '/work/_tensor/oro/harvest/race49-2026-12-10/raw',
        '50': '/work/_tensor/oro/harvest/race50-2026-12-11/raw',
        '51': '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}
TRAIN = {'06b1a93e-1129-7e5d-8000-8f587de472cd': 'train_v1', '06b1c18e-4993-77b8-8000-9f3b3fb20d6a': 'train_v2'}
SASU = '06b18422-cab0-7988-8000-c61201e76116'


def group(vid):
    if vid == SASU:
        return 'sasu_v8'
    return TRAIN.get(vid, 'field')


def episodes(races=('49', '50', '51')):
    for r in races:
        raw = RAWS[r]
        sel = json.load(open(raw + '/race-selection.json'))['agents']
        for a in sel:
            p = f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"
            if not os.path.exists(p):
                continue
            doc = json.load(gzip.open(p))
            body = doc.get('body') or {}
            groups = body.get('generated_results') or body.get('validator_results') or []
            for g in groups:
                items = (g.get('items') or {}).get('items') or []
                for it in items:
                    eid = it.get('episode_result_id')
                    if not eid:
                        continue
                    fp = f"{raw}/feedback/{eid[:2]}/{eid}.json.gz"
                    if not os.path.exists(fp):
                        continue
                    b = json.load(gzip.open(fp)).get('body') or {}
                    yield r, a['agent_name'], a['agent_version_id'], it.get('validator_hotkey'), b
