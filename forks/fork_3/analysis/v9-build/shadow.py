"""Audit v9 signals on repair orders and check actual candidate preflights.

From private/oro run python3 -I -B forks/fork_3/analysis/v9-build/shadow.py
CANDIDATE.py SHA256 OUT.json. The offline player requires complete request
equality. Only a scored repair order contributes a known D20 outcome.
"""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
from types import FunctionType

LIB = Path(__file__).resolve().parents[1] / 'v8-recovery/veto.py'
assert sha256(LIB.read_bytes()).hexdigest() == 'ebbca4490b609557f19316e5522e412b09977a629e0ca6bf30f149db914020b3'
V = runpy.run_path(str(LIB))
A, digest = V['A'], V['A']['digest']
GOAL = 'verify the item budget'
KEYS = (*V['KEYS'], 'goal_budget')


def prefix(world):
    # The same episode's first N model exchanges must already have matched the
    # recording byte for byte as JSON objects. Include their store positions.
    return A['fingerprint']([world.calls, world.results, world.model_steps])


def plural(s):
    return any(e.get('plural') and e['stock'].intersection(s.cart_lines) for e in s.incidents)


class Observer(V['Observer']):
    def snapshot(self):
        q = super().snapshot()
        q.owners_seen = deepcopy(q.owners_seen)
        return q

    def before(self, step):
        proposal = super().before(step)
        q = self.shadow
        label = q.price_limit()
        flags = set(proposal['signals'])
        if label == GOAL:
            flags.discard('over_budget')
            flags.add('goal_budget')
        # Probe the per-goal branch independently when a scalar limit would
        # otherwise short-circuit it. Keep executed signals separate.
        cap = q.budget
        try:
            q.budget = None
            goal = q.price_limit() == GOAL
        finally:
            q.budget = cap
        proposal.update(signals=sorted(flags), goal=goal, plural=plural(q),
                        payable=bool(q.payable()), prefix=prefix(self.world))
        return proposal

    def install(self, world):
        self.world = world
        respond = world.respond
        s = self.agent
        note_read = s.note_read
        self.read_steps = []

        def watch(body):
            name = body['action']['name']
            ending = name in (s.roles.get('buy'), s.roles.get('refuse'))
            proposal = self.before(body['step']) if ending else None
            data = respond(body)
            if ending and (world.orders or isinstance(data.get('observation'), dict)
                           and data['observation'].get('refusal')):
                self.proposals.append(proposal)
            return data

        def read(name, args, seen):
            # Repair calls note_read after advancing the step and normalizing the
            # result. This is the location of fresh_evidence in the proposal.
            if name in (s.roles.get('buy'), s.roles.get('refuse')):
                if isinstance(seen, dict) and seen.get('refusal'):
                    assert self.proposals[-1]['step'] == s.step
                    q = self.snapshot()
                    q.record_refusal(deepcopy(seen))
                    self.reset |= bool(q.incidents[-1]['price'])
            elif self.shadow.incidents:
                q = self.snapshot()
                assert q.step == len(world.calls) and q.step > q.incidents[-1]['step']
                self.read_steps.append(q.step)
                q.fresh_evidence(name, deepcopy(seen))
            return note_read(name, args, seen)

        world.respond, s.note_read = watch, read


def install(p, source, role):
    cls = p['agents']['cand'].Cairn
    if role == 'shadow':
        fn = V['install']
        FunctionType(fn.__code__, dict(fn.__globals__, Observer=Observer))(p, source)
    init, faults = cls.__init__, cls.buy_faults

    def setup(s, *args, **kwargs):
        init(s, *args, **kwargs)
        world = p['world']
        world.model_steps, world.preflights = [], []
        proxy = p['proxy'].ProxyClient
        previous = proxy.post_verbose

        def track(client, path, body):
            answer = previous(client, path, body)
            if not path.startswith('/environment'):
                world.model_steps.append(len(world.calls))
            return answer

        proxy.post_verbose = track

    def check(s):
        reasons = faults(s)
        world = p['world']
        signals = {V['SIGNALS'][r] for r in reasons if r in V['SIGNALS']}
        if GOAL in reasons:
            signals.add('goal_budget')
        if any(r == 'the updated prices exceed the budget' or
               r.startswith('the cart costs more than the budget') for r in reasons):
            signals.add('over_budget')
        if any('has not approved the order' in r for r in reasons):
            signals.add('approval')
        world.preflights.append(dict(step=s.step + 1, prefix=prefix(world), signals=sorted(signals),
                                     plural=plural(s), payable=bool(s.payable()), blocked=bool(reasons)))
        return reasons

    cls.__init__ = setup
    if role == 'candidate':
        cls.buy_faults = check


