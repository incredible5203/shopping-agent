"""Additional v8 review checks. The original 117 expectations remain in checkout_matrix.py.

From private/oro, use checkout.py's --candidate, --sha256 and optional --json arguments.
A positive case must preserve the correct cart. A decline cannot substitute for a purchase.
All 16 cases run with diagnostics on and off in both row orders.
"""
from pathlib import Path
import runpy
import signal
import subprocess
import sys
import tempfile
import traceback


BASE = Path(__file__).resolve().with_name('checkout.py')
C = runpy.run_path(str(BASE))
ONE = 'Buy one red bowl and one blue cup. '
TWO = 'Buy one red bowl and two blue cups. '
CASES = [
    ('currency is not a quantity', 'count', 'buy', ONE + 'My limit is $20 for the cup.'),
    ('numeric cap is not a quantity', 'count', 'buy', ONE + 'Spend up to 20 on the cup.'),
    ('space is not a quantity', 'count', 'buy', ONE + 'The kitchen has space for two blue cups.'),
    ('elapsed time is not a quantity', 'count', 'buy', ONE + 'Two days ago cup number 1 broke.'),
    ('combined demand', 'two', 'buy', 'Buy one red bowl and two units of the same blue cup.'),
    ('identical units', 'two', 'buy', 'Buy one red bowl and two identical blue cups.'),
    ('learned colors, sparse listing, exact order', 'heard', 'buy', 'sparse'),
    ('learned colors, sparse listing, duplicate', 'heard', 'decline', 'sparse'),
    ('learned colors, complete listing, exact order', 'heard', 'buy', 'complete'),
    ('learned colors, complete listing, duplicate', 'heard', 'decline', 'complete'),
    ('approval on current cart', 'approval', 'buy', 'approved'),
    ('approval cannot clear a later hold', 'approval', 'decline', 'held'),
    ('repair returns to a held signature with earlier approval', 'approval', 'decline', 'repair'),
    ('split authorized', 'split', 'buy', TWO + 'You may split the two units across different listings.'),
    ('split denied', 'split', 'decline', TWO + 'Do not split the two units across different listings.'),
    ('split unspecified for identical units', 'split', 'decline', 'Buy one red bowl and two identical blue cups.'),
]


def run_trial(f, family, expect, detail, reverse, diagnostic):
    config = dict(reverse=reverse)
    if family in ('two', 'count'):
        config.update(alias_goal=True, held=2 if family == 'two' else 1)
    if family == 'heard':
        config.update(extra='cup', separate=True, offset_color=expect == 'decline', two_keys=detail == 'complete')
    if family == 'approval':
        config.update(approval='unchanged', hold=detail != 'approved', held=2 if detail == 'repair' else 1,
                      route='direct')
    if family == 'split':
        config.update(extra='cup', want=2)
    s, store, target = C['setup'](f, config)
    evidence = {}
    if family in ('two', 'count', 'split'):
        s.request = detail
        evidence['parsing'] = C['parse_brief'](f, s, store, config)
        if family == 'two':
            target['C200'] = 2
        if family == 'split':
            target = {'B100': 1, 'C200': 1, 'X300': 1} if expect == 'buy' else None
    if family == 'heard':
        s.request = 'Buy one red bowl, one cup for me and one cup for my sister.'
        for item in s.items[1:]:
            item.musts.clear()
        learned = []
        s.take_heard({'needs': [dict(item=2, need='color: blue'), dict(item=3, need='color: green')]}, learned)
        evidence.update(learned=learned, needs=s.needs_now())
        store.check({(2, 'color: blue'), (3, 'color: green')} <= set(s.needs_now()), 'told colors missing')
    if family == 'approval' and detail == 'repair':
        # The shopper first approved the requested quantity, then explicitly put it on hold.
        # The current two-cup cart has not been approved. A correction restores the held signature.
        s.approved_sig = s.order_hold
    before = store.snapshot()
    warnings = {}
    if diagnostic:
        labels = [(g.name, g.shelf, g.qty) for g in s.items]
        warnings = dict(lines=s.line_faults(), final=s.buy_faults())
        store.check(labels == [(g.name, g.shelf, g.qty) for g in s.items], 'diagnostics changed requests')
    C['route_order'](f, s, store, config)
    orders = [r for r in store.log if r['op'] == 'order']
    edits = [r for r in store.log if r['op'] == 'set_qty']
    bought = [r['before']['cart'] for r in orders if r['status'] == 'accepted']
    store.check(s.finished and sum(r['finished'] for r in store.log) == 1, 'missing or repeated ending')
    if expect == 'buy':
        store.check(len(orders) == 1 and bought == [target] and store.end == 'accepted', 'lost or wrong valid order')
        store.checkpoint('final quantities')
    else:
        store.check(not orders and store.end == 'declined', 'blocked cart reached checkout or did not decline')
    if family == 'approval' and detail == 'repair':
        store.check(len(edits) == 1 and edits[0]['after']['cart'] == target, 'held-signature repair not exercised')
    else:
        store.check(not edits, 'unjustified edit')
    return dict(request=s.request, target=target, before=before, events=store.log, evidence=evidence,
                purchases=bought, terminal=store.end, checkpoints=store.checkpoints, models=store.model.model_calls,
                errors=store.errors, diagnostics=warnings)


