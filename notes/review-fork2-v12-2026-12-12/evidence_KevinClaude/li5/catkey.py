# LI-5 verification: category key at plan time, v12's choice vs the source's scoring formula, on race 50/51 runs of
# train and sasu_v8. Offline: fork_2 agent_v12.py loaded with a stubbed proxy client (no model, no network); the source
# and control copy are NOT executed: the source's better_key score (control/agent_v8.py:2618-2624) is restated here.
import sys, os, json, gzip, glob, collections, re, types, importlib.util
sys.dont_write_bytecode = True

V12 = '/work/_tensor/oro/private/oro/forks/fork_2/agent_v12.py'


class Reply:
    def __init__(self, data=None, error=None):
        self.data, self.error = data, error


def load(path):
    stub = types.ModuleType('src.agent.proxy_client')

    class ProxyClient:
        def __init__(self, **kwargs):
            pass

        def post_verbose(self, route, body):
            return Reply(None, {'status': 503, 'body': 'offline'})
    stub.ProxyClient = ProxyClient
    for name in ('src', 'src.agent'):
        sys.modules.setdefault(name, types.ModuleType(name))
    sys.modules['src.agent.proxy_client'] = stub
    spec = importlib.util.spec_from_file_location('li5_v12', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.time.sleep = lambda s: None
    return module


m = load(V12)
RAW = {'r49': '/work/_tensor/oro/harvest/race49-2026-12-10/raw', 'r50': '/work/_tensor/oro/harvest/race50-2026-12-11/raw', 'r51': '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}
AGENTS = {'sasu49': ('r49', '06b18422-cab0-7988-8000-c61201e76116'), 'train50': ('r50', '06b1a93e-1129-7e5d-8000-8f587de472cd'), 'train51': ('r51', '06b1c18e-4993-77b8-8000-9f3b3fb20d6a'),
          'sasu50': ('r50', '06b18422-cab0-7988-8000-c61201e76116'), 'sasu51': ('r51', '06b18422-cab0-7988-8000-c61201e76116')}


def episodes(race, vid):
    raw = RAW[race]
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    rid = next(a['race_id'] for a in sel if a['agent_version_id'] == vid)
    doc = json.load(gzip.open(f'{raw}/race/{rid}/{vid}/problems.json.gz'))
    for group in doc['body'].get('generated_results') or []:
        for item in (group.get('items') or {}).get('items') or []:
            eid = item['episode_result_id']
            p = glob.glob(f'{raw}/feedback/{eid[:2]}/{eid}.json.gz')
            if p:
                yield item['validator_hotkey'], json.load(gzip.open(p[0]))['body']


def schemas_from_calls(calls):
    props = collections.defaultdict(dict)
    for name, args, obs in calls:
        for k, v in (args or {}).items():
            t = 'integer' if isinstance(v, int) and not isinstance(v, bool) else 'array' if isinstance(v, list) else 'object' if isinstance(v, dict) else 'string'
            props[name][k] = {'type': t}
    return [{'type': 'function', 'function': {'name': n, 'description': n, 'parameters': {'type': 'object', 'properties': p}}} for n, p in props.items()]


def state(body):
    calls, first = [], None
    for k, s in enumerate(body.get('interaction') or []):
        if s.get('message') or s.get('shopper_message'):
            first = k
            break
        for c in s.get('calls') or []:
            calls.append((c.get('tool_name'), c.get('args') or {}, c.get('observation')))
    if first is None:
        return None
    ep = m.Loom({'environment': {'policy_view': {'query': 'offline', 'tools': schemas_from_calls(calls), 'max_steps': 60}, 'binding': {}}})
    ep.no_credit = True
    for name, args, obs in calls:
        if obs is None:
            continue
        try:
            seen = ep.unspelled(name, obs)
        except Exception:
            seen = obs
        try:
            ep.absorb(seen)
        except Exception:
            pass
    return ep, first


def candidates(ep):
    counts, present = {}, {}
    for row in ep.rows.values():
        for key, value in row.items():
            if isinstance(value, str) and 0 < len(value) <= 40 and not re.search(r'\d{3}', value):
                counts.setdefault(key, set()).add(value)
                present[key] = present.get(key, 0) + 1
    total = max(1, len(ep.rows))
    known = ep.labels()
    out = {}
    for key, values in counts.items():
        if present[key] < 0.8 * total or len(values) > 40:
            continue
        listed = sum(1 for v in values if v.strip().lower() in known) / len(values)
        mean = sum(len(v) for v in values) / len(values)
        out[key] = dict(listed=listed, n=len(values), present=present[key], mean=mean, shelf=m._shelf_named(key))
    return out


def source_choice(c):
    best = None
    for key, d in c.items():
        score = (-d['listed'], d['n'], -d['present'], -d['mean'])
        if best is None or score < best[0]:
            best = (score, key)
    return best[1] if best else None


def main():
    res = {}
    for tag in sys.argv[1:]:
        race, vid = AGENTS[tag]
        rows = []
        for val, body in episodes(race, vid):
            got = state(body)
            if not got:
                rows.append({'task': body['task_id'], 'val': val[:8], 'msg': False})
                continue
            ep, step = got
            c = candidates(ep)
            try:
                v12 = ep.category_key()
            except Exception as e:
                v12 = 'ERR ' + type(e).__name__
            src = source_choice(c)
            rows.append({'task': body['task_id'], 'val': val[:8], 'msg': True, 'step': step, 'rows': len(ep.rows),
                         'v12': v12, 'src': src, 'cands': {k: [d['n'], d['present'], round(d['listed'], 2), d['shelf']] for k, d in c.items()}})
        res[tag] = rows
        withmsg = [r for r in rows if r['msg']]
        print(f'== {tag}: runs {len(rows)}, with a message {len(withmsg)}')
        print('   v12 key:', dict(collections.Counter(r['v12'] for r in withmsg)))
        print('   source-formula key:', dict(collections.Counter(r['src'] for r in withmsg)))
        diff = [r for r in withmsg if r['v12'] != r['src']]
        print('   differ:', len(diff), 'tasks', len({r['task'] for r in diff}))
        for r in diff[:8]:
            print('     ', r['task'], r['val'], 'v12', r['v12'], 'src', r['src'], 'rows', r['rows'], r['cands'])
    json.dump(res, open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/li5/catkey49.json', 'w'))


main()
