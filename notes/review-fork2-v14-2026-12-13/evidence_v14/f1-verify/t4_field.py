"""F1-D, independent recount, plus a decomposition the reviewer did not make: for every (read record, heard need)
pair in races 49-51 on which silent_hold could act (need not strictly held, no key named/bound for the property),
which test makes the line "not silent": v13's existing text test over top-level strings, or only F1's facts test?

Data: harvest observations through engine51.feed (the agent's own unspelled + absorb); heard needs from the
template-parsed shopper replies (ev/work/raceN/parsedN.pkl). Read-only. No model, no network.
Usage: python3 -I t4_field.py RACE
"""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/e2-judge/replay')
import collections
import glob
import gzip
import json
import pickle
import re
import engine51 as E

RACE = int(sys.argv[1])
HARV = {49: '/work/_tensor/oro/harvest/race49-2026-12-10', 50: '/work/_tensor/oro/harvest/race50-2026-12-11', 51: '/work/_tensor/oro/harvest/race51-2026-12-12'}[RACE]
_, PARSED, _ = pickle.load(open(f'/tmp/claude-1001/s/316611170844/scratchpad/v14wf/ev/work/race{RACE}/parsed{RACE}.pkl', 'rb'))
E.PATHS.update({'v13': '/work/_tensor/oro/private/oro/forks/fork_2/agent_v13.py', 'v14': '/work/_tensor/oro/private/oro/forks/fork_2/agent.py'})
VER = {v: E.Version(v) for v in ('v13', 'v14')}


def main():
    tasks = collections.defaultdict(lambda: {'calls': [], 'needs': set(), 'acc': set(), 'fail': set()})
    for f in glob.glob(HARV + '/raw/feedback/**/*.json.gz', recursive=True):
        try:
            b = json.load(gzip.open(f)).get('body') or {}
        except Exception:
            continue
        if not b.get('interaction'):
            continue
        t = tasks[b['task_id']]
        calls = E.calls_of(b)
        t['calls'].append(calls)
        for c in calls:
            x = PARSED.get((b['task_id'], c['reply'])) if c['reply'] else None
            if x and not x.get('ref') and x.get('prop') and x.get('value'):
                t['needs'].add(f"{x['prop']}: {x['value']}")
        if b.get('termination_code') == 'placed_order':
            k = E.final_buy(calls)
            if k is not None:
                (t['acc'] if b.get('passed') else t['fail']).update(E.cart_at(calls, k))
    cnt = collections.Counter()
    flips, text_examples = [], []
    for tid, t in sorted(tasks.items()):
        if not t['needs']:
            continue
        eps = {}
        for v, V in VER.items():
            ep, _ = V.loom([c for cs in t['calls'] for c in cs], 60)
            for cs in t['calls']:
                E.feed(ep, cs, len(cs))
            ep.items = [V.m.Item('item', 'item', 1, sorted(t['needs']))]
            eps[v] = (V.m, ep)
        m, ep = eps['v14']
        m13, ep13 = eps['v13']
        for ident in list(ep.full):
            for need in sorted(t['needs']):
                prop, _, value = need.partition(':')
                value = m._bare_value(value).strip()
                cnt['pairs'] += 1
                try:
                    s13, s14 = ep13.silent_on(ident, need), ep.silent_on(ident, need)
                except Exception as exc:
                    cnt['exc'] += 1
                    continue
                if s14 and not s13:
                    cnt['BREAK v14 True v13 False'] += 1
                if not value or ep.prop_pairs(ident, prop.strip()) or ep.bound_pairs(ident, prop.strip(), value):
                    cnt['keyed (prop/bound pairs)'] += 1
                    continue
                strict = ep.need_holds(ident, need, True)
                record = ep.full.get(ident) or {}
                text = ' '.join(str(v) for k, v in record.items() if isinstance(v, str))
                th = m._near_holds(value, text)
                fh = any(m._near_holds(value, str(v)) for v in (m._fact_block(record) or {}).values())
                tag = 'strict-held' if strict else 'reachable'
                cnt[f'unkeyed {tag}'] += 1
                if th:
                    cnt[f'unkeyed {tag}: v13 text test hits'] += 1
                    if not strict and len(text_examples) < 400:
                        hits = [k for k, v in record.items() if isinstance(v, str) and m._near_holds(value, v)]
                        text_examples.append({'task': tid, 'id': ident, 'need': need, 'keys': hits[:4], 'standing': 'accepted' if ident in t['acc'] else 'failing-only' if ident in t['fail'] else 'never'})
                elif fh:
                    cnt[f'unkeyed {tag}: only F1 facts test hits'] += 1
                    keys = [(k, str(v)[:60]) for k, v in (m._fact_block(record) or {}).items() if m._near_holds(value, str(v))]
                    flips.append({'task': tid, 'id': ident, 'need': need, 'strict': strict, 'keys': keys, 'standing': 'accepted' if ident in t['acc'] else 'failing-only' if ident in t['fail'] else 'never'})
                else:
                    cnt[f'unkeyed {tag}: silent in both'] += 1
                if s13 != (not th and not fh and not strict or s13):
                    pass
                if (s13 and not s14) != (not th and fh):
                    cnt['decomposition mismatch'] += 1
    print(f'race {RACE}:', dict(cnt))
    print('F1-only flips (all pairs, no category filter):', len(flips), '; reachable (not strict-held):', sum(not f['strict'] for f in flips))
    for f in flips:
        print('  FLIP', f['task'], f['id'], repr(f['need']), f['keys'][:2], f['standing'], 'strict' if f['strict'] else '')
    keyc = collections.Counter(k for e in text_examples for k in e['keys'])
    print('top-level string keys that carry the v13 text hits on reachable unkeyed pairs:', keyc.most_common(8))
    json.dump({'flips': flips, 'text': text_examples}, open(f'/tmp/claude-1001/s/316611170844/scratchpad/v14wf/f1-verify/out/t4_race{RACE}.json', 'w'), indent=0)


if __name__ == '__main__':
    main()
