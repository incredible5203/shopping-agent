"""Independent loader for races 49-51 public feedback (read-only over harvests)."""
import glob, gzip, json, os, pickle, re, sys

RAW = {'49': '/work/_tensor/oro/harvest/race49-2026-12-10/raw',
       '50': '/work/_tensor/oro/harvest/race50-2026-12-11/raw',
       '51': '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}
TRAIN = {'50': '06b1a93e-1129-7e5d-8000-8f587de472cd', '51': '06b1c18e-4993-77b8-8000-9f3b3fb20d6a'}
SASU = '06b18422-cab0-7988-8000-c61201e76116'


def group(race, vid):
    if vid == SASU:
        return 'sasu_v8'
    if TRAIN.get(race) == vid:
        return 'train_v1' if race == '50' else 'train_v2'
    return 'field'


def episodes(race):
    raw = RAW[race]
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    for a in sel:
        p = f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"
        if not os.path.exists(p):
            continue
        doc = json.load(gzip.open(p))
        body = doc.get('body') or {}
        groups = body.get('generated_results') or body.get('validator_results') or []
        for gi, g in enumerate(groups):
            for it in (g.get('items') or {}).get('items') or []:
                eid = it.get('episode_result_id')
                if not eid:
                    continue
                fp = f"{raw}/feedback/{eid[:2]}/{eid}.json.gz"
                if not os.path.exists(fp):
                    yield a, gi, it, None
                    continue
                yield a, gi, it, json.load(gzip.open(fp))['body']
