"""D20 exposure on the repair's realized CE and KL orders, with offline recorded replies only.

Run from private/oro with python3 -I -B forks/fork_3/analysis/v8-recovery/veto.py
PROPOSAL.py SHA256 OUTPUT.json. The proposal's evidence methods run on a separate
object at the original store boundary. The original controller takes every action.
This measures which past purchases the checks flag, independent of any new policy.
"""
import argparse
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


ARCHIVE = Path(__file__).with_name('archived.py')
assert sha256(ARCHIVE.read_bytes()).hexdigest() == 'e3afac29ecc5f613bbccc517d518eb0ae7e9d48e7486973e0904bdd6580c0661'
A = runpy.run_path(str(ARCHIVE))
SIGNALS = {
    'a held item sold out': 'identified_stock',
    'verify which held listing sold out': 'ambiguous_stock',
    'verify the changed amount payable': 'unresolved_price',
    'the repeated checkout failed without a verified change': 'repeat',
}
KEYS = (*SIGNALS.values(), 'over_budget', 'approval', 'deadline', 'other')


class Observer:
    """Track only the visible actions, interpreted notices and prices until an order."""

    def __init__(self, base, proposal):
        self.module = proposal
        self.agent = base
        self.shadow = object.__new__(proposal.Cairn)
        self.shadow.incidents = []
        self.shadow.depleted = set()
        self.shadow.examined = set()
        self.proposals = []
        self.reset = False
        self.reapproved = False

    def snapshot(self):
        # None of the base agent's mutable objects may be changed by verification.
        s, q = self.agent, self.shadow
        q.__dict__.update({k: v for k, v in vars(s).items()
                           if k not in ('incidents', 'depleted', 'examined', 'attempt')})
        for field in ('rows', 'full', 'cart_lines', 'cart_view', 'cart_pending', 'cart_short',
                      'brief', 'roles', 'schemas', 'offer_seen', 'items', 'process'):
            if field in vars(q):
                setattr(q, field, deepcopy(getattr(q, field)))
        return q

    def note(self, result):
        q = self.shadow
        if not q.incidents or self.agent.step != q.incidents[-1]['step'] or not result:
            return
        event = q.incidents[-1]
        if result.get('gone') or result.get('sold_out') is True:
            q.stock_warning(event)
        if result.get('price_moved') is True:
            event['price'].update(event['lines'])
            self.reset = True

    def before(self, step):
        q = self.snapshot()
        lines = {i: (q.held_units(i), q.price_of(i)) for i in q.cart_ids()}
        q.attempt = dict(lines=lines, mark=q.repair_mark(), approval=vars(q).get('approved_sig'))
        risks = q.checkout_risks()
        signals = {SIGNALS.get(risk, 'other') for risk in risks}
        if q.incidents and self.module._v16_budget_reason(q):
            signals.add('over_budget')
        changed = q.incidents and q.budget != self.proposals[0]['cap']
        if q.approval_due() and ((self.reset or changed) and not self.reapproved
                                  or vars(q).get('approved_sig') != self.module._cart_sig(q)):
            signals.add('approval')
        if q.left() <= 0 or self.module.TASK_SECONDS - self.agent.clock() <= .5:
            signals.add('deadline')
        return dict(step=step, lines=lines, cap=q.budget, approval_due=q.approval_due(),
                    signals=sorted(signals), risks=risks)

    def install(self, world):
        respond = world.respond
        s = self.agent

        def watch(body):
            name = body['action']['name']
            ending = name in (s.roles.get('buy'), s.roles.get('refuse'))
            proposal = self.before(body['step']) if ending else None
            data = respond(body)
            obs = data.get('observation')
            if ending and isinstance(obs, dict) and obs.get('refusal'):
                self.proposals.append(proposal)
                q = self.shadow
                q.step = data['step']
                q.record_refusal(obs)
                self.reset = self.reset or bool(q.incidents[-1]['price'])
            elif world.orders:
                assert proposal and world.orders[-1]['step'] == proposal['step']
                self.proposals.append(proposal)
            elif self.shadow.incidents and not ending:
                self.snapshot().fresh_evidence(name, deepcopy(obs))
            return data

        world.respond = watch


