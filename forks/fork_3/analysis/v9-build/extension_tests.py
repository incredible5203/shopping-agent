"""Public forward probes for explicit checkout mappings and alternate wording.

Run python3 -I -B extension_tests.py CANDIDATE.py SHA256 OUTPUT.json.
The local store checks exact arguments and whether the purchase guard ran.
"""
import json
from pathlib import Path
import runpy
import sys
import tempfile


PRIOR = Path(__file__).with_name('ending_tests.py')


def cases():
    codes = dict(type='string', enum=['Q', 'P'])
    labels = "Use 'P' to place the order. Use 'Q' to finish without buying."
    tool = 'Set action to P to purchase the cart. Set action to Q to end without a purchase.'
    pairs = [
        ('field prose', 'action', dict(codes, description=labels), 'P', 'Q', ''),
        ('tool prose', 'action', codes, 'P', 'Q', tool),
        ('tool mapping', 'action', codes, 'P', 'Q', 'action: P means buy; action: Q means do not buy.'),
        ('code table', 'action', dict(codes, description='P: checkout; Q: no purchase.'), 'P', 'Q', ''),
        ('boolean table', 'flag', dict(type='boolean', description='True means buy. False means decline.'), True, False, ''),
        ('explicit question', 'flag', dict(type='boolean', description='Whether to purchase the cart.'), True, False, ''),
        ('inverse question', 'flag', dict(type='string', enum=['yes', 'no'], description='Whether to decline.'), 'no', 'yes', ''),
        ('positive compound', 'makePurchase', dict(type='boolean'), True, False, ''),
        ('negative compound', 'skip_purchase', dict(type='boolean'), False, True, ''),
        ('compound codes', 'mode', dict(type='string', enum=['finalizeOrder', 'doNotBuy']), 'finalizeOrder', 'doNotBuy', ''),
        ('yes and no', 'buyCart', dict(type='string', enum=['NO', 'YES']), 'YES', 'NO', ''),
        ('text booleans', 'purchase', dict(type='string', enum=['false', 'true']), 'true', 'false', ''),
        ('inverse answers', 'declinePurchase', dict(type='string', enum=['yes', 'no']), 'no', 'yes', ''),
    ]
    for route in ('act', 'finish'):
        for label, key, schema, buy, decline, doc in pairs:
            blocks = ({key: decline}, {key: buy})
            for value, expected in ((buy, 'order'), (decline, 'decline')):
                yield label+' '+expected, route, {key: schema}, {key: value}, expected, dict(doc=doc, blocks=blocks)
        a, b = dict(action='P'), dict(action='Q')
        for label, description, doc in (
            ('contradiction', 'Q means buy.', tool),
            ('conditional', 'Q means decline if the cart is empty.', ''),
            ('different key', '', tool.replace('action', 'old_action')),
            ('negation', 'Never use Q to decline.', ''),
            ('unbound tool text', '', labels),
            ('word fragment', 'Qx means decline.', ''),
            ('unknown direction', 'P means buy.', ''),
            ('irrelevant data', 'P and Q are internal status codes.', ''),
        ):
            yield label, route, dict(action=dict(codes, description=description)), b, 'block', dict(doc=doc, blocks=(a, b))
        yield 'unlabeled yes no', route, dict(flag=dict(type='string', enum=['YES', 'NO'])), dict(flag='NO'), 'block', {}
        for phrase in ('Whether to buy if approved.', 'Do not ask whether to buy.'):
            yield phrase, route, dict(flag=dict(type='boolean', description=phrase)), dict(flag=False), 'block', {}
        yield 'incidental phrase', route, dict(skip_purchase_check=dict(type='boolean')), dict(skip_purchase_check=True), 'block', {}
        yield 'inconsistent field', route, dict(buyCart=dict(type='boolean', description='True means decline.')), dict(buyCart=True), 'block', {}
    yield 'explicit purchase veto', 'act', dict(action=codes), dict(action='P'), 'veto', dict(doc=tool)
    yield 'negative flag duty', 'act', dict(skipPurchase=dict(type='boolean')), dict(skipPurchase=False), 'veto', dict(duty=True)


def main():
    _, source, sha, output = sys.argv
    path = Path(source).resolve()
    prior = runpy.run_path(str(PRIOR))
    public = runpy.run_path(str(prior['PUBLIC']))
    digest = public['digest']
    assert digest(path) == sha
    sys.argv = [sys.argv[0], str(path)]
    f = runpy.run_path(str(public['FIXTURE']), run_name='extension_fixture')
    rows = [prior['check'](f, *case) for case in cases()]
    assert len(rows) == len({row['case'] for row in rows}) and digest(path) == sha
    failed = [r['case'] for r in rows if r['errors']]
    report = dict(sha256=sha, checker=digest(Path(__file__)), prior=digest(PRIOR),
                  public=digest(prior['PUBLIC']), fixture=digest(public['FIXTURE']), loader=digest(public['LOADER']),
                  count=len(rows), failed=failed, tests=rows)
    Path(output).write_text(json.dumps(report, indent=2)+'\n')
    print(f'{len(rows)-len(failed)}/{len(rows)} passed', failed)
    return int(bool(failed))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    with tempfile.TemporaryDirectory() as work:
        tempfile.tempdir = work
        raise SystemExit(main())
