"""Check the first-rank intervention and the proposed KL design without model calls.
Run from private/oro. Only the original question's property is replaced, keeping
target, slot and suffix fixed. This is a local sensitivity test, not a rollout.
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
os.environ['REPLICA_SHOPPER_SEED'] = '0'
for k in (2, 3):
    variants = ('race48_contract', 'subject_shopper', 'several_lines', 'unit_counts')
    config, total = Counter(), Counter()
    for ids in rb.long_baskets(k):
        world = rb.ReplicaBasket(ids, variants=variants)
        shape = world.several_lines_form()
        config[shape, 'repeated unit' if max(world.unit_counts) > 1 else 'single units'] += 1
        total.update(world.unit_counts)
    print('KL', k, sum(config.values()), 'form and unit targets', dict(sorted(config.items())),
          'quantities', dict(sorted(total.items())))

for stage in ('f3v6-j5', 'f3v6-jc3'):
    groups = defaultdict(Counter)
    examples = []
    for path in sorted((root/stage).glob('*-f3v6-s?')):
        cell = path.name.split('-')[0]
        if stage == 'f3v6-j5' and cell not in ('K2','K3','K4','K5'):
            continue
        os.environ['REPLICA_SHOPPER_SEED'] = path.name[-1]
        plans = {}
        for call in map(json.loads, (path/'calls.jsonl').open()):
            if 'You choose the questions a shopping agent' not in str(call['request']['messages'][0])[:220]:
                continue
            raw = call['response']['choices'][0]['message']['content'] or ''
            try:
                picks = json.loads(raw[raw.index('{'):raw.rindex('}')+1])['ask']
            except (ValueError, KeyError):
                continue
            plans.setdefault(call['episode'], picks)
        for e in map(json.loads, (path/'episodes.jsonl').open()):
            ids = e['task'].split('+')
            if not any(rw.Store.get().tasks[i].get('hidden_needs') for i in ids):
                continue
            w = json.loads((path/'worlds'/f"X0-{e['task']}.json").read_text())
            variants, msgs = tuple(w['variants']), w['messages']
            targets = w.get('routed') or [ids[0]]*len(msgs)
            stats = groups[cell]
            for i in ids:
                req = rw.Store.get().tasks[i].get('hidden_needs') or []
                if not req:
                    continue
                stats['hidden goals'] += 1
                picks = [p for p in plans.get(e['episode'], []) if p.get('item') == ids.index(i) + 1 and p.get('label')]
                if i not in targets or not picks:
                    stats['unasked or no picks'] += 1
                    continue
                j = targets.index(i)
                old = msgs[j]
                match = re.fullmatch(r'What (.+?) would you like for the (.+?)\?', old, re.I)
                if not match or len(rw.listed_properties(old)) != 1:
                    stats['other wording or width'] += 1
                    continue
                stats['single first questions'] += 1
                label = picks[0]['label']
                changed = 'What '+label+' would you like for the '+match[2]+'?'
                if old.lower() == changed.lower():
                    stats['rank one already'] += 1
                    continue
                new = (rb.ReplicaBasket(ids, variants=variants) if len(ids) > 1
                       else rw.ReplicaWorld(i, search='observed', variants=variants))
                for q in msgs[:j] + [changed]:
                    new._contact_customer({'note_text': q})
                assert w['replies'][:j] == new.replies[:j]
                target = new.routed[j] if len(ids) > 1 else i
                before = sum(rb._reveal_text(w['replies'][j], n) for n in req)
                after = sum(rb._reveal_text(new.replies[j], n) for n in req) if target == i else 0
                stats['different text'] += 1
                stats['gains'] += int(after > before)
                stats['losses'] += int(before > after)
                if cell.startswith('K'):
                    examples.append((cell, i, old, changed, before, after))
    for k in sorted(groups):
        print(stage, k, dict(sorted(groups[k].items())))
    for example in examples:
        print(example)
