# Independent loader for race feedback: products seen in observations, per world.
import json, gzip, os, glob, re, collections, pickle
ROOT = '/work/_tensor/oro/harvest'
RACES = {49: 'race49-2026-12-10', 50: 'race50-2026-12-11', 51: 'race51-2026-12-12'}
PID = re.compile(r'^p-[0-9a-f]{12}$')

def feedback_paths(race):
    base = os.path.join(ROOT, RACES[race], 'raw', 'feedback')
    return sorted(glob.glob(os.path.join(base, '*', '*.json.gz')))

def parse_row_string(s):
    # "k: v | k: v | ..." ; only split on ' | ' boundaries followed by 'key:'
    parts = re.split(r' \| (?=[A-Za-z_][A-Za-z0-9_ ]{0,40}: )', s)
    rec = {}
    for part in parts:
        m = re.match(r'^([A-Za-z_][A-Za-z0-9_ ]{0,40}): ?(.*)$', part, re.S)
        if m:
            rec[m.group(1).strip()] = m.group(2)
    return rec

def product_records(obj):
    """Yield dicts that look like product records (contain a p- id value)."""
    if isinstance(obj, dict):
        if any(isinstance(v, str) and PID.match(v) for v in obj.values()):
            yield obj
        for v in obj.values():
            yield from product_records(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from product_records(v)
    elif isinstance(obj, str):
        if 'p-' in obj and ': ' in obj and ' | ' in obj:
            rec = parse_row_string(obj)
            if any(isinstance(v, str) and PID.match(v.strip()) for v in rec.values()):
                yield rec

def load(race):
    eps = []
    for p in feedback_paths(race):
        d = json.load(gzip.open(p))
        b = d.get('body', d)
        eps.append(b)
    return eps