def install(p, source):
    stub = p['stub']
    stub.AGENT = source
    proposal, _ = stub.load()
    cls = p['agents']['cand'].Cairn
    init, ask, gate = cls.__init__, cls.ask_json, cls.gate

    def setup(s, *args, **kwargs):
        init(s, *args, **kwargs)
        world = p['world']
        world.audit = Observer(s, proposal)
        world.audit.install(world)

    def note(s, prompt, *args, **kwargs):
        result = ask(s, prompt, *args, **kwargs)
        if 'THE NOTE:' in prompt:
            p['world'].audit.note(result)
        return result

    def approval(s, stage):
        before = len(p['world'].messages)
        result = gate(s, stage)
        if stage == 'order' and result[0] and len(p['world'].messages) > before and p['world'].audit.proposals:
            p['world'].audit.reapproved = True
        return result

    cls.__init__, cls.ask_json, cls.gate = setup, note, approval


def annotate(row, world):
    """Use hidden event facts only after the episode for independent grading."""
    audit = world.audit
    ev = world.checkout_event or {}
    row.update(signals=[], judged=False, event_fault=False, retained_sold=False)
    if not world.orders:
        return
    order = world.orders[-1]
    sent = audit.proposals[-1]
    assert sent['step'] == order['step']
    actual = {line['id']: line['how_many'] for line in order['lines']}
    row.update(signals=sent['signals'], approval_due=sent['approval_due'], order_attempts=len(audit.proposals),
               visible_count=len(sent['lines']), charged=order.get('charged'),
               cart_matches=actual == {i: n for i, (n, _) in sent['lines'].items()},
               retained_sold=ev.get('ground') == 'stock' and ev['line'] in actual)
    if ev:
        assert audit.proposals[0]['step'] == ev['step'] and len(audit.proposals) == 2
        row['refused_count'] = len(audit.proposals[0]['lines'])
        row['retained'] = len(set(actual) & audit.proposals[0]['lines'].keys())
    if row['stop']:
        return
    if hasattr(world, 'parts'):
        verdict = world.basket_verdict()
        row['judged'] = not verdict['unjudged']
        row['event_fault'] = bool(verdict.get('checkout_event_fault')
                                  or any(p.get('checkout_event') for p in verdict['parts']))
    else:
        import r20_replica_world as rw
        verdict = rw.judge(world)
        row['judged'] = bool(verdict.judged)
        row['event_fault'] = verdict.basis == 'checkout_event'
    assert not row['event_fault'] or not row['correct']


def job(spec):
    key, repair, proposal, compare = spec
    runner = A['kl_cells' if key == 'KL' else 'ce_cell']
    native = runner((key, None, None))
    import regression_replay
    load = regression_replay.player
    attach = A['attach']

    def player(*args):
        p = load(*args)
        install(p, proposal)
        return p

    def capture(row, world):
        row = attach(row, world)
        annotate(row, world)
        return row

    try:
        regression_replay.player = player
        runner.__globals__['attach'] = capture
        rows = runner((key, repair, A['BASE']))
    finally:
        regression_replay.player = load
        runner.__globals__['attach'] = attach
    assert all('error' not in row for row in rows)
    candidate = runner((key, proposal, A['digest'](proposal))) if compare else []
    return native, rows, candidate


def counts(rows):
    known = [r for r in rows if r['judged']]
    fails = sum(not r['correct'] for r in known)
    return dict(episodes=len(rows), tasks=len({r['id'].split('/')[-1] for r in rows}),
                fail=fails, pass_count=len(known) - fails, unknown=len(rows) - len(known),
                event_fault=sum(r['event_fault'] for r in known),
                retained_sold=sum(r['retained_sold'] for r in known),
                failure_majority=2 * fails > len(known))


