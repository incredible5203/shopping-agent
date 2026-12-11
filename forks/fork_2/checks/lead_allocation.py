"""I2 and I5 of the agent_v9 plan: which settle rule and lead allocation draw out the most held-back properties.

The agent's own interview code runs on the 13 requests whose held-back properties ("points") are known
(analysis/tools/known_points.py: 6 practice-world requests, 7 qualifying requests). As in checks/race_shopper.py,
its request reading and question plan are replayed from planner-probe recordings, and the reply reading follows the
agent's own JSON contract. Only the shopper and the arm differ.

The shopper follows the one-subject rule (plan section 0):
- **qualifying requests:** the replica's `SubjectShopper` (I1), over many seeds. Its decoys are measured on the
  qualifying record where the record measures them, and drawn per seed elsewhere;
- **practice requests:** the practice world's rule with its own subject list (read as data under D44): the first
  listed subject decides; a point is revealed, a decoy gets a no-preference reply, other names are passed over.

The arms replace the agent's lead choice (`next_ask`) and wrap its settle in the episode object only, so each arm
is the same whatever the working source builds. A lead allocation and a settle rule make an arm:
- **Lead allocation.** A' (since v2: each message leads with the best untested rank, ranks 1-3 lead with three
  messages; fillers come from below the coming leads, fresh ones first) or consecutive blocks (v0's layout: each
  message takes the next ranks in order, so ranks 1, 3 and 5 lead with widths 2, 2 and 3).
- **Settle rule** for a question listing two or three properties:
  - `all` (v8): every listed property is settled once the question is sent;
  - `open`: after a reveal, those listed before the answered one and it are settled and those behind it stay open;
    after a no-preference reply every listed property is settled;
  - `first` (I2 as planned): as `open` after a reveal; after a no-preference reply only the first is settled.

| Arm | Lead | Settle | Note |
|---|---|---|---|
| `built` | as built | as built | the working source unchanged |
| `v8` | A' | all | v8 |
| `a_open` | A' | open | |
| `i2` | A' | first | the plan's I2 with A' |
| `i2_tested` | A' | first | fresh fillers judged by tested properties only (the first v9 build) |
| `promote` | A' | first | properties behind a lead that drew no answer lead the next messages |
| `blocks_v0` | blocks | all | v0 |
| `blocks_i2` | blocks | first | |
| `blocks_open` | blocks | open | |

The plan's judge: choose on one world and confirm on the other. The report gives each arm's points revealed per
world. It passes when no run raises an error or sends more messages than the limit.

Usage: python3 -I checks/lead_allocation.py AGENT_PATH PRACTICE_PACK RESULTS_JSONL [RESULTS_JSONL ...]
       [--seeds 40] [--arms built v8 blocks_open ...]
"""
import argparse
import collections
import json
import random
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
RS = runpy.run_path(str(HERE.with_name('race_shopper.py')), run_name='lib')
LIB, KP = RS['LIB'], RS['KP']
sys.path.insert(0, str(HERE.parents[3] / 'tests'))
import r20_replica_world as RW  # noqa: E402

ARMS = {'built': (None, None), 'v8': ('a', 'all'), 'a_open': ('a', 'open'), 'i2': ('a', 'first'),
        'i2_tested': ('a', 'first'), 'promote': ('a', 'first'), 'blocks_v0': ('b', 'all'),
        'blocks_i2': ('b', 'first'), 'blocks_open': ('b', 'open')}


class Replica:
    """The qualifying replica's subject shopper, counting the points it reveals."""

    def __init__(self, task_id, seed):
        store = RW.Store.get()
        self.task = store.tasks[task_id]
        self.shopper = RW.SubjectShopper(self.task, store.shopper_model, seed=str(seed))
        self.revealed = set()
        self.index = 0

    def reply(self, text):
        answer, _ = self.shopper.reply(text, self.index)
        self.index += 1
        for need in self.task.get('hidden_needs') or []:
            if RW.SubjectShopper._is_reveal(answer, need):
                self.revealed.add(need['field'])
        return answer


