"""Audit the paid smoke runs run66-run71 (read-only): per episode verdicts, capped calls, D1/D3 trace events."""
import collections, glob, json, os, sys
EVAL = '/work/_tensor/oro/private/oro/forks/fork_2/eval'
RUNS = {66: 'run66-f2v13-subject-replica', 67: 'run67-f2v13-basket4-subject', 68: 'run68-f2v14-subject-replica',
        69: 'run69-f2v14-basket4-subject', 70: 'run70-f2v14-subject-replica-rerun', 71: 'run71-f2v14-basket4-rerun',
        64: 'run64-f2v12-subject-replica', 65: 'run65-f2v12-basket4-subject'}


def episodes(k):
    return [json.loads(l) for l in open(f'{EVAL}/{RUNS[k]}/episodes.jsonl')]


def calls(k):
    out = collections.defaultdict(list)
    for l in open(f'{EVAL}/{RUNS[k]}/calls.jsonl'):
        d = json.loads(l)
        out[d['episode']].append(d)
    return out


def events(k, ep):
    p = f"{EVAL}/{RUNS[k]}/events/{ep['episode'].replace(':', '-')}.json"
    return json.load(open(p)) if os.path.exists(p) else None


def verdict(ep):
    v = ep['verdict']
    if 'parts' in v or 'details' in v and v['details'] and isinstance(v['details'][0], dict):
        d = v['details'][0] if 'details' in v and v['details'] and isinstance(v['details'][0], dict) else v
        parts = [p.get('category') for p in d.get('parts', [])]
        return v.get('category'), parts
    return v.get('category'), None


def summary(k):
    cl = calls(k)
    rows = []
    for ep in episodes(k):
        ev = events(k, ep) or []
        capped = [c for c in cl[ep['episode']] if c.get('capped')]
        kinds = collections.Counter(e['kind'] for e in ev)
        d13 = [(e['kind'], e.get('line'), e.get('need'), e.get('best'), e.get('moved')) for e in ev
               if e['kind'] in ('silent_search', 'pick_swap')]
        fails = [e for e in ev if e['kind'] == 'llm_fail']
        cat, parts = verdict(ep)
        rows.append(dict(task=ep['task'], cat=cat, parts=parts, capped=len(capped),
                         capped_models=collections.Counter(c['model'] for c in capped),
                         llm_fail=len(fails), d13=d13, cost=ep['cost_usd'], orders=ep['orders'], declines=ep['declines'],
                         steps=len(ep['world_calls'])))
    return rows


if __name__ == '__main__':
    for k in [int(x) for x in sys.argv[1:]]:
        print(f'=== run{k} {RUNS[k]}')
        tot = collections.Counter()
        for r in summary(k):
            tot[r['cat']] += 1
            tot['capped'] += r['capped']
            print(f"  {r['task'][:60]:60s} {r['cat']:22s} parts={r['parts']} capped={r['capped']}{dict(r['capped_models']) if r['capped'] else ''} "
                  f"llm_fail={r['llm_fail']} steps={r['steps']} d1d3={r['d13']}")
        print('  TOTAL', dict(tot))
