"""Offline v23 selection trials on two recorded KE6 prefixes.

Usage from private/oro: python3 -I -B selection_trials.py SOURCE CHECKOUT
The brief and plan are fixture inputs. Only the local store and shopper run.
No model reply is served, and these trials stop before any cart mutation.
"""
import argparse
import copy
from hashlib import sha256
from itertools import product
import json
import os
from pathlib import Path
import runpy
import sys

FORK = Path('forks/fork_2').resolve()
sys.path.insert(0, str(FORK / 'analysis/v22-plan'))
from p2_judge import ReplicaBasket, RW
from replica_basket import _reveal_text

FIXTURE = runpy.run_path(str(FORK / 'analysis/v21-instruments/fixture_store.py'), run_name='lib')


def alternatives(ep, proposed, used):
    """Keep the original batch size. Try one fresh visible title per crowded category."""
    key = ep.title_key()
    picks = list(proposed)
    if not key:
        return picks
    title = lambda i: str(ep.rows[i].get(key) or '').strip().casefold()
    for pos, original in enumerate(proposed):
        owner = ep.item_number(original)
        if not owner or owner in used or not title(original):
            continue
        seen = ep.named_ids(owner)
        read = [i for i in seen if i in ep.full]
        known = [title(i) for i in read]
        if known.count(title(original)) < 2:
            continue
        cap = ep.price_cap(owner)
        pool = [i for i in seen if i not in picks and i not in ep.full and ep.buyable(i)
                and title(i) and title(i) not in known and ep.price_of(i) is not None
                and (cap is None or ep.price_of(i) <= cap)]
        if pool:
            picks[pos] = min(pool, key=ep.price_of)
            used.add(owner)
    return picks


def prioritize(ep):
    """With a stable tie break, favor known differences from the cheapest candidate.

    Each distinct price and title contributes once. Missing values never
    prove disagreement. Original question order breaks ties.
    """
    order = list(dict.fromkeys(ep.plan_order + list(ep.lanes)))
    strength = {}
    for n, labels in ep.lanes.items():
        seen = {}
        for ident in ep.proven_candidates(n):
            seen.setdefault((ep.price_of(ident), ep.rows[ident].get(ep.title_key())), ident)

        def score(label):
            values = [next((v.casefold() for _, v in ep.prop_pairs(i, label, True)), None)
                      for i in seen.values()]
            if not values or not values[0] or ep.told_about(n, label):
                return 0
            return sum(1 for v in values if v and v != values[0])

        ep.lanes[n] = sorted(labels, key=score, reverse=True)
        strength[n] = score(ep.lanes[n][0]) if labels else 0
    ep.plan_order = sorted(order, key=strength.get, reverse=True)


def limit_width(ep, rules, single):
    if single and any('one question at a time' in r for r in rules):
        ep.ask_mode = 'single'


def controls(agent):
    # The visible same-title candidates agree on every summary fact. The two
    # stores differ only in which of the unread details would qualify.
    outcomes = []
    for hidden_match in (False, True):
        ids = [f'p-trial{k:04d}' for k in range(6)]
        rows = [dict(FIXTURE['LIB']['listing'](ident, 'Scarves', price,
                    {'color': color, 'material': 'wool'}), title=title)
                for ident, price, color, title in zip(
                    ids, [100, 100, 100, 175, 250, 90],
                    ['red', 'black', 'blue' if hidden_match else 'grey',
                     'grey' if hidden_match else 'blue', 'green', 'silver'],
                    ['Wool scarf'] * 3 + ['Fine wool scarf', 'Formal wool scarf', 'Silk scarf'],
                    strict=True)]
        rows[-1]['in_stock'] = False
        store = FIXTURE['Store'](rows[:2])
        ep = FIXTURE['episode'](*agent, store, [('scarf', 'Scarves', 1, [])], budget=200)
        ep.items[0].budget = 200
        ep.items[0].musts = ['price: at most 200']
        ep.absorb({'results': [{k: v for k, v in row.items() if k != 'attributes'} for row in rows[2:]]})
        assert ids[2] not in ep.full and ids[3] not in ep.full
        pick = alternatives(ep, [ids[2]], set())
        assert pick == [ids[3]], pick
        outcomes.append(dict(original_fit=rows[2]['attributes']['color'] == 'blue',
                             diverse_fit=rows[ids.index(pick[0])]['attributes']['color'] == 'blue'))
        ep.set_lanes({1: ['material', 'color']})
        limit_width(ep, [], True)
        assert ep.listing
        prioritize(ep)
        assert ep.lanes[1] == ['material', 'color']  # Price and title tie.
        limit_width(ep, ['Ask one question at a time'], True)
        assert not ep.listing
    return dict(same_title_tradeoff=outcomes, unchanged_unpaced=True, original_tie_order=True)