def arm_setup(m, ep, arm):
    lead_kind, rule = ARMS[arm]
    if lead_kind is None:
        return
    words = m._words
    sent = collections.defaultdict(set)
    promoted = collections.defaultdict(list)
    settle = ep.settle

    def settle_arm(number, labels, shown, new, crowded):
        hit = ep.answered_label(labels, new) if new and len(labels) >= 2 else -1
        before = set(ep.lane_used.get(number, set()))
        settle(number, labels, shown, new, crowded)
        sent[number].update(words(label) for label in labels)
        used = ep.lane_used.setdefault(number, set())
        if crowded or not 2 <= len(labels) <= 3:
            return
        if rule == 'all':
            used.update(words(label) for label in labels)
        elif hit >= 0:
            used.difference_update(words(label) for label in labels[hit + 1:] if words(label) not in before)
            used.update(words(label) for label in labels[:hit + 1])
        elif rule == 'open':
            used.update(words(label) for label in labels)
        else:
            used.difference_update(words(label) for label in labels[1:] if words(label) not in before)
            used.add(words(labels[0]))
            if arm == 'promote':
                promoted[number] = list(labels[1:]) + [label for label in promoted[number] if label not in labels]

    def lead(number, left, share):
        width = ep.list_now() if ep.listing else 1
        if lead_kind == 'b' or width <= 1:
            return left[:max(1, width)]
        if promoted[number]:
            mine = {words(label) for label in promoted[number]}
            first = [label for label in left if words(label) in mine]
            left = first + [label for label in left if label not in first]
        leads = 1 if ep.late_asked else max(1, share)
        asked = sent[number] & ep.lane_used.get(number, set()) if arm == 'i2_tested' else sent[number]
        rest = left[leads:]
        fill = [label for label in rest if words(label) not in asked] + [label for label in rest if words(label) in asked]
        return [left[0]] + fill[:width - 1]

    def next_ask(lanes, found, spent, used):
        first = {n: i for i, n in enumerate(ep.plan_order)}
        live = {n: [label for label in lanes[n] if words(label) not in used[n] and not ep.told_about(n, label)] for n in lanes}
        live = {n: left for n, left in live.items() if left}
        for number in sorted(live, key=lambda n: (found.get(n, 0) > 0, spent.get(n, 0), first.get(n, len(first) + n))):
            labels = lead(number, live[number], -(-max(1, ep.msgs_free()) // len(live)))
            return (number, ep.twin_pair(number, labels, used.get(number, set())))
        return (0, [])
    ep.settle, ep.next_ask = settle_arm, next_ask


def run_one(m, material, recorded, task_id, seed, arm, listings):
    task = material.task(task_id, listings)
    if task['source'] == 'qualifying':
        needs = {h['field']: h for h in material.replica_tasks()[task_id].get('hidden_needs') or []}
        for point in task['points']:
            point['reveals'] = list(dict.fromkeys(point['reveals'] + [needs[point['name']].get('reveal') or '']))
        shopper = Replica(task_id, seed)
    else:
        shopper = RS['Shopper'](task, random.Random(seed), False)
    tools = material.tools()
    ep = m.Loom({'environment': {'policy_view': {'query': task['request'], 'tools': tools, 'max_steps': 38}, 'binding': {}}})
    ep.no_credit = True
    read = RS['reader'](task)

    def ask(kind, prompt, models=None, max_tokens=None, started=None):
        if kind in ('brief', 'brief.late', 'plan'):
            got = recorded.get(kind)
            return json.loads(json.dumps(got)) if got is not None else None
        if kind == 'hear':
            return read(prompt)
        return None
    ep.ask = ask
    ep.read_request()
    ep.price_key, ep.stock_key = 'price', 'stock_ok'
    ep.absorb({'results': task['rows']})
    for record in task['records']:
        ep.absorb(dict(record))
    arm_setup(m, ep, arm)
    sent = []

    def send(questions, floor=6):
        out = []
        for number, label, text in questions:
            answer = shopper.reply(text)
            sent.append((text, answer))
            out.append((number, text, answer))
        ep.msg_used += len(out)
        return out
    ep.send = send
    ep.msg_limit = int(ep.brief.get('messages') or 3) if isinstance(ep.brief.get('messages'), int) else 3
    ep.msg_used = 0
    error = None
    try:
        ep.interview()
    except Exception as exc:
        error = f'{type(exc).__name__}: {exc}'[:200]
    return {'revealed': len(shopper.revealed), 'points': len(task['points']), 'sent': sent,
            'over': len(sent) > ep.msg_limit, 'error': error}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('agent')
    ap.add_argument('pack', type=Path)
    ap.add_argument('results', type=Path, nargs='+', help='planner_probe.py results.jsonl files')
    ap.add_argument('--seeds', type=int, default=40)
    ap.add_argument('--arms', nargs='*', default=list(ARMS))
    ap.add_argument('--listings', type=int, default=8)
    ap.add_argument('--show', action='store_true', help='print the questions of seed 0')
    args = ap.parse_args()
    m, _client = LIB['load'](args.agent)
    material = KP.Material(args.pack)
    recordings = collections.defaultdict(list)
    for path in args.results:
        for line in open(path):
            r = json.loads(line)
            recordings[r['task']].append((path.parent.name, r['recorded']))
    worlds = {'practice': KP.PRACTICE_POINT_TASKS, 'qualifying': KP.QUALIFYING_POINT_TASKS}
    table = collections.defaultdict(lambda: collections.Counter())
    bad = []
    for arm in args.arms:
        for world, task_ids in worlds.items():
            for task_id in task_ids:
                for source, recorded in recordings.get(task_id, []):
                    seeds = range(args.seeds) if world == 'qualifying' else range(1)
                    runs = [run_one(m, material, recorded, task_id, seed, arm, args.listings) for seed in seeds]
                    mean = sum(r['revealed'] for r in runs) / len(runs)
                    table[(arm, world)]['revealed'] += mean
                    table[(arm, world)]['points'] += runs[0]['points']
                    table[(arm, world, task_id)]['revealed'] += mean
                    table[(arm, world, task_id)]['points'] += runs[0]['points']
                    bad += [(arm, task_id, r['error'], r['over']) for r in runs if r['error'] or r['over']]
                    if args.show:
                        print(f'{arm} {task_id} {source}: revealed {mean:.2f} of {runs[0]["points"]}')
                        for text, answer in runs[0]['sent']:
                            print(f'      Q: {text[:110]}\n      A: {answer[:80]}')
    print(f"{'arm':10s} " + ' '.join(f'{w:>22s}' for w in worlds))
    for arm in args.arms:
        cells = []
        for world in worlds:
            c = table[(arm, world)]
            cells.append(f"{c['revealed']:6.2f}/{c['points']:<3d} ({c['revealed'] / max(c['points'], 1):4.0%})")
        print(f'{arm:10s} ' + ' '.join(f'{x:>22s}' for x in cells))
    print('\nby task (points revealed per recording, mean):')
    for world, task_ids in worlds.items():
        for task_id in task_ids:
            row = []
            for arm in args.arms:
                c = table[(arm, world, task_id)]
                row.append(f"{arm}={c['revealed']:.2f}/{c['points']}")
            print(f'  {world[:4]} {task_id} ' + ' '.join(row))
    print('errors or messages over the limit:', len(bad), bad[:3])
    print('passed' if not bad else 'FAILED')


if __name__ == '__main__':
    main()
