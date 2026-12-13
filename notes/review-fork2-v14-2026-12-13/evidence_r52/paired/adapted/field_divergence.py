"""Where each failed run of an agent first parts from the runs that passed the same task, anywhere in the field.

Reads the public race feedback harvested by notes/qualifying-replica/collect.py (kept outside the repository). Nothing
downloaded is executed. Request texts are not public, so a failed run is compared with what passing runs did, heard
and bought (paired_compare.py does this against one other agent; this compares against every passing run).

Definitions (as in race_order_probe.py and paired_compare.py, with the reply classes of shopper_replies.py):
- **heard:** the properties a requirement-class shopper reply names, from the task's question vocabulary;
- **held back:** a property heard in at least two runs of the task across the field;
- **accepted listings:** listings in the final cart of a passing order.

Each failed run of the agents named gets one first stage:
1. **no run passed:** no run in the field passed the task. Split by ending (declined; ordered without hearing every
   held-back property; ordered having heard them all).
2. **dialogue:** the run missed a held-back property that most passing runs heard. Split by how it was asked (never,
   only inside a stack of properties, alone). The dialogue comes before the ending in time, so it is tested first.
3. **ending:** the run heard what most passing runs heard, declined, and some passing run ordered. Split by how far it
   got with an accepted listing (never shown, shown, opened, carted).
4. **choice:** heard what most passing runs heard, ordered something no passing run ordered. Split by whether the
   order holds any accepted listing.
5. **same order:** heard what most passing runs heard and ordered what a passing run ordered, and still failed.

Usage: python3 -I field_divergence.py RAW_DIR --agents NAME [NAME ...] [--validator PREFIX] [--rows OUT.jsonl]
"""
import argparse
import collections
import glob
import gzip
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[4] / 'notes' / 'qualifying-replica'))
import race_order_probe as O  # noqa: E402
import race_process_probe as P  # noqa: E402
import shopper_replies as S  # noqa: E402

PID = re.compile(r'p-[0-9a-f]{12}')
OPEN = re.compile(r'inspect|read|detail|view|open|look|item|product', re.I)
OPEN_ROLE = {'w-0a1d70c91597': {'DataFullSpecs', 'OptionsLineUp'}}  # DEPARTURE D3: race-52 detail tools the regex misses


