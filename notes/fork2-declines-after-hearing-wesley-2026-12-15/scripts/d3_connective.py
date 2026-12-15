"""Declines after hearing, part 3: did the run carry the reply's connecting words into the value it then looked for?

A shopper states a held-back requirement in a phrase such as "I need style showing moccasin" or "I'm dead set on form
factor coming in as sodimm". The pipeline's reveal parse knows each phrase's template, so it knows the value
("moccasin", "sodimm") and the words that join the property to it ("showing", "coming in as"). A run that then searches
for "showing moccasin", or writes "coming in as sodimm" to the shopper, has taken a joining word into the value: no
listing states it, and a line that states "moccasin" does not match it word for word.

For runs of `train`, the source and the best five, races 50-54 (the builder's v21 replay folders; read only), that
heard a held-back requirement (`ref` reveals left out): whether any search, browse or message argument after the
hearing holds the last joining word directly before the value's first word, and how those runs ended.

usage: python3 -I -B d3_connective.py REPO_ROOT WORK_ROOT RACE [RACE ...]
"""
import collections
import json
import os
import pickle
import re
import sys

sys.dont_write_bytecode = True
root, work_root = sys.argv[1], sys.argv[2]
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/v21-instruments/replay'))
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/e2-judge/replay'))
import engine51 as E  # noqa: E402
import roles_v21 as R  # noqa: E402

GROUPS = ('train', 'sasu_v8', 'best five')


def words(text):
    return re.sub(r'[^a-z0-9]+', ' ', str(text).lower()).split()


def has(seq, sub):
    n = len(sub)
    return n > 0 and any(seq[i:i + n] == sub for i in range(len(seq) - n + 1))


rows = []
joins = collections.Counter()
for race in [int(r) for r in sys.argv[3:]]:
    work = os.path.join(work_root, f'v21-replay{race}')
    eps = pickle.load(open(os.path.join(work, f'eps{race}.pkl'), 'rb'))
    R.load(E, os.path.join(work, f'roles{race}.json'))
    _, parsed, _ = pickle.load(open(os.path.join(work, f'parsed{race}.pkl'), 'rb'))
    passes = collections.Counter(e['agent'] for e in eps if e['body'] and e['body'].get('passed'))
    best = {a for a, _ in sorted(((a, n) for a, n in passes.items() if a not in ('train', 'sasu_v8')), key=lambda x: -x[1])[:5]}
    located = set()
    for e in eps:
        b = e['body']
        if b and b.get('passed') and b.get('termination_code') == 'placed_order':
            located.add(b['task_id'])
    for e in eps:
        b = e['body']
        if not b:
            continue
        group = 'train' if e['agent'] == 'train' else 'sasu_v8' if e['agent'] == 'sasu_v8' else 'best five' if e['agent'] in best else None
        if not group:
            continue
        t = b['task_id']
        calls = E.calls_of(b)
        heard = []
        for k, x in enumerate(calls):
            if x['role'] != 'ask':
                continue
            obs = E.unwrap(x['obs'])
            reply = obs.get('value') if isinstance(obs, dict) else obs if isinstance(obs, str) else ''
            p = parsed.get((t, reply)) if isinstance(reply, str) else None
            if p and not p.get('ref'):
                heard.append((k, p))
        if not heard:
            continue
        carried, joined_any = [], False
        for k, p in heard:
            template = p.get('template') or ('', '')
            before = str(template[0])
            join = words(before.split('{P}', 1)[1]) if '{P}' in before else words(before)[-1:]
            value = words(p.get('value'))
            if not join or not value:
                continue
            joined_any = True
            joins[' '.join(join)] += 0
            pair = [join[-1], value[0]]
            for x in calls[k + 1:]:
                if x['role'] in ('search', 'browse', 'ask'):
                    if has(words(json.dumps(x['args'], ensure_ascii=False)), pair):
                        carried.append((' '.join(join), str(p.get('value')), x['role']))
                        joins[' '.join(join)] += 1
                        break
        if not joined_any:
            continue
        if b.get('passed'):
            end = 'passed'
        elif b.get('termination_code') == 'declined' and b.get('failure_category') == 'request_not_met':
            end = 'declined (request_not_met)'
        else:
            end = 'failed otherwise'
        rows.append({'race': race, 'group': group, 'agent': e['agent'], 'task': t, 'end': end, 'located': t in located,
                     'carried': carried, 'roles': sorted({c[2] for c in carried})})
    del eps

print('Runs that heard a held-back requirement, races ' + ', '.join(sys.argv[3:]) + ': did a later search, browse or message hold the joining word before the value?')
for g in GROUPS:
    rs = [r for r in rows if r['group'] == g]
    if not rs:
        continue
    car = [r for r in rs if r['carried']]
    clean = [r for r in rs if not r['carried']]
    print(f'   {g:9s} heard runs {len(rs):4d} ({len({r["agent"] for r in rs})} agent(s)); carried the joining word {len(car)} ({len(car) / len(rs):.1%})')
    for name, sub in (('carried', car), ('did not', clean)):
        if sub:
            ends = collections.Counter(r['end'] for r in sub)
            print(f'      {name:8s} {len(sub):4d}: ' + '; '.join(f'{k} {v} ({v / len(sub):.0%})' for k, v in sorted(ends.items())))
    if car:
        by = collections.Counter(r['race'] for r in car)
        print('      carried, by race: ' + ', '.join(f'{k}: {v}' for k, v in sorted(by.items())) + '; where: ' + str(dict(collections.Counter(x for r in car for x in r['roles']))))
        ex = collections.Counter(f'"{c[0]}" + "{c[1]}"' for r in car for c in r['carried'])
        print('      phrases: ' + '; '.join(f'{k} x{v}' for k, v in ex.most_common(12)))
print()
print('Joining words seen in the heard replies (count of runs that carried each): ' + '; '.join(f'"{k}" {v}' for k, v in joins.most_common()))
