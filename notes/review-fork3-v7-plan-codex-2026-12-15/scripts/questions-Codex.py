"""Audit the support and simulation assumptions of QX, not a policy selection.
From private/oro with the local builder records. No inference and no agents run.
"""
from collections import Counter, defaultdict
from pathlib import Path
import json
import os
import re
import sys

sys.path[:0] = ['tests', 'forks/fork_1']
import r20_replica_world as rw
import replica_basket as rb

root = Path('../../local-runs/anthony-2026-12-15')
tasks = rw.Store.get().tasks
hidden = {k: t['hidden_needs'] for k, t in tasks.items() if t.get('hidden_needs')}
print('task and property support', {k: [n['field'] for n in needs] for k, needs in hidden.items()})
print('distinct tasks', len(hidden), 'task and property pairs', sum(map(len, hidden.values())))
seen = defaultdict(set)
details = defaultdict(Counter)
stress = defaultdict(Counter)
overlap = defaultdict(set)
examples = set()


def revealed(text, need):
    return text in set(need.get('reveals') or {}) | {need.get('reveal')}


def picks(path):
    plans = defaultdict(list)
    with path.open() as stream:
        for record in map(json.loads, stream):
            head = str(record['request']['messages'][0]['content'])
            if 'You choose the questions a shopping agent' not in head[:220]:
                continue
            answer = (record.get('response') or {}).get('choices') or [{}]
            text = (answer[0].get('message') or {}).get('content') or ''
            try:
                ask = json.loads(text[text.index('{'):text.rindex('}') + 1]).get('ask') or []
            except (ValueError, AttributeError):
                ask = []
            plans[record['episode']].append(ask)
    return plans


def simulate(ids, variants, messages):
    w = (rb.ReplicaBasket(ids, variants=variants) if len(ids) > 1
         else rw.ReplicaWorld(ids[0], search='observed', variants=variants))
    for msg in messages:
        w._contact_customer({'note_text': msg})
    return w


def audit(folder, group):
    cell, arm, seed = folder.name.split('-')
    os.environ['REPLICA_SHOPPER_SEED'] = seed[1:]
    plans = picks(folder/'calls.jsonl')
    count = details[group]
    for e in map(json.loads, (folder/'episodes.jsonl').read_text().splitlines()):
        ids = e['task'].split('+')
        needs = [(i, n) for i in ids for n in hidden.get(i, [])]
        if not needs:
            continue
        overlap[group].add((cell, arm, seed, e['task']))
        w = json.loads((folder/'worlds'/f"X0-{e['task']}.json").read_text())
        vs, msgs = tuple(w['variants']), w['messages']
        run = simulate(ids, vs, msgs)
        assert run.replies == w['replies'], (folder.name, ids)
        routed = getattr(run, 'routed', [ids[0]]*len(msgs))
        if len(ids) > 1:
            assert routed == w['routed']
        by_item = defaultdict(list)
        raw = plans.get(e['episode'], [])
        usable = next((p for p in raw if p), [])
        for pick in usable:
            if isinstance(pick, dict) and str(pick.get('item')).isdigit() and pick.get('label'):
                by_item[int(pick['item'])].append(pick)
        count['episodes'] += 1
        count['plan calls'] += len(raw)
        count['with picks'] += bool(by_item)
        count['messages'] += len(msgs)
        count['repeat target'] += len(routed)-len(set(routed))
        for i, msg in enumerate(msgs):
            count['multi-property'] += len(rw.listed_properties(msg)) > 1
            count['pacing'] += run.shopper_log[i]['kind'] == 'pacing'
        for i, need in needs:
            field = need['field']
            seen[group].add((i, field))
            count['points'] += 1
            at = [idx for idx, target in enumerate(routed) if target == i]
            got = any(revealed(run.replies[k], need) for k in at)
            count['revealed'] += got
            count['no target'] += not at
            count['asked by loose rule, no reveal'] += (not got and any(
                any(rw.names_property(msgs[k], name) for name in [field]+list(need.get('aliases') or []))
                for k in at))
            if len(ids) > 1:
                own = by_item[ids.index(i)+1]
                first = own[0]['label'] if own else ''
                hint = next((p['label'] for p in own if str(p.get('hint') or '').strip()), '')
                count['raw first and hint'] += bool(first and hint)
                count['first differs from hint'] += bool(first and hint and first != hint)
                count['first names property'] += rw.SubjectShopper._names(first, need) == 'full'
                count['any pick names property'] += any(rw.SubjectShopper._names(p['label'], need) == 'full' for p in own)
                if at and hint:
                    count['first routed question with raw hint'] += 1
                    count['raw hint absent from first routed question'] += hint.lower() not in msgs[at[0]].lower()
            # Diagnostic with perfect knowledge of the hidden field. Use the same
            # three positions in each configured world, one field per intervention.
            if not (group.startswith('JC') and arm in ('f3v6', 'f3v5') or group.startswith('v6 K')):
                continue
            kind = rw.L.GoalSpec.load(i).kind
            text = f'What {field} would you like for the {kind}?'
            sc = stress[group+' '+cell]
            alt = simulate(ids, vs, [text]*3)
            for k, reply in enumerate(alt.replies):
                routed_to = alt.routed[k] if len(ids) > 1 else ids[0]
                sc['positions'] += 1
                if routed_to != i:
                    sc['misrouted'] += 1
                elif revealed(reply, need):
                    sc['exact reveal'] += 1
                else:
                    how = alt.shopper_log[k]['kind']
                    sc['miss '+how] += 1
                    if how not in examples:
                        print('exact field miss', folder.name, i, k, text, how, reply)
                        examples.add(how)


for v in [4, 5, 6]:
    home = root / ('f3v6-j5' if v == 6 else f'f3v{v}')
    for k in [2, 3, 4, 5]:
        audit(home / f'K{k}-f3v{v}-s0', f'v{v} K{k}')
for code, sub in [('JC', 'f3v4-jc'), ('JC2', 'f3v5-jc2'), ('JC3', 'f3v6-jc3')]:
    for path in sorted((root/sub).glob('*-f3*-s?')):
        if path.is_dir():
            audit(path, code + (' partner' if path.name.split('-')[1].endswith('c') else ' base'))
for group in sorted(details):
    print(group, 'distinct pairs', len(seen[group]), dict(sorted(details[group].items())))
print('all eligible records', sum(c['episodes'] for c in details.values()),
      'distinct pairs', len(set.union(*seen.values())))
for name in ['JC2 base', 'JC3 base']:
    print(name, 'A paired keys', sum(k[0]=='A' for k in overlap[name]))
for k in sorted(stress):
    print(k, dict(sorted(stress[k].items())))
