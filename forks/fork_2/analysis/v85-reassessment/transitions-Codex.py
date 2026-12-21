"""Simulate independent store semantics at the environment boundary. No model calls."""
import itertools
import json
from pathlib import Path
import runpy
import sys
import types
from unittest.mock import patch

helpers = runpy.run_path(str(Path(__file__).with_name('directions-Codex.py')))


def drive(loom, verbs, reverse, kind, stop):
    props = helpers['contract']("action", verbs[::-1] if reverse else verbs)
    a = helpers['setup'](loom, props, 'action')
    a.checkout_permission = 'previous'
    actual = dict(a.cart_lines)
    actions = []
    add, drop = verbs
    expected = [(drop, 'jam', 2), (add, 'jam', 1) if kind == 'fix' else (add, 'mug', 2)]
    if stop == 'cancelled':
        a.mandate = 'stop'
    keep = a.left() if stop == 'reserve' else 1

    def dispatch(name, args):
        assert name == "edit" and set(args) == set(props)
        op, sku, quantity = (args[key] for key in ('action', 'sku', 'units'))
        assert op in verbs and sku in a.rows
        assert type(quantity) is int and 1 <= quantity <= 9
        actions.append((op, sku, quantity))
        a.env.step += 1
        confirmed = len(actions) != stop
        if confirmed:
            result = actual.get(sku, 0) + (quantity if op == add else -quantity)
            if result <= 0:
                actual.pop(sku, None)
            else:
                actual[sku] = result
        return {'observation': {'ok': confirmed}, 'finished': False}

    a.env.call = dispatch
    if kind == 'fix':
        count = len(a.fix_counts([('jam', 2, 1)], keep))
    else:
        count = 2 if a.run_cart({'pen': 1, 'mug': 2}, ['jam'], keep) else 0
    sent = 0 if stop in ('reserve', 'cancelled') else (stop or 2)
    accepted = sent - int(stop in (1, 2))
    target = [{'jam': 2, 'pen': 1}, {'pen': 1}, {'pen': 1, **({'jam': 1} if kind == 'fix' else {'mug': 2})}][accepted]
    assert a.buys == 0 and a.calls == 0
    assert a.step == sent and count == (accepted if kind == 'fix' or accepted == 2 else 0), (kind, stop, actions, count, a.step)
    assert a.checkout_permission == (None if accepted else 'previous')
    assert a.failed_edits == int(stop in (1, 2))
    return actual == a.cart_lines == target and actions == expected[:sent]


def main():
    if len(sys.argv) < 2 or not __debug__:
        raise SystemExit('Supply at least one candidate path')
    local = types.ModuleType('src.agent.proxy_client')
    local.ProxyClient = helpers['Proxy']
    with patch.dict(sys.modules, {'src.agent.proxy_client': local}):
        for arg in sys.argv[1:]:
            loom = runpy.run_path(arg)['Loom']
            scores = {k: [] for k in ('forward', 'reverse', 'reserve/cancel')}
            for verbs, reverse, kind, stop in itertools.product(
                [('place','drop'), ('add','remove'), ('plus','discard')], (True, False),
                ('fix', 'replace'), (None, 1, 2, 'reserve','cancelled')):
                correct = drive(loom, verbs, reverse, kind, stop)
                blocked = stop in ('reserve','cancelled')
                scores['reserve/cancel' if blocked else 'reverse' if reverse else 'forward'].append(correct)
                if blocked or not reverse or hasattr(loom, 'cart_spec'):
                    assert correct, (verbs, reverse, kind, stop)
            print(json.dumps({'program': Path(arg).name, **{k: f'{sum(v)}/{len(v)}' for k,v in scores.items()}}))


if __name__ == '__main__':
    main()
