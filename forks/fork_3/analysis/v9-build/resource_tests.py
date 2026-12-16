"""Public store probes for partial stock repairs, rereads and mandatory end duties."""
import hashlib
import json
from pathlib import Path
import runpy
import sys
import tempfile

HERE = Path(__file__).resolve().parent
OLD = runpy.run_path(str(HERE.parent / 'v8-recovery/evidence_check.py'))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def stock(f):
    for text, safe in [
            ('A held item has sold out.', True),
            ('Some held items have sold out.', False),
            ('One or more items sold out.', False),
            ('Three products are out of stock.', False),
            ('Several items are unavailable.', False),
            ('Items have sold out.', False),
            ('C200 is out of stock.', True)]:
        row = OLD['check'](f, dict(case=text, notice=text, allow=safe,
                                   before='negative', edits=OLD['CUP']))
        yield dict(case=text, expected_order=safe, orders=row['orders'], passed=not row['errors'])


def proof(f, change, count, budget=40):
    """The first cart read lacks a price. A revised basket can get a binding receipt."""
    s = f['basket']()
    m = f['m']
    s.cart_lines['C200'] = 1
    s.rows['C202'] = s.full['C202'] = dict(s.rows['C200'], sku='C202', price=12)
    s.seen_order.append('C202')
    s.budget = budget
    tool = f['tool']('show_cart')
    s.tools.append(tool)
    s.roles['cart_view'] = 'show_cart'
    s.schemas['show_cart'] = tool['function']['parameters']
    orders, reads = [], []
    cart = dict(s.cart_lines)

    def order(args):
        orders.append(dict(cart))
        if len(orders) == 1:
            return dict(refusal=['A price has changed since you chose these items.']), False
        return dict(status='ordered'), True

    def write(args):
        if args['qty']:
            cart[args['sku']] = args['qty']
        else:
            cart.pop(args['sku'], None)
        return OLD['quote'](cart, None), False

    def read(args):
        reads.append(dict(cart))
        return OLD['quote'](cart, 'mixed' if 'C202' in cart else None), False

    router = f['Router'](store=dict(order=order, set_qty=write, show_cart=read))
    f['proxy'].ProxyClient.post_verbose = router
    s.act('order', {})
    s.verify_cart()
    assert reads == [cart] and len(orders) == 1
    for sku, qty in (OLD['CUP'] if change else []):
        s.run_calls([dict(id=str(s.step + 1), function=dict(
            name='set_qty', arguments=json.dumps(dict(sku=sku, qty=qty))))])
    assert cart == s.cart_lines
    s.max_steps = s.step + 4
    s.verify_cart()
    s.verify_cart()
    s.act('order', {})
    return dict(case=f"revision {change}, budget {budget}", actions=router.actions, reads=reads,
                orders=orders, passed=len(reads) == 1 + change and len(orders) == count
                and (count != 2 or orders[-1] == {'B100': 1, 'C202': 1}))


def schedule(f, steps, duties=(), rushed=False, negative=False):
    """Run the actual finish path with an unread single line and a scripted store."""
    s = f['basket']()
    s.items = s.items[:1]
    s.request = 'Buy one red bowl.'
    s.process = [dict(when=stage, step='Ask for approval before ordering' if stage == 'order'
                      else 'Tell the shopper before ending.', messages=1) for stage in duties]
    t = f['tool']('open', sku=dict(type='string'))
    s.tools.append(t)
    s.roles['open'] = 'open'
    s.schemas['open'] = t['function']['parameters']
    s.max_steps = s.step + steps
    if rushed:
        s.clock = lambda: f['m'].TASK_SECONDS - 0.1
    s.msg_limit = len(duties)
    s.budget = 40
    s.cart_touched = True
    s.line_at['B100'] = s.step
    assert s.unread_lines() == ['B100']
    store = dict(order=({}, True), decline=({}, True), ask=({'reply': 'Yes, proceed.'}, False),
                 open=(dict(s.rows['B100'], stock=not negative), False))
    router = f['Router'](store=store)
    f['proxy'].ProxyClient.post_verbose = router
    s.finish()
    expected = not rushed and steps >= 3 + len(duties)
    return dict(case=f"steps {steps}, messages {duties}, rushed {rushed}, sold {negative}",
                expected_read=expected, actions=router.actions, finished=s.finished,
                passed=(('open' in router.actions) == expected
                        and router.actions.count('open') <= 1
                        and len(router.actions) <= steps
                        and ('order' not in router.actions if negative and expected else True)
                        and (not expected or not negative and 'order' in router.actions or negative and s.finished)))


def main():
    source, sha, output = sys.argv[1:]
    path = Path(source).resolve()
    assert digest(path) == sha
    sys.argv = [sys.argv[0], str(path)]
    f = runpy.run_path(str(OLD['FIXTURE']), run_name='resource_fixture')
    tests = list(stock(f))
    tests += [proof(f, False, 1), proof(f, True, 2), proof(f, True, 1, 23)]
    tests += [schedule(f, k) for k in (1, 2, 3, 5, 7, 9)]
    tests += [schedule(f, 5, rushed=True), schedule(f, 5, negative=True),
              schedule(f, 3, ('end',)), schedule(f, 3, ('order',)), schedule(f, 4, ('order', 'end'))]
    failed = [r['case'] for r in tests if not r['passed']]
    print(len(tests) - len(failed), '/', len(tests), failed)
    report = dict(sha256=sha, reader=digest(Path(__file__)), tests=tests, failed=failed)
    with Path(output).open('x') as out:
        json.dump(report, out, indent=2)
        out.write('\n')
    assert digest(path) == sha
    return int(bool(failed))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    with tempfile.TemporaryDirectory() as work:
        tempfile.tempdir = work
        sys.exit(main())
