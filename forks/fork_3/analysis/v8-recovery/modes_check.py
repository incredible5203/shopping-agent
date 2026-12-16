"""One-step shared checkout and decline controls. Run with assertions enabled.

python3 -I -B modes_check.py CANDIDATE.py HASH OUT.json

The v4 fixture loads the candidate with a local proxy stub. The store below
judges the actual operation and fields independently of the agent's routing.
These are constructed schemas, not replays of a race or a protected interface.
"""
import copy
import hashlib
from itertools import product
import json
from pathlib import Path
import runpy
import sys
import tempfile


FIXTURE = Path(__file__).resolve().parents[1] / 'v4-build/guard_fixtures_v4.py'
MODES = (
    ('YES', 'NO'),
    ('checkout', 'pass'),
    ('commit', 'no_order'),
    ('order', 'no_order'),
    ('submit_purchase', 'stand_down'),
)
FULL = {'B100': 1, 'C200': 1}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def schema(**fields):
    return dict(type='object', properties=fields, required=list(fields), additionalProperties=False)


class Store:
    def __init__(self, proxy, step, mode, nested, confirm, cart):
        self.proxy, self.step, self.cart = proxy, step, dict(cart)
        self.purchase, self.decline = mode
        self.nested, self.confirm = nested, confirm
        self.calls, self.errors, self.orders, self.declines = [], [], [], 0

    def reject(self, reason):
        self.errors.append(reason)
        return self.proxy.Result(dict(step=self.step, finished=False, observation={'error': 'invalid_arguments'}))

    def __call__(self, path, body):
        if path == '/inference/chat/completions':
            return self.models(path, body)
        self.calls.append(dict(path=path, body=copy.deepcopy(body)))
        if len(self.calls) != 1 or path != '/environment/call' or body.get('step') != self.step:
            return self.reject('extra, non-store or wrong-step call')
        action = body['action']
        if action['name'] != 'finish':
            return self.reject('unexpected tool')
        args = copy.deepcopy(action["args"])
        if self.nested:
            if set(args) != {'options'} or type(args['options']) is not dict:
                return self.reject('expected a nested operation')
            args = args['options']
        if self.purchase == 'YES' and 'purchase' in args:
            args['decision'] = args.pop('purchase')
        if set(args) != ({'decision', 'confirmed'} if self.confirm else {'decision'}):
            return self.reject('missing or unexpected fields')
        if args['decision'] not in (self.purchase, self.decline):
            return self.reject('unknown operation')
        buying = args['decision'] == self.purchase
        if self.confirm and args['confirmed'] is not buying:
            return self.reject('confirmation must be a Boolean matching the decision')
        if buying:
            self.orders.append(dict(self.cart))
        else:
            self.declines += 1
        return self.proxy.Result(dict(step=self.step, finished=True,
                                      observation=dict(status='ordered' if buying else 'ended')))


def check(fixture, mode, nested, confirm, buy, reversed_brief):
    episode = fixture['basket']()
    episode.max_steps = episode.step + 1
    episode.cart_lines = dict(FULL) if buy else {}
    episode.roles.update(buy='finish', refuse='finish')
    field = 'purchase' if mode[0] == 'YES' else 'decision'
    props = {field: dict(type='string', enum=list(reversed(mode)))}
    if confirm:
        props['confirmed'] = dict(type='boolean')
    fields = schema(**props)
    form = schema(options=fields) if nested else fields
    episode.schemas['finish'] = form
    episode.tools = [t for t in episode.tools if t['function']['name'] not in ('order', 'decline')]
    episode.tools.append(dict(type='function', function=dict(name='finish', parameters=form,
                         description=f'{mode[0]} purchases the cart. {mode[1]} closes without a purchase.')))
    for role, value in zip(('buy_args', 'refuse_args'), mode):
        fixed = {field: value}
        if confirm:
            fixed['confirmed'] = role == 'buy_args'
        episode.brief[role] = dict(options=fixed) if nested else fixed

    if reversed_brief:
        episode.brief['buy_args'], episode.brief['refuse_args'] = episode.brief['refuse_args'], episode.brief['buy_args']
    store = Store(fixture['proxy'], episode.max_steps, mode, nested, confirm, episode.cart_lines)
    store.models = fixture['Router']()
    fixture['proxy'].ProxyClient.post_verbose = store
    checked = []
    previous = episode.buy_faults

    def watch():
        checked.append(len(store.calls))
        return previous()

    episode.buy_faults = watch
    episode.finish()
    if store.orders != ([FULL] if buy else []) or store.declines != int(not buy):
        store.errors.append('wrong accepted operation or basket')
    if not episode.finished or episode.step != store.step or len(store.calls) != 1:
        store.errors.append('missing one-step completion')
    if buy != (0 in checked):
        store.errors.append('missing purchase check or decline sent through purchase check')
    label = '/'.join((*mode, 'reversed' if reversed_brief else 'direct', 'nested' if nested else 'flat', 'flag' if confirm else 'plain',
                      'order' if buy else 'decline'))
    return dict(case=label, errors=store.errors, calls=store.calls, orders=store.orders,
                declines=store.declines, model_stubs=store.models.model_calls, checks_before_send=checked.count(0), finished=episode.finished)


def main():
    _, source, sha, output = sys.argv
    path = Path(source).resolve()
    assert digest(path) == sha
    sys.argv = [sys.argv[0], str(path)]
    fixture = runpy.run_path(str(FIXTURE), run_name='mode_fixture')
    rows = [check(fixture, mode, nested, confirm, buy, flipped)
            for mode, nested, confirm, buy, flipped in product(MODES, (False, True), (False, True), (False, True), (False, True))]
    assert len(rows) == len({row['case'] for row in rows}) == 80
    assert digest(path) == sha
    failures = [r['case'] for r in rows if r['errors']]
    report = dict(sha256=sha, checker=digest(Path(__file__)), fixture=digest(FIXTURE),
                  v3_loader=digest(Path(fixture['g3'].__file__)), count=len(rows), failed=failures,
                  orders=sum(len(r['orders']) for r in rows), declines=sum(r['declines'] for r in rows), tests=rows)
    Path(output).write_text(json.dumps(report, indent=2) + '\n')
    print(f"{len(rows) - len(failures)}/{len(rows)} passed, {report['orders']} orders, {report['declines']} declines")
    return int(bool(failures))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    with tempfile.TemporaryDirectory() as work:
        tempfile.tempdir = work
        raise SystemExit(main())
