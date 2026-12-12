"""Offline judges for I1: the replica's subject shopper (agent_v9 plan, section 1).

**The rule.** One subject per message: the first listed property the shopper holds. A held-back property gets its
reveal, a decoy a no-preference reply, and any other name is passed over. Decoys are measured per task on the
qualifying record (`tests/r20_replica_world.SubjectShopper`).

**Judge 1, the position table.** Every recorded question of the seven tasks with held-back properties is put to the
rule as if it were new (the recorded reply is not used), weighted by its recorded count. The reveal rates by where
the held-back property stands are compared with the record (Wesley's `position_law.py`: alone 99.0%, first of
several 87.6%, after others 45.4%). The bar: each of the three named rows within 10 points of the record, and
"after others" below "first of several" by at least 25 points. The old shopper's rates (59.0%, 50.8%, 48.9%) fail it.
"Not named" is reported: the rule credits no semantic name, so it under-credits that row (record 14.2%).

**Judge 2, the qualifying questions.** v8's three messages on each of the three tasks it lost, and v0's on the same
tasks (`notes/submissions/fork2-v8-emerald-hot2-2026-12-11/observations/qualifying-feedback-summary.json`), are put
to the subject shopper as a sequence.
- **The deterministic cases** (the dining set's table base and the router's network, named by their own words): v8's
  sequences reveal neither, and v0's reveal both, as qualifying did.
- **The probabilistic case** (the cola's pack type, asked only through its twin "pack size"): the record gives the
  twin's rate by question width (alone 26/27, two 16/22, three or more 36/60). The bar is that the shopper's
  probability of a reveal is lower for v8's sequences (a three-property question) than for v0's (a two-property
  one). A single draw cannot be judged.

The old shopper is run for comparison.

Usage: python3 -I checks/subject_shopper.py
"""
import collections
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'tests'))
import r20_replica_world as RW  # noqa: E402

SUMMARY = ROOT / 'notes' / 'submissions' / 'fork2-v8-emerald-hot2-2026-12-11' / 'observations' / 'qualifying-feedback-summary.json'
RECORD = {'named alone': 99.0, 'named first of several': 87.6, 'named after others': 45.4, 'not named': 14.2}
LOST = {'t-20fcb00ff0': 'table base', 't-0040fbe66b': 'network', 't-6fd2a792df': 'pack type'}


def position(listed, need, shopper):
    hit = [i for i, name in enumerate(listed) if shopper._names(name, need) != 'none']
    if not hit:
        return 'not named'
    if len(listed) == 1:
        return 'named alone'
    return 'named first of several' if hit[0] == 0 else 'named after others'


def judge_positions(store):
    table = collections.defaultdict(collections.Counter)
    for tid, task in sorted(store.tasks.items()):
        if not task.get('hidden_needs'):
            continue
        shopper = RW.SubjectShopper(task, store.shopper_model)
        shopper.qa = {}
        for row in task['shopper'].get('qa') or []:
            listed = RW.listed_properties(row['q'])
            if not listed:
                continue
            reply, _ = shopper.reply(row['q'], 0)
            for need in shopper.needs:
                kind = position(listed, need, shopper)
                table[kind]['asked'] += row['n']
                table[kind]['record'] += row['n'] * shopper._is_reveal(row['a'], need)
                table[kind]['rule'] += row['n'] * shopper._is_reveal(reply, need)
    out = []
    for kind in ('named alone', 'named first of several', 'named after others', 'not named'):
        c = table[kind]
        rec, rule = 100 * c['record'] / max(c['asked'], 1), 100 * c['rule'] / max(c['asked'], 1)
        out.append((kind, c['asked'], rec, rule))
        print(f'  {kind:24} asked {c["asked"]:5} | record {rec:5.1f}% | rule {rule:5.1f}%')
    rates = {k: (rec, rule) for k, _, rec, rule in out}
    ok = all(abs(rates[k][0] - rates[k][1]) <= 10 for k in ('named alone', 'named first of several', 'named after others'))
    ok = ok and rates['named first of several'][1] - rates['named after others'][1] >= 25
    return ok


def judge_sequences(store):
    summary = json.load(open(SUMMARY))
    v8 = {}
    for e in summary['episodes']:
        if e['task'] in LOST and e.get('asks'):
            v8.setdefault(e['task'], []).append([a['q'] for a in e['asks']])
    v0 = {t: [[a['q'] for a in seq] for seq in seqs] for t, seqs in summary['v0_questions_on_the_same_tasks'].items()}
    ok = True
    chances = {}
    for cls in (RW.SubjectShopper, RW.Shopper):
        print(f'  {cls.__name__}:')
        for tid, field in LOST.items():
            task = store.tasks[tid]
            need = next(n for n in task['hidden_needs'] if n['field'] == field)
            for who, seqs in (('v8', v8.get(tid, [])), ('v0', v0.get(tid, []))):
                for seq in seqs:
                    shopper = cls(task, store.shopper_model)
                    replies = [shopper.reply(q, i)[0] for i, q in enumerate(seq)]
                    got = any(shopper._is_reveal(r, need) if isinstance(shopper, RW.SubjectShopper) else RW.SubjectShopper._is_reveal(r, need) for r in replies)
                    want = who == 'v0'
                    if cls is RW.SubjectShopper and tid != 't-6fd2a792df':
                        ok = ok and got == want
                    if cls is RW.SubjectShopper and tid == 't-6fd2a792df':
                        chance = reveal_chance(shopper, seq, need)
                        chances.setdefault(who, []).append(chance)
                        got_text = f'p={chance:.2f}'
                        print(f'    {tid} {who} {field}: reveal probability {got_text} | ' + ' / '.join(q[:45] for q in seq))
                        continue
                    print(f'    {tid} {who} {field}: {"revealed" if got else "not revealed"}'
                          f'{"" if cls is not RW.SubjectShopper else (" ok" if got == want else " BAD")} | '
                          + ' / '.join(q[:45] for q in seq))
    if chances.get('v8') and chances.get('v0'):
        ok = ok and max(chances['v8']) < min(chances['v0'])
    return ok


def reveal_chance(shopper, seq, need):
    """The probability that the sequence reveals ``need`` under the twin-name rates (deterministic names count 0 or 1)."""
    miss = 1.0
    for q in seq:
        recorded = shopper.qa.get(RW.normalise_question(q))
        if recorded and sum(recorded.values()) >= shopper.RECORDED_MIN:
            share = sum(c for r, c in recorded.items() if shopper._is_reveal(r, need)) / sum(recorded.values())
            miss *= 1 - share
            continue
        for name in RW.listed_properties(q):
            held = shopper._held(name)
            if held is not None:
                if held is need:
                    if shopper._names(name, need) == 'full':
                        return 1.0
                    width = min(len(RW.listed_properties(q)), 3)
                    rate = shopper.first_rates.get((need['field'], name, width), shopper.first_rates.get((need['field'], name, 0), 1.0))
                    miss *= 1 - rate
                break
            if shopper._decoy(name):
                break
    return 1 - miss


def main():
    store = RW.Store.get()
    print('Judge 1, the position table (the rule on every recorded question, as if new):')
    first = judge_positions(store)
    print('Judge 2, the qualifying questions as sequences:')
    second = judge_sequences(store)
    print('passed' if first and second else 'FAILED')


if __name__ == '__main__':
    main()
