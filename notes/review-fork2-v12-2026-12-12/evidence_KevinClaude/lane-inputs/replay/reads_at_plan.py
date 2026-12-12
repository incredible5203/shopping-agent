# Offline, no model, no network: load fork_2 agent_v12.py with the review harness's stubbed ProxyClient (copied
# read-only from forks/fork_2/checks/finish.py by the earlier review), feed every race observation of a run up to its
# first shopper message through the agent's own unspelled/absorb, then read the agent's own category key, key table and
# full-record counts per category label. Measures: can shelf_order (SHELF_MIN_READ=30 full records of one item) fire at
# plan time; how large is the plan prompt's key listing (for heavy_plan_fits).
import sys, os, json, gzip, glob, collections, re
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-replay')
import harness as H

V12 = '/work/_tensor/oro/private/oro/forks/fork_2/agent_v12.py'
m, client = H.load(V12)
RAW = {'r50': '/work/_tensor/oro/harvest/race50-2026-12-11/raw', 'r51': '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}
AG = {'train50': ('r50', '06b1a93e-1129-7e5d-8000-8f587de472cd'), 'train51': ('r51', '06b1c18e-4993-77b8-8000-9f3b3fb20d6a'),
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


def tool_schemas(calls):
    props = collections.defaultdict(dict)
    for name, args, obs in calls:
        for k, v in (args or {}).items():
            t = 'integer' if isinstance(v, int) and not isinstance(v, bool) else 'array' if isinstance(v, list) else 'string'
            props[name][k] = {'type': t}
    return [{'type': 'function', 'function': {'name': n, 'description': n, 'parameters': {'type': 'object', 'properties': p, 'required': []}}}
            for n, p in props.items()]


def state_at_first_message(body):
    calls = []
    first_msg_step = None
    for k, s in enumerate(body.get('interaction') or []):
        if s.get('shopper_message') and first_msg_step is None:
            first_msg_step = k
            break
        for c in s.get('calls') or []:
            calls.append((c.get('tool_name'), c.get('args') or {}, c.get('observation')))
    if first_msg_step is None:
        return None
    gen = [{'type': 'function', 'function': {'name': n, 'description': n.replace('_', ' '), 'parameters': {'type': 'object', 'properties': p, 'required': r}}} for n, p, r in H.TOOLS]
    ep = m.Loom({'environment': {'policy_view': {'query': 'offline case', 'tools': gen + tool_schemas(calls), 'max_steps': 60}, 'binding': {}}})
    ep.no_credit = True
    ep.roles = dict(H.ROLES)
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
    return ep, first_msg_step


def main():
    out = collections.defaultdict(list)
    for tag in sys.argv[1:]:
        race, vid = AG[tag]
        for val, body in episodes(race, vid):
            got = state_at_first_message(body)
            if not got:
                continue
            ep, step = got
            try:
                ck = ep.category_key()
            except Exception:
                ck = None
            per = collections.Counter()
            for ident in ep.seen_order:
                rec = ep.full.get(ident)
                if rec:
                    per[str(rec.get(ck) or 'listings') if ck else 'listings'] += 1
            try:
                table = ep.key_table()
            except Exception:
                table = []
            listing_chars = sum(len(f'  {i}. {name} (on {c} of {c} read; 4 different values): ' + ' | '.join(vals)) + 10 for i, (label, name, c, vals) in enumerate(table, 1))
            out[tag].append({'task': body['task_id'], 'val': val[:8], 'step': step, 'full': len(ep.full), 'rows': len(ep.rows),
                             'max_per_label': max(per.values()) if per else 0, 'labels': len(per), 'table_rows': len(table),
                             'listing_chars': listing_chars, 'cat_key': ck})
        rows = out[tag]
        print(tag, 'runs with a message', len(rows))
    json.dump(out, open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/lane-inputs/replay/reads_at_plan.json', 'w'))


main()