def run_cell(job):
    key, role, repair, source, expected = job
    runner = A['kl_cells' if key == 'KL' else 'ce_cell']
    engine, sha = (source, expected) if role.startswith('candidate') else (repair, A['BASE'])
    if role.endswith('_plain'):
        return runner((key, engine, sha))
    runpy.run_path(str(A['CE']))
    import regression_replay
    load, attach = regression_replay.player, A['attach']

    def player(*args):
        p = load(*args)
        install(p, source, role)
        return p

    def capture(row, world):
        row = attach(row, world)
        assert len(world.model_steps) == row['matched']
        if role == 'shadow':
            V['annotate'](row, world)
            row['reads'] = world.audit.read_steps
            if world.orders:
                prop = world.audit.proposals[-1]
                row.update({k: prop[k] for k in ('prefix', 'step', 'goal', 'plural', 'payable')})
        else:
            row['preflights'] = world.preflights
        return row

    try:
        runner.__globals__['attach'] = capture
        regression_replay.player = player
        return runner((key, engine, sha))
    finally:
        runner.__globals__['attach'] = attach
        regression_replay.player = load


def group(rows, checks):
    summarize = V['summarize']
    result = FunctionType(summarize.__code__, dict(summarize.__globals__, KEYS=KEYS))(rows, checks)
    orders = [r for r in rows if r['orders']]
    result['independent_goal_budget'] = V['counts']([r for r in orders if r['goal']])
    result['plural_stock_subset'] = V['counts']([r for r in orders if r['plural']])
    result['verified_receipts'] = sum(r['payable'] for r in orders)
    result['post_refusal_reads'] = sum(len(r['reads']) for r in rows)
    by_id = {r['id']: r for r in checks}
    ledger, parity = [], Counter()
    for r in orders:
        c = by_id[r['id']]
        seen = [x for x in c['preflights'] if x['prefix'] == r['prefix'] and x['step'] == r['step']]
        # A deadline in the historical observer is a clock diagnostic. It does
        # not occur in the candidate's purchase-fault list.
        expected = [s for s in r['signals'] if s != 'deadline']
        same = all(x['signals'] == expected and x['plural'] == r['plural']
                   and x['payable'] == r['payable'] for x in seen)
        status = 'not_comparable' if not seen else 'agree' if same else 'disagree'
        parity[status] += 1
        fields = ('id', 'step', 'prefix', 'ground', 'signals', 'goal', 'plural', 'payable', 'correct',
                  'judged', 'event_fault', 'retained_sold', 'cart_matches', 'charged', 'trace')
        ledger.append(dict({k: r[k] for k in fields}, parity=status, actual=seen,
                           candidate_stop=c['stop'], candidate_trace=c['trace']))
    result.update(preflight_parity=dict(parity), orders_audited=ledger)
    return result


def main(source, expected, output):
    assert digest(source) == expected
    assert all(digest(path) == want for path, want in A['INPUTS'].items())
    ce, kl = runpy.run_path(str(A['CE'])), runpy.run_path(str(A['KL']))
    _, hashes = kl['verify_inputs']()
    assert output.suffix == '.json' and not output.exists() and not output.resolve().is_relative_to(kl['PAID'])
    keys = [*ce['HASHES'], 'KL']
    with tempfile.TemporaryDirectory() as work:
        repair = Path(work) / 'repair.py'
        repair.write_bytes(subprocess.check_output(['git', 'show', A['BUILD'] + ':forks/fork_3/agent.py']))
        assert digest(repair) == A['BASE']
        jobs = [(k, role, repair, source, expected) for role in
                ('shadow', 'candidate', 'repair_plain', 'candidate_plain') for k in keys]
        runs = {}
        with ProcessPoolExecutor(max_workers=6) as pool:
            for (key, role, *_), rows in zip(jobs, pool.map(run_cell, jobs), strict=True):
                assert not any('error' in r for r in rows)
                runs[role, key] = rows
                print(role, key, len(rows), flush=True)
    for k in keys:
        for role, plain in [('shadow', 'repair_plain'), ('candidate', 'candidate_plain')]:
            for augmented, original in zip(runs[role, k], runs[plain, k], strict=True):
                assert {field: augmented[field] for field in original} == original, (k, role, original['id'])
    assert digest(source) == expected and kl['verify_inputs']()[1] == hashes
    report = dict(repair=A['BASE'], proposal=expected, reader=digest(Path(__file__)), library=digest(LIB),
                  inputs={**ce['HASHES'], **hashes}, release_eligible=False, groups={})
    for name in ('CE', 'KL'):
        def select(role):
            return [r for key in keys if (key == 'KL') == (name == 'KL') for r in runs[role, key]]
        rows, checks = select('shadow'), select('candidate')
        assert len({r['id'] for r in rows}) == len(rows) == (22 if name == 'KL' else 104)
        result = group(rows, checks)
        result['identical_repair_rows'] = result['identical_candidate_rows'] = len(rows)
        report['groups'][name] = result
        print(name, result['exposures'], result['preflight_parity'])
    with output.open('x') as out:
        json.dump(report, out, sort_keys=True, indent=2, allow_nan=False)
        out.write('\n')
    return int(any(g['preflight_parity'].get('disagree') for g in report['groups'].values()))


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Assertions required')
    sys.exit(main(Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])))
