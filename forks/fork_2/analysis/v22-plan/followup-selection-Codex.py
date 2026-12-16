"""Audit KE6 seed-1 selection using the recorded store prefix and pinned fork_2.

Run with python3 -IB followup-selection-Codex.py KE6-v22-corrected-s1 forks/fork_2/agent_v22.py.
This is a fixed-state diagnostic. The preference injections and extra reads are
separate test interventions. No model is called and no end-to-end win is inferred.
"""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import runpy
import sys


PAID = '14a07e575903c29e8f2b8f59e20b1f986a8b35100e24b5bac437a5046339fdbf'
PIN = 'd5d5f377e488e7ac6f6e35faee6253cbdd857dd743772a43fe99af989ba560f9'
# Per line: item, field, rank, first add, price, first search and detail for
# observed correct alternatives, candidate counts before/after, best price, correct count.
CASES = {
    't-0040fbe66b': (44, [3, 4, 5, 6], [3, 3, 4], [
        (1, 'network', 6, 48, 1070, 1, [35], 7, 1, 1123, 1),
        (2, 'pack type', 1, 49, 79, 9, [36], 6, 3, 116, 1),
        (3, 'table base', 8, 50, 2012, 14, [0, 0], 7, 0, 3357, 2)]),
    't-56b3551396': (24, [1, 2, 3, 4, 5, 6], [1, 1, 2], [
        (4, 'pack type', 9, 30, 18, 7, [18, 19, 24], 8, 4, 71, 3)]),
}


def first_seen(saved, names):
    first = {}
    for step, (call, obs) in enumerate(zip(saved['canonical_calls'], saved['canonical_observations'], strict=True), 1):
        if call['name'] in names:
            for row in obs.get('listings_set', [obs]):
                if row.get('id'):
                    first.setdefault(row['id'], step)
    return first


def audit_line(ep, world, saved, spec, rw):
    n, field, rank, added, price, search, details, before, after, best, correct = spec
    task = world.parts[n - 1].task
    labels = rw.single_labels(task['labels'])
    value = next(need['value'] for need in task['hidden_needs'] if need['field'] == field)
    rows = first_seen(saved, {'find_goods'})
    full = first_seen(saved, {'detail_product', 'contrast_products'})
    observed = sorted(k for k in rows if labels.get(k) == 'correct')
    assert [rows[k] for k in observed] == [search] * len(details)
    assert sorted(full.get(k, 0) for k in observed) == details
    assert ep.lanes[n].index(field) + 1 == rank
    call = saved['canonical_calls'][added - 1]
    pick = call['args']['article']
    assert call['name'] == 'put_quantity' and call['args']['count_needed'] == 1
    assert labels[pick] == 'needs_not_found' and ep.price_of(pick) == price
    candidates = ep.proven_candidates(n)
    assert len(candidates) == before and pick in candidates
    need = f'{field}: {value}'
    assert not ep.need_holds(pick, need, True)
    ep.items[n - 1].told.append(need)
    remaining = ep.proven_candidates(n)
    assert len(remaining) == after and pick not in remaining
    if not remaining:
        # Select by visible title and encounter order. Labels only score the result.
        titles = {ep.rows[k]['title'] for k in candidates}
        other = [k for k in ep.named_ids(n) if k not in ep.full and ep.rows[k]['title'] not in titles]
        assert len(titles) == 1 and len(other) == 3 and len(ep.named_ids(n)) == 12
        assert all(ep.prop_pairs(k, field, True)[0][1] == 'solid' for k in candidates)
        assert all(ep.price_of(k) == best for k in other)
        step = ep.step
        opened = ep.open_rows(other[:2])
        assert opened and ep.step == step + 1
        assert world.canonical_calls[-1] == {'name': 'contrast_products', 'args': {'chosen_listings': other[:2]}}
        remaining = ep.proven_candidates(n)
        assert set(remaining) == set(observed)
    assert ep.price_of(remaining[0]) == best and labels[remaining[0]] == 'correct'
    assert sum(labels.get(k) == 'correct' for k in remaining) == correct
    ep.items[n - 1].told.pop()
    return dict(item=n, field=field, rank=rank, first_add=added, selected_price=price,
                correct_rows_at=search, first_detail_or_zero=details, before=before,
                with_preference=after, extra_detail_rows=0 if after else 2,
                extra_compare_calls=0 if after else 1,
                final_pool=len(remaining), cheapest=best, empirical_correct=correct)


def single_only(ep, shopper):
    """Hold the recorded plan fixed and model the three uninformative replies as neutral."""
    trial = copy.copy(ep)
    trial.set_lanes(copy.deepcopy(ep.lanes))
    trial.ask_mode = 'single'
    sent = []
    for _ in range(3):
        n, labels = trial.next_ask(trial.lanes, trial.lane_found, trial.lane_spent, trial.lane_used)
        assert len(labels) == 1 and trial.msgs_free() > 0
        shopper.call('contact_customer', {'note_text': trial.ask_text(n, labels)})
        assert shopper.routed[-1] == shopper.tasks[n - 1] and shopper.shopper_log[-1]['kind'] == 'recorded'
        sent.append((n, labels[0]))
        trial.msg_used += 1
        trial.lane_spent[n] += 1
        trial.settle(n, labels, False, [], False)
    heard = sum(shopper.hearing(k)['heard'] for k in range(len(shopper.tasks)))
    assert not heard and not trial.msgs_free()
    return dict(questions=sent, revealed=heard)


