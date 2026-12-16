"""Audit the checkout state at the actual outbound request, using only saved v8 calls.

Run from private/oro with ROOT PHASE. The paired reader supplies independently
reconstructed receipts and charges. The replay verifies the saved store responses.
Only comparison results and task identifiers are exported.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from regression_replay import player
from regression_inputs import read, digest, FORK
from paid import SHA
from paid_trace import CappedAttempt


def observe(p, attempts, holds, counts):
    m = p['agents']['cand']
    original = m.Cairn.gate

    def gate(agent, stage):
        result = original(agent, stage)
        if not result[0]:
            holds.append(dict(stage=stage, step=agent.step, approval_due=agent.approval_due()))
        return result

    m.Cairn.gate = gate
    validate = m.Cairn.order_check

    def order_check(agent):
        issues, fixes = validate(agent)
        counts['order_checks'] += 1
        counts['checks_with_issues'] += int(bool(issues))
        counts['checks_with_fixes'] += int(bool(fixes))
        return issues, fixes

    m.Cairn.order_check = order_check

    def post(path, payload):
        if path.startswith('/environment') and 'action' in payload:
            agent = sys._getframe(1).f_locals['self']
            action = payload['action']
            args = action['name'], action['args']
            if agent.is_buy(*args) and not agent.is_refuse(*args):
                sig = m._cart_sig(agent)
                approved = agent.__dict__.get('approved_sig')
                cart = {i: agent.held_units(i) for i in agent.cart_ids() if agent.held_units(i)}
                attempts.append(dict(step=payload['step'], cart=cart, approval_due=agent.approval_due(),
                                     approval_current=approved == sig,
                                     held=agent.__dict__.get('order_hold') == sig,
                                     pending=bool(agent.__dict__.get('cart_pending'))))
        return type(m._env).post_verbose(m._env, path, payload)

    m._env.post_verbose = post

    def observe_json(cls):
        ask = cls.ask_json

        def wrapped(*args, **kwargs):
            result = ask(*args, **kwargs)
            counts[cls.__name__ + ('_object' if isinstance(result, dict) else '_no_object')] += 1
            return result
        cls.ask_json = wrapped

    for cls in (m.Cairn, m.KmAsk):
        observe_json(cls)


def audit(root, phase):
    source = FORK / 'agent.py'
    path = root / ('kl-held.json' if phase == 'kl' else phase + '.json')
    report = read(path)
    assert report['sha256'] == SHA == digest(source) and report['phase'] == phase
    p = player(source, SHA, 7)
    attempts, holds, counts, flags, notes = [], [], Counter(), [], {}
    observe(p, attempts, holds, counts)
    for cell in report['candidate']:
        folder = root / cell['run']
        recorded = p['replay'].load_calls(folder / 'calls.jsonl')
        episodes = {e['task']: e for e in map(json.loads, (folder / 'episodes.jsonl').read_text().splitlines())}
        assert len(episodes) == len(cell['episodes']) and episodes.keys() == recorded.keys()
        for row in cell['episodes']:
            attempts.clear()
            holds.clear()
            t = row['task']
            key = row['cell'] + '/' + t
            e = episodes[t]
            w = read(folder / 'worlds' / ('X0-' + t + '.json'))
            refused = sum(bool(r.get('capped')) for r in recorded[t])
            if refused:
                assert phase == 'kl' and report['summary']['review'] and not report['summary']['bars']['KL']
            inputs = [CappedAttempt(r) if r.get('capped') else r for r in recorded[t]]
            result = p['play']('cand', inputs, w, t)
            assert result['stop'] is None and result['matched_store'] and result['parts'] == p['expected'](e), key
            assert len(result['sent']) == len(recorded[t]) == e['inference_calls'] + refused, key
            assert all(result[k] == w[k] == e[k] for k in ('orders', 'declines')), key
            assert p['world'].canonical_observations == w['canonical_observations'], key
            assert p['world'].canonical_calls == w['canonical_calls'], key
            assert len(attempts) == len(row['checkout_attempts']), key
            for state, target in zip(attempts, row['checkout_attempts']):
                cart = state.pop('cart')
                state['cart_verified'] = cart == target['cart']
                state['refused'] = target['refused']
                if (state['pending'] or state['held'] or not state['cart_verified']
                        or (state['approval_due'] and not state['approval_current'])):
                    flags.append(key)
                counts['approval_required'] += int(state['approval_due'])
                counts['approval_matched'] += int(state['approval_due'] and state['approval_current'])
                counts['refused_checkouts'] += int(state['refused'])
            counts.update(episodes=1, attempts=len(attempts), model_calls=e['inference_calls'],
                          budget_refusals=refused,
                          orders=int(row['ordered']), gate_stops=len(holds), refused_writes=len(row['refused_or_unknown']))
            counts.update({'request_' + kind: 1 for kind in set(x[0] for x in result['sent'])
                           if kind != 'transport error'})
            if (holds or any(a['approval_due'] or a['refused'] for a in attempts)
                    or key in flags or row['refused_or_unknown'] or any(status != 'clear' for _, status in row['gates'])):
                notes[key] = dict(holds=holds.copy(), attempts=attempts.copy(), writes=row['refused_or_unknown'],
                                  responses=row['gates'], ordered=row['ordered'])
    assert counts['episodes'] == report['summary']['paired'] and counts['orders'] == report['summary']['orders']
    return dict(build=report['build'], sha256=SHA, phase=phase, source_report=digest(path),
                counts=counts, request_counts_are_episodes=True, flags=flags, review=notes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('phase', choices=['kl', 'j5', 'ce'])
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError('Assertions required')
    with tempfile.TemporaryDirectory() as work:
        tempfile.tempdir = work
        record = audit(args.root, args.phase)
    path = args.root / (args.phase + '-decisions.json')
    path.write_text(json.dumps(record, sort_keys=True, indent=2) + '\n')
    print(record['counts'], 'Review', len(record['review']), 'Flags', record['flags'])
    return int(bool(record['flags']))


if __name__ == '__main__':
    sys.exit(main())