def trial(agent, saved, events, single, rank, diversify):
    tasks = [p['task'] for p in saved['parts']]
    world = ReplicaBasket(tasks, variants=saved['variants'])
    module, client = agent
    FIXTURE['install'](client, world)
    ep = module.Loom(world.episode())
    ep.no_credit, ep.request = True, world.query
    brief = next(row['brief'] for row in events if row['kind'] == 'brief')
    plan = next(row for row in events if row['kind'] == 'plan')
    ep.ask_brief = lambda: copy.deepcopy(brief)
    ep.read_request()
    ep.price_key = 'price' if world.contract_style == 'A' else 'list_price'
    ep.stock_key = 'in_stock'
    stop = next(i for i, c in enumerate(saved['canonical_calls']) if c['name'] == 'contact_customer')
    changed = []
    used = set()
    for step, action in enumerate(copy.deepcopy(saved['calls'][:stop]), 1):
        if diversify and action['name'] == ep.roles['compare']:
            target = ep.compare_target()
            original = action['args'][target]
            selected = alternatives(ep, original, used)
            assert len(selected) == len(original)
            if selected != original:
                changed.append(step)
                action['args'][target] = selected
        world.respond({'step': step, 'action': action})
        if not changed:
            assert world.canonical_calls[-1] == saved['canonical_calls'][step - 1]
            assert world.canonical_observations[-1] == saved['canonical_observations'][step - 1]
        ep.absorb(ep.unspelled(action['name'], world.observations[-1]))
        ep.env.step = step
    assert not world.messages and ep.offer_choices()
    ep.ask_for_plan = lambda *_: {'ask': copy.deepcopy(plan['ask'])}
    ep.set_lanes(ep.plan_lanes(ep.list_cap()))
    if rank:
        prioritize(ep)
    limit_width(ep, brief['rules'], single)
    sent = []
    if world.messages:
        sent.append('required choice')

    def scripted(n, labels, shown, batch, told):
        # Model only the pacing signal. Other optional replies are neutral for
        # scheduling. Score the actual disclosures separately after the trial.
        ep.lane_spent[n] += 1
        ep.count_ask()
        ep.settle(n, labels, shown, [], world.shopper_log[-1]['kind'] == 'pacing')
        sent.append(str(n) + ' ' + '/'.join(labels))

    ep.finish_ask = scripted
    while ep.msgs_free() > 0:
        ep.probe_first('send')
        assert ep.ask_next([])
    assert not ep.model_rows and not world.orders and not world.declines
    assert len(world.messages) == 3 and ep.step == stop + 3
    assert all(c['name'] not in ('put_quantity', 'submit_purchase') for c in world.canonical_calls)
    revealed = sorted({(n, need['field']) for n, part in enumerate(world.parts, 1)
                       for need in part.task.get('hidden_needs', [])
                       if any(t == tasks[n-1] and _reveal_text(reply, need)
                              for t, reply in zip(world.routed, world.replies, strict=True))})
    # Empirical labels are used only for grading the observed coverage.
    matches = []
    for n, part in enumerate(world.parts, 1):
        labels = RW.single_labels(part.task['labels'])
        matches.append(sum(labels.get(i) == 'correct' for i in ep.proven_candidates(n)))
    return dict(style=world.contract_style, single=single, rank=rank, diversify=diversify,
                changed_batches=changed, questions=sent, reveals=revealed,
                pacing=sum(row['kind'] == 'pacing' for row in world.shopper_log),
                correct_candidates=matches, calls=ep.step)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('checkout', type=Path)
    args = parser.parse_args()
    os.environ['REPLICA_SHOPPER_SEED'] = '1'
    agent = FIXTURE['load'](str(args.source.resolve()))
    print(json.dumps(dict(source_sha256=sha256(args.source.read_bytes()).hexdigest(), controls=controls(agent))))
    for prefix in ('t-0040fbe66b', 't-56b3551396'):
        directory = args.checkout / 'KE6-v22-corrected-s1'
        path, = (directory / 'worlds').glob(f'X0-{prefix}+*.json')
        saved = json.loads(path.read_text())
        events = json.loads((directory / 'events' / path.name).read_text())
        for flags in product((False, True), repeat=3):
            print(json.dumps(trial(agent, saved, events, *flags), sort_keys=True))


if __name__ == '__main__':
    main()