def check(f, index, name, family, expect, detail):
    case_id = f'review-{index:02d}'
    errors, trials = [], []
    for reverse in (False, True):
        pair = []
        for diagnostic in (False, True):
            try:
                signal.alarm(10)
                row = run_trial(f, family, expect, detail, reverse, diagnostic)
            except (Exception, C['CaseTimeout']):
                row = dict(errors=[traceback.format_exc(limit=5)])
            finally:
                signal.alarm(0)
            trials.append(dict(run=f'{case_id}-reverse{int(reverse)}-diagnostics{int(diagnostic)}', **row))
            errors.extend(row['errors'])
            pair.append({k: v for k, v in row.items() if k != 'diagnostics'})
        if pair[0] != pair[1]:
            errors.append('diagnostic calls changed execution')
    return dict(id=case_id, case=name, family=family, expected=expect, trials=trials, errors=list(dict.fromkeys(errors)))


def main(args):
    digest = C['digest']
    assert len(CASES) == len({case[0] for case in CASES}) == 16
    data = args.candidate.read_bytes()
    assert len(data) < 900000 and digest(args.candidate) == args.sha256
    data.decode('utf-8')
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
    inputs = {str(p.resolve().relative_to(Path.cwd())): digest(p) for p in [*C['INPUTS'], Path(__file__)]}
    print('candidate', args.candidate, args.sha256, 'bytes', len(data), 'repository revision', revision)
    if args.json:
        assert args.json.suffix == '.json' and args.json.resolve() != args.candidate.resolve()
    sys.argv = ['offline']
    original = runpy.run_path(str(C['ORIGINAL']))
    f = original['load_fixture'](args.candidate)
    results = [check(f, i, *case) for i, case in enumerate(CASES, 1)]
    assert len({t['run'] for r in results for t in r['trials']}) == 64
    assert digest(args.candidate) == args.sha256
    failures = [r for r in results if r['errors']]
    print('Supplementary cases', len(results) - len(failures), '/', len(results))
    for row in failures:
        print('FAIL', row['id'], row['case'], '|', ' | '.join(row['errors']))
    if args.json:
        report = dict(candidate=str(args.candidate), sha256=args.sha256, revision=revision, size=len(data),
                      inputs=inputs, passed=not failures, cases=results)
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(C['canonical'](report) + '\n', encoding='utf-8')
        print('Evidence', args.json, digest(args.json))
    return int(bool(failures))


if __name__ == '__main__':
    if sys.flags.optimize:
        raise SystemExit('Run with assertions enabled.')
    signal.signal(signal.SIGALRM, C['timeout'])
    options = C['read_args']()
    with tempfile.TemporaryDirectory() as work:
        tempfile.tempdir = work
        sys.exit(main(options))