def summarize(rows, candidates):
    orders = [r for r in rows if r['orders']]
    exposed = [r for r in orders if r['signals']]
    signals = {}
    for key in KEYS:
        hit = [r for r in exposed if key in r['signals']]
        signals[key] = dict(**counts(hit), isolated=counts([r for r in hit if len(r['signals']) == 1]))
    changes = Counter()
    pairs = {r['id']: r for r in candidates}
    for r in exposed:
        if pairs:
            c = pairs[r['id']]
            if c['stop'] or r['stop'] or not r['judged']:
                changes['unscored'] += 1
            else:
                changes['same_trace' if c['trace'] == r['trace'] else 'different_trace'] += 1
                changes['candidate_pass' if c['correct'] else 'candidate_fail'] += 1
    return dict(episodes=len(rows), unmatched=[r['id'] for r in rows if r['stop']],
                orders=counts(orders), exposures=counts(exposed), signals=signals,
                overlapping=sum(len(r['signals']) > 1 for r in exposed),
                observed_grounds=dict(Counter(r['ground'] or 'ordinary' for r in orders)),
                approval_due=sum(r['approval_due'] for r in orders),
                cart_disagreements=sum(not r['cart_matches'] for r in orders),
                paired_exposed=dict(changes))


def main(args):
    assert not args.output.exists() and args.output.suffix == '.json'
    assert A['digest'](args.proposal) == args.sha256
    for path, want in A['INPUTS'].items():
        assert A['digest'](path) == want
    ce, kl = runpy.run_path(str(A['CE'])), runpy.run_path(str(A['KL']))
    _, hashes = kl['verify_inputs']()
    assert not args.output.resolve().is_relative_to(kl['PAID'])
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp) / 'repair.py'
        base.write_bytes(subprocess.check_output(['git', 'show', A['BUILD'] + ':forks/fork_3/agent.py']))
        assert A['digest'](base) == A['BASE']
        runs = {k: {} for k in ('native', 'repair', 'candidate')}
        cases = [*ce['HASHES'], 'KL']
        with ProcessPoolExecutor(max_workers=4) as pool:
            jobs = [(k, base, args.proposal, args.compare) for k in cases]
            for key, result in zip(cases, pool.map(job, jobs), strict=True):
                for role, rows in zip(runs, result, strict=True):
                    runs[role][key] = rows
    A['validate'](runs, ce, kl)
    assert A['digest'](args.proposal) == args.sha256 and kl['verify_inputs']()[1] == hashes
    report = dict(repair=A['BASE'], proposal=args.sha256, reader=A['digest'](Path(__file__)),
                  archive=A['digest'](ARCHIVE), inputs={**ce['HASHES'], **hashes},
                  compared=args.compare, release_eligible=False, groups={}, flagged=[])
    for group in ('CE', 'KL'):
        def get(role):
            return [r for key, cell in runs[role].items() if (key == 'KL') == (group == 'KL') for r in cell]
        rows, candidates = get('repair'), get('candidate')
        assert len({r['id'] for r in rows}) == len(rows) == (22 if group == 'KL' else 104)
        report['groups'][group] = summarize(rows, candidates)
        for row in rows:
            if row['signals']:
                fields = ('id', 'signals', 'ground', 'correct', 'judged', 'event_fault', 'retained_sold',
                          'refused_count', 'retained', 'charged')
                report['flagged'].append({k: row.get(k) for k in fields})
        print(group, report['groups'][group]['exposures'])
    with args.output.open('x') as out:
        json.dump(report, out, sort_keys=True, indent=2, allow_nan=False)
        out.write('\n')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('proposal', type=Path)
    parser.add_argument('sha256')
    parser.add_argument('output', type=Path)
    parser.add_argument('--compare', action='store_true')
    main(parser.parse_args())
