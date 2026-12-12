"""Collect store category labels per task and per race from every observation (dict or 'k: v | k: v' strings)."""
import json, gzip, glob, re, pickle, collections
RAWS = {49: '/work/_tensor/oro/harvest/race49-2026-12-10/raw', 50: '/work/_tensor/oro/harvest/race50-2026-12-11/raw',
        51: '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}
OUT = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-6/cache'
CATK = {'area', 'category', 'kind', 'item_section', 'aisle', 'aisle_name', 'department', 'section', 'type_of_goods', 'shelf',
        'shelf_label', 'product_department', 'product_aisle', 'goods_type', 'category_label', 'dept'}
PIPE = re.compile(r'(?:^|\|)\s*([A-Za-z_ ]{2,30}):\s*([^|]{1,80}?)\s*(?=\||$)')
TEXTK = re.compile(r'write_up|description|desc|overview|title|heading|label|name_line|headline|remarks|comments|notes|fine_print', re.I)
for race, raw in RAWS.items():
    per_task = collections.defaultdict(set)
    texts = {}
    for f in glob.glob(raw + '/feedback/*/*.json.gz'):
        body = json.load(gzip.open(f))['body']
        t = body['task_id']
        def rec(d):
            pid = next((v for v in d.values() if isinstance(v, str) and re.match(r'^p-[0-9a-f]{12}$', v)), None)
            for k, v in d.items():
                if isinstance(v, str) and k.strip().lower().replace(' ', '_') in CATK and 2 < len(v) < 80:
                    per_task[t].add(v.strip().lower())
                if pid and isinstance(v, str) and TEXTK.search(k):
                    texts.setdefault(pid, {})[k] = v[:400]
        def walk(o):
            if isinstance(o, dict):
                rec(o)
                for v in o.values():
                    walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)
            elif isinstance(o, str) and ' | ' in o and ': ' in o:
                d = {m.group(1).strip(): m.group(2).strip() for m in PIPE.finditer(o)}
                if d:
                    rec(d)
        for s in body.get('interaction') or []:
            for c in s.get('calls') or []:
                walk(c.get('observation'))
    pickle.dump((dict(per_task), texts), open(f'{OUT}/labels{race}.pkl', 'wb'))
    allc = set().union(*per_task.values())
    print(race, 'tasks with labels', sum(1 for v in per_task.values() if v), 'distinct labels', len(allc), 'listing texts', len(texts))
