"""What each I3 replica variant does (fork_2 v20 plan, I3; Wesley's v18 review F2 and F4). Offline; no agent runs.

Cases:
  list_names    a one-name question about an item whose own name holds "or": paced under race48_contract, answered
                with list_names; a real pair is still paced
  pacing_half   a pair question over every one-item task: about half refused for pace, the rest answered
  no_pacing     the preset's pacing removed: no pacing clause in the request, a pair answered
  not_followed  in a basket, a name the shopper holds nothing on gets a did-not-follow reply; a held point still
                reveals
  tied_budgets  every goal's text in the basket request starts "For the <item>:"
  ask_rule      a basket order of labelled-correct lines with no message: every goal with a held-back point fails
                as point_not_asked; with a message naming each point routed to its goal, the goals stand as judged;
                and a recorded reply that is a reveal text of the point named counts as heard (added December 15)

Usage (repository root):  python3 -I -B forks/fork_2/analysis/v20-prep/i3/variants_check.py
"""
import json
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / 'tests'))
sys.path.insert(0, str(ROOT / 'forks' / 'fork_1'))
import r20_replica_world as RW  # noqa: E402
import replica_basket as RB  # noqa: E402

RESULTS = []


def record(name, good, detail):
    RESULTS.append((name, good, detail))


def correct_line(store, task):
    for key, label in (store.tasks[task]['labels'].get('orders') or {}).items():
        lines = json.loads(key)
        if len(lines) == 1 and label.get('category') == 'correct':
            return lines[0][0]
    return None


def main():
    os.environ['REPLICA_SHOPPER_SEED'] = '0'
    store = RW.Store.get()
    tasks = sorted(store.tasks)
    kinds = {t: RW.L.GoalSpec.load(t).kind for t in tasks}

    # list_names
    names = {t: RW.item_names_of(t) for t in tasks}
    orish = next((t for t in tasks if any(' or ' in n for n in names[t])), None)
    if orish:
        phrase = next(n for n in names[orish] if ' or ' in n)
        q = f'What pack type would you like for the {phrase}?'
        base = RW.ReplicaWorld(orish, variants=('race48_contract', 'subject_shopper'))
        base._contact_customer({'note_text': q})
        fixed = RW.ReplicaWorld(orish, variants=('race48_contract', 'subject_shopper', 'list_names'))
        fixed._contact_customer({'note_text': q})
        fixed._contact_customer({'note_text': f'What size or color would you like for the {phrase}?'})
        k = [row['kind'] for row in fixed.shopper_log]
        record('list_names: one name about an item named with "or" is answered; a real pair is still paced',
               base.shopper_log[0]['kind'] == 'pacing' and k[0] != 'pacing' and k[1] == 'pacing',
               (orish, phrase, base.shopper_log[0]['kind'], k))
    else:
        record('list_names: no task names its item with "or"', False, None)

    # pacing_half
    refused = 0
    for t in tasks:
        w = RW.ReplicaWorld(t, variants=('race48_contract', 'subject_shopper', 'pacing_half'))
        w._contact_customer({'note_text': 'Do you have a preference for size or color?'})
        refused += w.shopper_log[0]['kind'] == 'pacing'
    record('pacing_half: about half of the pair questions refused for pace', 0.25 <= refused / len(tasks) <= 0.75,
           f'{refused} of {len(tasks)} refused')

    # no_pacing
    w = RW.ReplicaWorld(tasks[0], variants=('race48_contract', 'subject_shopper', 'no_pacing'))
    w._contact_customer({'note_text': 'Do you have a preference for size or color?'})
    record('no_pacing: no pacing clause in the request, and a pair is answered',
           RW.PACING_REQUEST not in w.query and 'pacing_shopper' not in w.variants and w.shopper_log[0]['kind'] != 'pacing',
           (w.variants, w.shopper_log[0]['kind']))

    # not_followed and tied_budgets, on the first six-goal basket
    group = RB.long_baskets(6, store)[0]
    b = RB.ReplicaBasket(group, variants=('race48_contract', 'subject_shopper', 'no_pacing', 'not_followed', 'tied_budgets'))
    first = b.parts[0]
    need = (first.task.get('hidden_needs') or [None])[0]
    b._contact_customer({'note_text': f'What brand would you like for the {kinds[group[0]]}?'})
    said = b.replies[-1]
    shown = [row['kind'] for row in b.shopper_log]
    held = None
    if need:
        b._contact_customer({'note_text': f'Any particular {need["field"]} for the {kinds[group[0]]}?'})
        held = b.shopper_log[-1]['kind']
    record('not_followed: a name held nothing gets a did-not-follow reply; a held point still reveals',
           shown[0] == 'not_followed' and said in RW.CONFUSED_REPLIES and held in (None, 'hidden_need', 'recorded'),
           (shown, held, said[:60]))
    record('tied_budgets: every goal of the request is introduced by its item',
           all(f'For the {kinds[t]}:' in b.query for t in group), b.query[:160])

    # ask_rule
    lines = {t: correct_line(store, t) for t in group}
    with_points = [t for t in group if store.tasks[t].get('hidden_needs')]
    rb = RB.ReplicaBasket(group, variants=('race48_contract', 'subject_shopper', 'no_pacing', 'ask_rule'))
    rb.orders = [{'lines': [{'id': lines[t], 'how_many': 1, 'variant': None} for t in group if lines[t]], 'via': 'x', 'step': 20}]
    silent = {p['task']: p['category'] for p in rb.basket_verdict()['parts']}
    rb2 = RB.ReplicaBasket(group, variants=('race48_contract', 'subject_shopper', 'no_pacing', 'ask_rule'))
    for t in with_points:
        for n in store.tasks[t]['hidden_needs']:
            rb2._contact_customer({'note_text': f'What {n["field"]} would you like for the {kinds[t]}?'})
    rb2.orders = rb.orders
    asked = {p['task']: (p['category'], p.get('asked'), p.get('points')) for p in rb2.basket_verdict()['parts']}
    good = (all(silent[t] in ('point_not_asked',) or silent[t] != 'correct' for t in with_points)
            and any(silent[t] == 'point_not_asked' for t in with_points)
            and all(silent[t] == 'correct' for t in group if t not in with_points and lines[t])
            and all(asked[t][0] != 'point_not_asked' for t in with_points if asked[t][1] == asked[t][2]))
    record('ask_rule: correct lines with a point unasked fail; with every point asked they stand as judged', good,
           {'silent': silent, 'asked': asked})

    # ask_rule's heard count: a reveal drawn from the recorded replies (kind `recorded`) counts as heard (the fork_3
    # session's finding F1, December 15)
    group4 = ['t-38edeb49f9', 't-4818b794cc', 't-4c419a2ae3', 't-52bddabbe7']
    hb = RB.ReplicaBasket(group4, variants=('race48_contract', 'subject_shopper', 'ask_rule'))
    k = group4.index('t-4c419a2ae3')
    hb._contact_customer({'note_text': 'What style would you like for the shirt?'})
    kind, reply = hb.shopper_log[-1]['kind'], hb.replies[-1]
    record('ask_rule: a recorded reply that is a reveal text of the point named counts as heard',
           kind == 'recorded' and RB._reveal_text(reply, hb.parts[k].task['hidden_needs'][0]) and hb.hearing(k)['heard'] == 1,
           (kind, reply[:60], hb.hearing(k)))

    for name, ok, detail in RESULTS:
        print('ok ' if ok else 'BAD', name, '|', str(detail)[:300])
    print('passed', sum(bool(g) for _, g, _ in RESULTS), 'of', len(RESULTS))


if __name__ == '__main__':
    main()
