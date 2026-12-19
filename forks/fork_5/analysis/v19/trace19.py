"""Reproduce the v19 call paths offline, keeping downstream controls separate."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build19
import hold19
import joined
import shops
import transfer

WATCH = set(build19.reference('compare')['changed']) | {'CartCheck.note_offer_change'}


def trace(fn, entry):
    plain = fn()
    events = {}

    def watch(frame, event, arg):
        code = frame.f_code
        name = code.co_qualname
        if code.co_filename != '<plan>' or name not in WATCH:
            return None
        if event == 'call':
            stack = []
            parent = frame.f_back
            while parent:
                caller = parent.f_code
                if caller.co_filename == '<plan>' and '<locals>' not in caller.co_qualname:
                    stack.append(caller.co_qualname)
                parent = parent.f_back
            assert ('agent_main' in stack) == (entry == 'agent_main'), (name, stack)
            row = events.setdefault(name, dict(calls=0, lines=set(), callers=set()))
            row['calls'] += 1
            row['callers'].add(stack[0] if stack else entry)
        elif event == 'line':
            events[name]['lines'].add(frame.f_lineno)
        return watch

    before = sys.gettrace()
    try:
        sys.settrace(watch)
        result = fn()
    finally:
        sys.settrace(before)
    assert result == plain and events
    for row in events.values():
        assert row['calls'] and row['lines']
        for key in ('lines', 'callers'):
            row[key] = sorted(row[key])
    return dict(entry=entry, events=events, record=result)


def store(agent, family, label):
    if family == 'hold':
        result = hold19.entry(agent, label)
    else:
        result = shops.w.run(agent, label, factory=shops.Store)
    return {k: result[k] for k in ('actions', 'contacts', 'observations', 'checks', 'terminal',
                                    'outcome', 'end', 'steps', 'requests', 'paid', 'unknown')}


def unexpected_arg(loom, role):
    q = transfer.basket(loom)
    calls = []
    q.env.call = lambda *args: calls.append(args)
    q.act(q.roles[role], {'attach': True})
    assert not calls and q.dispatch_hold == 'unknown terminal arguments'
    return dict(calls=calls, hold=q.dispatch_hold)


def run(code):
    a = build19.ex.load(code)
    records = {}
    for family, label, outcome, terminal in (
            ('shops', 'separate/straight', 'pay', ['pay']),
            ('shops', 'combined/driver', 'pay', ['pay']),
            ('shops', 'combined/new-stock', 'leave', ['leave']),
            ('shops', 'neutral/approve', 'pay', ['pay']),
            ('shops', 'combined/pending', 'open', ['pay']),
            ('shops', 'combined/no-proof', 'open', []),
            ('hold', 'decide/verified', 'pay', ['pay']),
            ('hold', 'decide/view', 'pay', ['pay']),
            ('hold', 'pair/stale', 'leave', ['leave']),
            ('hold', 'pair/late', 'leave', ['leave']),
            ('hold', 'pair/dear', 'leave', ['leave']),
            ('hold', 'pair/held', 'pay', ['pay']),
            ('hold', 'decide/hard', 'leave', ['leave']),
            ('hold', 'decide/service', 'open', [])):
        key = family + '/' + label
        records[key] = trace(lambda: store(a, family, label), 'agent_main')
        row = records[key]['record']
        assert (row['outcome'], row['terminal']) == (outcome, terminal), key
    # Each changed method must be reached before adding any isolated checks.
    reached = set().union(*(row['events'] for row in records.values()))
    assert len(WATCH) == 11 and reached == WATCH, WATCH - reached
    lines = code.splitlines()
    for label, blocked in (('pair/dear', True), ('pair/held', False), ('decide/hard', True)):
        executed = records['hold/' + label]['events']['CartCheck.note_offer_change']['lines']
        assert any(lines[n-1].strip() == 'self.read_block_at = self.cart_at' for n in executed) == blocked

    for lane, case, reason, total in (
            ('mode', 'ready', 'dispatch', 22),
            ('mode', 'stop', 'order cancelled', 22),
            ('pair', 'charged', 'dispatch', 25),
            ('pair', 'fee', 'order duties unresolved', None),
            ('mode', 'unknown', 'order duties unresolved', None),
            ('mode', 'old-credit', 'order duties unresolved', 22),
            ('pair', 'malformed', 'order duties unresolved', None),
            ('pair', 'pending', 'previous order unresolved', 22)):
        key = 'joined/' + lane + '/' + case
        records[key] = trace(lambda: joined.test(a.Loom, lane, case), 'joined.test')
        row = records[key]['record']
        assert row['reads'] == ['basketRead'] and row['pay'] == reason, key
        assert row['sent'] == ([f'The order total is {total} USD-CENTS.'] if total else []), key
    for role in ('buy', 'refuse'):
        records['transfer/extra-arg/' + role] = trace(
            lambda: unexpected_arg(a.Loom, role), 'unexpected_arg')
    return json.loads(json.dumps(records, sort_keys=True, allow_nan=False))


if __name__ == '__main__':
    assert __debug__
    evidence = run(build19.source('agent.py'))
    print(len(evidence), 'cases,', len(WATCH), 'methods reached through agent_main')