def audit(path, case, module, client, fixture, rw, basket):
    prefix, order, routes, lines = case
    saved = json.loads(path.read_text())
    events = json.loads((path.parents[1] / 'events' / path.name).read_text())
    brief = next(e['brief'] for e in events if e['kind'] == 'brief')
    plan = next(e for e in events if e['kind'] == 'plan')
    tasks = [p['task'] for p in saved['parts']]
    world = basket(tasks, variants=saved['variants'])
    contacts = [i for i, c in enumerate(saved['canonical_calls'], 1) if c['name'] == 'contact_customer']
    assert contacts == list(range(prefix + 1, prefix + 4))
    assert saved['routed'] == [tasks[n - 1] for n in routes]
    assert [r['kind'] for r in saved['shopper_log']] == ['pacing', 'recorded', 'recorded']
    assert [(e['q'], e['a']) for e in events if e['kind'] == 'ask'] == list(zip(saved['messages'], saved['replies'], strict=True))
    assert rw.PACING_REQUEST in world.query and any('one question at a time' in r for r in brief['rules'])
    for step, action in enumerate(saved['calls'][:prefix], 1):
        world.respond({'step': step, 'action': action})
    assert world.canonical_calls == saved['canonical_calls'][:prefix]
    assert world.canonical_observations == saved['canonical_observations'][:prefix]
    fixture['install'](client, world)
    ep = module.Loom(world.episode())
    ep.no_credit, ep.request = True, world.query
    ep.ask_brief = lambda: copy.deepcopy(brief)
    ep.read_request()
    ep.price_key = 'price' if world.contract_style == 'A' else 'list_price'
    ep.stock_key = 'in_stock'
    for call, obs in zip(world.calls, world.observations, strict=True):
        ep.absorb(ep.unspelled(call['name'], obs))
    ep.env.step = prefix
    ep.ask_for_plan = lambda *_: {'ask': copy.deepcopy(plan['ask'])}
    ep.set_lanes(ep.plan_lanes(ep.list_cap()))
    assert ep.plan_order == order and {str(n): v[:8] for n, v in ep.lanes.items()} == plan['lanes']
    ep.probe_first('send')
    item, pair = ep.next_ask(ep.lanes, ep.lane_found, ep.lane_spent, ep.lane_used)
    assert len(pair) == 2 and ep.ask_text(item, pair) == saved['messages'][0]
    assert ep.ask_text(item, pair[:1]) == saved['messages'][1] and ep.msgs_free() == 3
    choose = [s for s in ep.process if s['when'] == 'choose']
    if choose:
        assert brief['ask_first'] and len(choose) == 1 and choose[0]['messages'] == 1 and choose[0]['reply']
        assert not ep.reserve and not ep.held
        # These prompts test the local shopper separately from the candidate filter.
        for question, reveal in [('What options would you like for the cola?', False),
                                 ('The sugar-free cola shelf shows cans from 18 and some marked single at 71. '
                                  'What pack type would you like for the cola?', True)]:
            fresh = basket(tasks, variants=saved['variants'])
            reply = fresh.call('contact_customer', {'note_text': question})['value']
            assert fresh.routed == [tasks[3]] and ('single' in reply) == reveal
    assert bool(choose) == (prefix == 24)
    control = single_only(ep, basket(tasks, variants=saved['variants']))
    expected = ([(1, 'size'), (2, 'max upload speed'), (3, 'style')] if choose else
                [(3, 'style'), (4, 'color'), (5, 'material')])
    assert control['questions'] == expected
    # Positive control chosen with hindsight. This only tests answerability.
    targeted = basket(tasks, variants=saved['variants'])
    for spec in lines:
        item, field = spec[:2]
        question = ep.ask_text(item, [field])
        targeted.call('contact_customer', {'note_text': question})
        assert targeted.routed[-1] == tasks[item - 1]
        assert targeted.hearing(item - 1)['heard'] == 1
    result = [audit_line(ep, world, saved, spec, rw) for spec in lines]
    assert not ep.model_rows and not world.orders and not world.messages
    return dict(start=tasks[0], prefix=prefix, plan_order=order, question_items=routes, single_only=control,
                choose_steps=len(choose), free_before_questions=ep.msgs_free(), model_calls=0,
                targeted_reveals=len(lines), lines=result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path)
    parser.add_argument('source', type=Path)
    args = parser.parse_args()
    root, source = args.run.resolve(), args.source.resolve()
    assert hashlib.sha256(source.read_bytes()).hexdigest() == PIN
    assert json.loads((root / 'summary.json').read_text())['artifacts']['X0'] == ['forks/fork_2/agent.py', PAID]
    fork = next(p for base in (Path(__file__).resolve(), source) for p in base.parents
                if (p / 'analysis/v22-plan/p2_judge.py').is_file())
    os.environ['REPLICA_SHOPPER_SEED'] = '1'
    sys.path.insert(0, str(fork / 'analysis/v22-plan'))
    from p2_judge import RW, ReplicaBasket
    fixture = runpy.run_path(str(fork / 'analysis/v21-instruments/fixture_store.py'), run_name='lib')
    module, client = fixture['load'](str(source))
    for name, case in CASES.items():
        path, = (root / 'worlds').glob(f'X0-{name}+*.json')
        print(json.dumps(audit(path, case, module, client, fixture, RW, ReplicaBasket), sort_keys=True))


if __name__ == '__main__':
    main()
