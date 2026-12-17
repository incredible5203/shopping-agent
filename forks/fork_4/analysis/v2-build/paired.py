"""Pair a local fork_4 build against the committed v1 artifact using offline shops."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import traceback

HERE = Path(__file__).resolve().parent
PLAN = HERE.parent / 'v2-plan'
TEMP = Path('/tmp/oro-f4-v1/build-paired')
V1 = 'e471ca0d25b22fb467be8dd2fe6a65418802c2fa'
sys.path.insert(0, str(PLAN))
import compare_arms as ca
import invariance
import preservation
import recheck


def fast_run(source):
    a = ca.sp.orders.measure.agent = ca.sp.orders.load(source)
    rows = recheck.with_audit(a)
    rows['stores'] = invariance.run(a)
    a.time = ca.sp.review.Clock()
    orders = ca.sp.orders.controls(a)
    review = ca.sp.review.run(a)
    recovery = {f'{mode}_{left}': ca.sp.recover(a, mode, left) for mode, left in ca.RECOVERY}
    repriced = {k: ca.pr.run(a, k == 'renewed') for k in ('stale', 'renewed')}
    controls = dict(order_controls=len(orders), independent=len(review),
                    failed_orders=[name for name, ok in orders.items() if not ok],
                    failed_independent=[r['name'] for r in review if not r['ok']],
                    recovery=recovery, repriced=repriced)
    return rows, controls


def row_name(row):
    return row.get('reply', row.get('case'))


def group_by_config(rows):
    groups = {}
    for row in rows:
        key = (row.get('reader'), row.get('limit'))
        groups.setdefault(key, []).append(row)
    return groups


def fast(before, after, failures):
    history = json.loads((PLAN / 'recheck.json').read_bytes())['arms']
    variants = json.loads((PLAN / 'invariance.json').read_bytes())['arms']
    old, checks = fast_run(before)
    new, controls = fast_run(after)
    out = dict(panels={}, controls=controls)
    assert checks['recovery'] == history['v1']['recovery']
    assert checks['repriced'] == history['v1']['repriced']
    assert not checks['failed_orders'] and not checks['failed_independent']
    for name, prior in old.items():
        rows = new[name]
        ref = ca.compare(prior, prior, name)
        recorded = history['v1'][name] if name != 'stores' else variants['v1']['paired']
        assert ref == recorded, (name, ref, recorded)
        try:
            result = ca.compare(rows, prior, name)
        except AssertionError:
            # Preserve the specific broken configuration instead of averaging it away.
            groups = group_by_config(rows)
            details = []
            for key, batch in group_by_config(prior).items():
                other = groups.get(key, [])
                for i, row in enumerate(batch):
                    if i >= len(other) or not other[i].get('protocol', True) or row['ok'] != other[i]['ok']:
                        details.append(dict(config=key, row=i+1, case=row_name(row),
                                            received=other[i] if i < len(other) else None))
            failures.append(dict(panel=name, error='protocol, row alignment or configuration disagreement',
                                 changed=details))
            continue
        batch = next(iter(group_by_config(rows).values()))
        out['panels'][name] = dict(v1=[ref['granted'], ref['blocked']], **result)
        if 'models_all_configs' in ref:
            out['panels'][name]['v1_requests'] = ref['models_all_configs']
            increases = []
            for key, group in group_by_config(rows).items():
                prior_group = group_by_config(prior)[key]
                for i, (old_row, new_row) in enumerate(zip(prior_group, group), 1):
                    if new_row['models'] > old_row['models']:
                        increases.append(dict(row=i, reader=key[0], limit=key[1],
                                              requests=[old_row['models'], new_row['models']],
                                              passed=[old_row['ok'], new_row['ok']]))
            out['panels'][name]['increased_calls'] = increases
        for field in ('lost', 'unsafe'):
            if result[field]:
                failures.append(dict(panel=name, reason=field,
                                     rows={n: row_name(batch[n-1]) for n in result[field]}))
        if name == 'original' and result['misses']:
            failures.append(dict(panel=name, reason='missed required positive control',
                                 rows={n: row_name(batch[n-1]) for n in result['misses']}))
        # A purchase can be expected eventually but sent before the required renewal.
        for i, row in enumerate(batch, 1):
            if ('checkout' in row.get('expected', []) and 'checkout' in row['actions']
                    and row['actions'] != row['expected']):
                failures.append(dict(panel=name, row=i, reason='incorrect checkout sequence',
                                     expected=row['expected'], received=row['actions']))
        # Also surface any missing planning gains independently of the v1 comparison.
        target = history['bounded'][name] if name != 'stores' else variants['bounded']['paired']
        lost_targets = sorted(set(target['gained']) - set(result['gained']))
        if lost_targets:
            out['panels'][name]['unretained_trial_gains'] = lost_targets
            failures.append(dict(panel=name, reason='lost planning gains', rows=lost_targets))
        if result.get('models_all_configs', 0) > ref.get('models_all_configs', 0):
            failures.append(dict(panel=name, reason='increased aggregate requests',
                                 v1=ref['models_all_configs'], candidate=result['models_all_configs']))
    for field in ('failed_orders', 'failed_independent'):
        if controls[field]:
            failures.append({field: controls[field]})
    for key, current in controls['recovery'].items():
        prior = checks['recovery'][key]
        if current['actions'] != prior['actions'] or sum(current['models'].values()) > sum(prior['models'].values()):
            failures.append(dict(recovery=key, v1=prior, candidate=current))
    if controls['repriced'] != checks['repriced']:
        failures.append(dict(repriced=checks['repriced'], candidate=controls['repriced']))
    return out


def differences(old, new, at=''):
    """Identify the first changed rows when the strict preservation grader fails."""
    if isinstance(old, dict) and isinstance(new, dict):
        for key in sorted(old.keys() | new.keys()):
            yield from differences(old.get(key), new.get(key), at+'/'+key)
    elif isinstance(old, list) and isinstance(new, list) and len(old) == len(new):
        for index, (left, right) in enumerate(zip(old, new), 1):
            yield from differences(left, right, f'{at}/{index}')
    elif old != new:
        yield dict(path=at, v1=str(old)[:180], candidate=str(new)[:180])


def guards(before, after, failures):
    ref, data = {}, {}
    for suite in preservation.SUITES:
        ref[suite] = preservation.run(before, suite)
        try:
            data[suite] = preservation.run(after, suite)
        except subprocess.CalledProcessError as exc:
            detail = dict(suite=suite, exit=exc.returncode)
            if exc.output:
                observed = json.loads(exc.output)
                detail['failed'] = observed.get('failed') or [
                    row for row in observed.get('rows', []) if not row.get('ok', True)]
                detail['controls'] = [k for k, ok in observed.get('controls', {}).items() if not ok]
            failures.append(detail)
    control = preservation.audit(ref, ref)
    stored = json.loads((PLAN / 'rechecked-guards.json').read_bytes())['arms']['v1']
    assert dict(sha256=ca.PIN['v1'], **control) == stored, 'v1 fixture drift'
    out = dict(suites=list(data), v1=control)
    if data.keys() == ref.keys():
        try:
            out['candidate'] = preservation.audit(data, ref)
        except AssertionError:
            # Check one suite at a time so an earlier failure cannot conceal another.
            previous = len(failures)
            for suite in preservation.SUITES:
                try:
                    preservation.audit({**ref, suite: data[suite]}, ref)
                except AssertionError:
                    diff = list(differences(ref[suite], data[suite]))
                    failures.append(dict(suite=suite, count=len(diff), differences=diff[:20]))
            if len(failures) == previous:
                raise
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('agent', type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--fast', action='store_true', help='wording, seeded controls, recovery and repricing')
    mode.add_argument('--guards', action='store_true', help='nine existing v1 suites only')
    parser.add_argument('--diagnose', action='store_true', help='return success on measured regressions')
    args = parser.parse_args()
    candidate = args.agent.resolve(strict=True)
    if not (candidate.is_relative_to(HERE.parents[1]) or candidate.is_relative_to(TEMP.parent)):
        parser.error('expected a local fork_4 copy or an offline trial under /tmp/oro-f4-v1')
    assert __debug__
    raw = candidate.read_bytes()
    base = subprocess.check_output(['git', 'show', V1+':forks/fork_4/dist/agent.py'], cwd=HERE.parents[3])
    assert sha256(base).hexdigest() == ca.PIN['v1']
    failures = []
    result = dict(sha256=sha256(raw).hexdigest(), bytes=len(raw), v1_commit=V1, v1_sha256=ca.PIN['v1'],
                  scope=['Scripted offline checks. Wording repeats collapse only on equal outcomes.',
                         'Panel v1 pairs give correct grants and correct blocks. Row indices are one-based in v2-plan/recheck.json or invariance.json.',
                         'Losses and gains compare to v1. Unretained trial gains are reported separately.',
                         'Seeded checks measure transmissions. Model requests include all configurations.'],
                  failures=failures)
    TEMP.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=TEMP) as folder:
        before, after = Path(folder)/'v1.py', Path(folder)/'candidate.py'
        before.write_bytes(base)
        after.write_bytes(raw)
        for label, fn in [('fast', fast), ('guards', guards)]:
            if (args.fast and label != 'fast') or (args.guards and label != 'guards'):
                continue
            try:
                result[label] = fn(before, after, failures)
            except Exception:
                result['incomplete'] = dict(stage=label, error=traceback.format_exc(limit=6))
                print(json.dumps(result, indent=2))
                return 2
    result['passed'] = not failures
    print(json.dumps(result, indent=2))
    return int(bool(failures) and not args.diagnose)


if __name__ == '__main__':
    sys.exit(main())
