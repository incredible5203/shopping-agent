# Independent count (no agent code): unique listing ids seen with an attribute block before the first shopper message.
import sys, json, collections, re, statistics, pickle
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-4')
import loadr
IDRE = re.compile(r'^p-[0-9a-f]{6,}$')
CATK = re.compile(r'categ|section|depart|aisle|shelf|^kind$|^area$', re.I)
FREE = re.compile(r'desc|overview|headline|title|text|remark|note|print', re.I)

def scalars(d):
    return {k: v for k, v in d.items() if isinstance(v, (str, int, float)) and not isinstance(v, bool)}

def parse_str(x):
    if not isinstance(x, str) or ' | ' not in x:
        return None
    fields = {}
    for f in x.split(' | '):
        if ':' in f:
            k, v = f.split(':', 1)
            fields[k.strip()] = v.strip()
    ident = fields.get('id') or next((v for v in fields.values() if IDRE.match(v)), None)
    if not ident or not IDRE.match(ident):
        return None
    return ident, fields

def records(obs, out):
    def walk(x, depth=0):
        if depth > 7:
            return
        if isinstance(x, dict):
            ident = next((v.strip() for v in x.values() if isinstance(v, str) and IDRE.match(v.strip())), None)
            if ident:
                cat = next((v for k, v in x.items() if isinstance(v, str) and CATK.search(k)), None)
                full = any(isinstance(v, dict) and len(scalars(v)) >= 2 for v in x.values())
                full_loose = full or any(isinstance(v, list) and len(v) >= 2 and all(isinstance(e, dict) for e in v) and not any(IDRE.match(str(ev)) for e in v for ev in e.values()) for v in x.values())
                out.append((ident, cat, full, full_loose))
            for v in x.values():
                walk(v, depth + 1)
        elif isinstance(x, list):
            for v in x:
                walk(v, depth + 1)
        elif isinstance(x, str):
            got = parse_str(x)
            if got:
                ident, fields = got
                cat = next((v for k, v in fields.items() if CATK.search(k)), None)
                eq = [k for k, v in fields.items() if v.count('=') >= 2 and not FREE.search(k)]
                eq_loose = [k for k, v in fields.items() if v.count('=') >= 2]
                out.append((ident, cat, bool(eq), bool(eq_loose)))
    walk(obs)

def first_msg_state(body):
    recs = []
    step = None
    for k, s in enumerate(body.get('interaction') or []):
        if s.get('shopper_message') or s.get('message'):
            step = k
            break
        for c in s.get('calls') or []:
            records(c.get('observation'), recs)
    catof = {}
    for ident, cat, f, fl in recs:
        if cat:
            catof[ident] = cat
    full = {}
    loose = {}
    for ident, cat, f, fl in recs:
        if f:
            full[ident] = catof.get(ident, '?')
        if fl:
            loose[ident] = catof.get(ident, '?')
    return step, full, loose

res = {}
for race, who in (('r50', 'train'), ('r51', 'train'), ('r49', 'sasu_v8'), ('r50', 'sasu_v8'), ('r51', 'sasu_v8')):
    vid = dict(loadr.agents(race))[who]
    rows = []
    for val, b in loadr.episodes(race, vid):
        step, full, loose = first_msg_state(b)
        if step is None:
            rows.append({'task': b['task_id'], 'val': val[:8], 'msg': False, 'full': len(full), 'loose': len(loose)})
            continue
        per = collections.Counter(full.values())
        perl = collections.Counter(loose.values())
        rows.append({'task': b['task_id'], 'val': val[:8], 'msg': True, 'step': step, 'full': len(full), 'loose': len(loose),
                     'per': dict(per), 'max_per': max(per.values()) if per else 0, 'max_per_loose': max(perl.values()) if perl else 0,
                     'unknown_cat': per.get('?', 0)})
    res[(race, who)] = rows
    m = [r for r in rows if r['msg']]
    print(race, who, 'runs', len(rows), 'with a message', len(m),
          '| total full: max', max(r['full'] for r in m), 'median', statistics.median(r['full'] for r in m), '>=30:', sum(r['full'] >= 30 for r in m),
          '| loose max', max(r['loose'] for r in m), '>=30:', sum(r['loose'] >= 30 for r in m),
          '| max per category: max', max(r['max_per'] for r in m), 'median', statistics.median(r['max_per'] for r in m),
          '>=30:', sum(r['max_per'] >= 30 for r in m), '| loose per cat max', max(r['max_per_loose'] for r in m),
          '| unknown cat runs', sum(1 for r in m if r['unknown_cat']))
pickle.dump(res, open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-4/fullcount3.pkl', 'wb'))