def load(raw):
    selection = json.load(open(raw + '/race-selection.json'))['agents']
    runs = []
    for agent in selection:
        doc = json.load(gzip.open(f"{raw}/race/{agent['race_id']}/{agent['agent_version_id']}/problems.json.gz"))
        for group in (doc.get('body') or {}).get('generated_results') or []:
            for item in (group.get('items') or {}).get('items') or []:
                paths = glob.glob(f"{raw}/feedback/{item['episode_result_id'][:2]}/{item['episode_result_id']}.json.gz")
                if not paths:
                    continue
                body = json.load(gzip.open(paths[0]))['body']
                cart, pairs, seen, opened, carted = {}, [], set(), set(), set()
                for step in body.get('interaction') or []:
                    for call in step.get('calls') or []:
                        name, obs, args = str(call.get('tool_name')), call.get('observation'), call.get('args') or {}
                        seen |= set(PID.findall(json.dumps(obs)))
                        arg_ids = set(PID.findall(json.dumps(args)))
                        lines = O.M.cart_lines(obs, body.get('family')) if isinstance(obs, dict) else None
                        if lines is not None:
                            cart = {i: q for i, q in lines}
                            carted |= {i for i, q in lines if q > 0}
                            continue
                        rows = O.whole_selection(args)
                        if rows is not None and isinstance(obs, dict) and (any(v is True for v in obs.values()) or any(isinstance(v, dict) and any(x is True for x in v.values()) for v in obs.values())):  # DEPARTURE D2
                            cart = {i: q for i, q in rows}
                            carted |= {i for i, q in rows if q > 0}
                            continue
                        update = O.line_update(obs)
                        if update:
                            cart[update[0]] = update[1]
                            if update[1] > 0:
                                carted.add(update[0])
                            continue
                        if len(arg_ids) <= 3 and (OPEN.search(name) or name in OPEN_ROLE.get(body.get('family'), ())):
                            opened |= arg_ids
                    if step.get('shopper_message'):
                        text = ' '.join(str(v) for c in step.get('calls') or [] for v in (c.get('args') or {}).values() if isinstance(v, str))
                        pairs.append((text, str(step['shopper_message'])))
                runs.append({'agent': agent['agent_name'], 'task': body['task_id'], 'validator': item['validator_hotkey'],
                             'passed': bool(body.get('passed')), 'category': body.get('failure_category') or ('correct' if body.get('passed') else None),
                             'placed': body.get('termination_code') == 'placed_order', 'order': frozenset(i for i, q in cart.items() if q > 0),
                             'pairs': pairs, 'seen': seen, 'opened': opened, 'carted': carted, 'steps': body.get('step_count')})
    return runs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('raw')
    ap.add_argument('--agents', nargs='+', required=True)
    ap.add_argument('--validator', default='')
    ap.add_argument('--rows')
    args = ap.parse_args()
    runs = load(args.raw)
    by_task = collections.defaultdict(list)
    for r in runs:
        by_task[r['task']].append(r)
    vocab = {t: sorted({p for r in g for m, _ in r['pairs'] for p in P.asked_properties(m) if 2 < len(p) < 40}, key=len, reverse=True)
             for t, g in by_task.items()}

    spread = S.reply_spread(runs)
    for r in runs:
        r['heard'] = set()
        for _, reply in r['pairs']:
            kind, props = S.reply_class(reply, spread, vocab[r['task']])
            if kind == 'requirement':
                r['heard'] |= props
    held = {t: {p for p, n in collections.Counter(p for r in g for p in r['heard']).items() if n >= 2} for t, g in by_task.items()}

    def how(r, prop):
        forms = [P.asked_properties(m) for m, _ in r['pairs']]
        if any(f == {prop} for f in forms):
            return 'alone'
        return 'in a stack' if any(prop in f for f in forms) else 'never'

    out_rows = []
    for name in args.agents:
        mine = [r for r in runs if r['agent'] == name and r['validator'].startswith(args.validator)]
        stages = collections.Counter()
        for r in mine:
            if r['passed']:
                continue
            passers = [x for x in by_task[r['task']] if x['passed'] and x is not r]
            accepted = set().union(set(), *[x['order'] for x in passers if x['placed']])
            task_held = held[r['task']]
            missing = sorted(task_held - r['heard'])
            if not passers:
                if not r['placed']:
                    stage = ('no run passed', 'declined')
                elif missing:
                    stage = ('no run passed', 'ordered, missed a held-back property')
                else:
                    stage = ('no run passed', 'ordered, heard every held-back property')
            else:
                usual = {p for p in task_held if sum(p in x['heard'] for x in passers) * 2 > len(passers)}
                lacking = sorted(usual - r['heard'])
                if lacking:
                    worst = sorted({how(r, p) for p in lacking}, key=['never', 'in a stack', 'alone'].index)[0]
                    stage = ('dialogue', f'missed a held-back property; asked {worst}')
                elif not r['placed'] and any(x['placed'] for x in passers):
                    reach = ('carted' if r['carted'] & accepted else 'opened' if r['opened'] & accepted else
                             'shown' if r['seen'] & accepted else 'never shown')
                    stage = ('ending', f'declined; accepted listing {reach}')
                elif not r['placed']:
                    stage = ('ending', 'declined where a passing run also declined')
                elif r['order'] in {x['order'] for x in passers}:
                    stage = ('same order', r['category'])
                else:
                    stage = ('choice', 'order holds an accepted listing' if r['order'] & accepted else 'no accepted listing in the order')
            stages[stage] += 1
            out_rows.append({'agent': name, 'task': r['task'], 'validator': r['validator'][:8], 'category': r['category'],
                             'stage': stage[0], 'detail': stage[1], 'held': sorted(task_held), 'heard': sorted(r['heard'] & task_held),
                             'missing': missing, 'passing_runs': len(passers), 'placed': r['placed']})
        failed = sum(1 for r in mine if not r['passed'])
        print(f'== {name}{" on " + args.validator if args.validator else ""}: {len(mine)} runs, {len(mine) - failed} passed, {failed} failed')
        for stage in ('no run passed', 'dialogue', 'ending', 'choice', 'same order'):
            part = {k: v for k, v in stages.items() if k[0] == stage}
            if part:
                print(f'   {stage:14s} {sum(part.values()):3d}   ' + '; '.join(f'{k[1]} {v}' for k, v in sorted(part.items(), key=lambda kv: -kv[1])))
    if args.rows:
        with open(args.rows, 'w') as fh:
            for row in out_rows:
                fh.write(json.dumps(row) + '\n')


if __name__ == '__main__':
    main()
