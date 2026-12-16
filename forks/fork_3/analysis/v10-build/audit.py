"""Offline observations at each checkout. See audit.md for scope and interpretation."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
from types import FunctionType

LIB = Path('forks/fork_3/analysis') / 'v8-recovery/veto.py'
assert sha256(LIB.read_bytes()).hexdigest() == 'ebbca4490b609557f19316e5522e412b09977a629e0ca6bf30f149db914020b3'
V = runpy.run_path(str(LIB))
A = V['A']
digest, fp = A['digest'], A['fingerprint']
REPAIR = A['FORK'] / 'agent.py'
LABELS = {
    **V['SIGNALS'],
    'verify the item budget': 'goal_budget',
    'the updated prices exceed the budget': 'over_budget',
    'verify the current cart charges': 'unverified_receipt',
    'verify the quantities': 'quantity',
    'verify the listed price': 'unverified_listing_price',
}
KEYS = tuple(dict.fromkeys((*V['KEYS'], *LABELS.values(), 'pending_write', 'procedure', 'operation')))
SUMMARY = FunctionType(V['summarize'].__code__, dict(V['summarize'].__globals__, KEYS=KEYS))


def classify(reason):
    if 'has not approved the order' in reason:
        return 'approval'
    if reason.startswith('the cart costs more than the budget'):
        return 'over_budget'
    if reason.startswith('the store did not confirm an earlier cart change'):
        return 'pending_write'
    return LABELS.get(reason, 'other')


def effect(name, args):
    # Public CE / KL tool contracts, independent of the model's assigned roles.
    if name in ('submit_purchase', 'order_item'):
        return 'buy'
    if name in ('decline', 'pass_request'):
        return 'refuse'
    if name == 'ConcludeTask':
        return {'commit': 'buy', 'no_order': 'refuse'}.get(args.get('KindType'), 'unknown')


def limits(m, q, prices):
    # Keep every comparator even if the purchase check returned on an earlier one.
    raw = list(m._terms(q, q.request))
    edits = vars(q).get('amendments', {})
    active = {**dict(raw), **edits}
    if m._v22_number(q.budget):
        key = (0, q.brief.get('budget_scope') == 'each')
        if key not in active or active[key][0] is not None and q.budget < active[key][0]:
            active[key] = (q.budget, False)
    result = []
    for (n, each), (cap, strict) in active.items():
        ids = [i for i in prices if n == 0 or n > 0 and m._v22_owner(q, i) == n]
        amount = None
        if ids and not (n or each):
            amount = q.total_only()
            if amount is None and None not in prices.values():
                amount = sum(prices[i] * q.cart_lines[i] for i in ids) + q.fees()
        elif ids and q.total_only() is None and all(prices[i] is not None for i in ids):
            amount = max(prices[i] for i in ids) if each else sum(prices[i] * q.cart_lines[i] for i in ids)
        result.append(dict(goal=n, per_unit=each, limit=cap, comparator='<' if strict else '<=',
                           lines=sorted(ids), amount=amount, exceeded=None if None in (amount, cap)
                           else amount >= cap - 1e-9 if strict else amount > cap + 1e-9))
    return dict(raw=raw, revisions=sorted(edits.items()), active=result,
                scalar=q.budget, scope=q.brief.get('budget_scope'), unit=q.brief.get('budget_unit'))


def snapshot(m, q, args):
    # q is detached even on the actual candidate. A check can settle pending
    # cart edits or expire old consent, so never call it on the active engine.
    q.proposed_order = deepcopy(args)
    signed = vars(q).get('approved_sig')
    pending = sorted(vars(q).get('cart_pending') or {})
    faults = q.buy_faults()
    prices = {i: q.price_of(i) for i, n in q.cart_lines.items() if n}
    due, _ = q.order_figures()
    terms = q.terms(args)
    invoice = q.receipt()
    risks = sorted({classify(r) for r in faults})
    steps = q.left()
    deadline = steps <= 0 or m.TASK_SECONDS - q.clock() <= .5
    offer = vars(q).get('offer_proof')
    evidence = []
    for event in q.incidents:
        evidence.append(dict(step=event['step'], notice=event['notice'],
                             stock=sorted(event['stock']), plural=bool(event.get('plural')),
                             price=sorted(event['price']), quotes=event.get('quotes', {}),
                             moved=bool(event.get('moved'))))
    return dict(cart_at=q.cart_at, lines=dict(q.cart_lines), prices=prices, pending=pending,
                receipt=deepcopy(q.invoice), payable=bool(invoice), due=due, fees=q.fees(),
                caps=limits(m, q, prices), budget_reason=q.price_limit(),
                approval_due=q.approval_due(), signed=fp(signed) if signed else None,
                matches=bool(signed and signed == terms), offer=fp(offer) if offer else None,
                proposal=fp(terms), procedure_due=q.gate_due('order'),
                depleted=sorted(q.depleted), evidence=evidence, faults=faults, signals=risks,
                blocked=bool(faults), deadline=deadline, steps_left=steps, messages_left=q.msg_limit - q.msg_used)


class Audit:
    def __init__(self, base, m, repair):
        self.base, self.m, self.repair = base, m, repair
        self.q = m.Cairn({'environment': {'binding': deepcopy(base.binding), 'policy_view': deepcopy(base.view)}})
        self.states, self.events, self.reads, self.messages = {}, [], [], []
        self.pending, self.stage, self.route = [], None, []
        self.requested = {}
        self.rejections = 0
        self.prefix = fp([base.binding, base.view])
        self.transmissions = {}
        self.body = None

    def sync(self):
        # The repair supplies only visible controller state. Keep policy-specific
        # evidence, signatures and revisions on the separate candidate object.
        q = self.q
        skip = {'km_engine_obj', 'dialogue', 'local', 'store_lock', 'model_lock', 'pace_lock'}
        if self.repair:
            skip.update(('approved_sig', 'offer_proof', 'attempt', 'invoice', 'incidents', 'depleted', 'examined'))
            if (0, False) in vars(q).get('amendments', {}):
                skip.add('budget')
        vars(q).update(deepcopy({k: v for k, v in vars(self.base).items() if k not in skip}))
        return q

    def state(self, args):
        value = snapshot(self.m, deepcopy(self.sync()), args)
        key = fp(value)
        self.states[key] = value
        return key

    def event(self, kind, name, args, intent=None):
        decoded = effect(name, args)
        if not decoded and kind != 'check':
            return
        q = self.sync()
        action = dict(name=name, args=deepcopy(args))
        rec = dict(kind=kind, step=q.step + 1, prefix=self.prefix, action=action,
                   intent=intent, decoded=decoded, candidate_effect=q.ending(name, deepcopy(args)),
                   phase='retry' if self.rejections else 'initial')
        if decoded == 'buy' or kind == 'check':
            rec['state'] = self.state(args)
        self.events.append(rec)
        return rec

    def before(self, body):
        action = body['action']
        name, args = action['name'], action['args']
        key = fp(body)
        repeated = key in self.transmissions
        self.transmissions[key] = self.transmissions.get(key, 0) + 1
        intent = self.route[-1]['intent'] if self.route else None
        rec = self.event('wire', name, args, intent) if effect(name, args) else None
        if rec:
            rec.update(origin=self.route[-1]['origin'] if self.route else 'unknown',
                       binding=fp({k: v for k, v in body.items() if k not in ('step', 'action')}),
                       step=body['step'], repeated=repeated)
            if self.route:
                self.route[-1]['sent'] = True
            if rec['decoded'] == 'buy' and self.repair and not repeated:
                q = self.q
                lines = {i: (q.held_units(i), q.price_of(i)) for i in q.cart_ids()}
                q.attempt = dict(lines=lines, mark=q.repair_mark(), approval=vars(q).get('approved_sig'))
        if name in ('contact_customer', 'MessageUser', 'ask_buyer'):
            q = self.sync()
            terms = q.terms(vars(q).get('proposed_order', {})) if self.stage == 'order' else None
            self.messages.append(dict(step=body['step'], stage=self.stage, question=fp(action),
                                      terms=fp(terms) if terms else None))
        self.body = rec
        return rec

    def after(self, body, data, rec):
        if self.messages and self.messages[-1]['step'] == body['step']:
            self.messages[-1]['reply'] = fp(data)
        if not rec:
            return
        data = data or {}
        obs = data.get('observation')
        while isinstance(obs, dict) and len(obs) == 1 and isinstance(next(iter(obs.values())), dict):
            obs = next(iter(obs.values()))
        refusal = isinstance(obs, dict) and (obs.get('refusal') or obs.get('status') == 'refused')
        replay = data.get('replayed') is True
        rec.update(replayed=replay, response=fp(data))
        if replay:
            assert rec['repeated']
            rec['outcome'] = 'replay'
        elif refusal:
            rec['outcome'] = 'refused'
            if rec['decoded'] == 'buy':
                self.rejections += 1
                if self.repair:
                    q = self.q
                    q.step = data['step']
                    q.record_refusal(deepcopy(obs))
        elif isinstance(obs, dict) and (obs.get('error') or obs.get('issue')):
            rec['outcome'] = 'rejected'
            if rec['decoded'] == 'buy':
                self.rejections += 1
        else:
            rec['outcome'] = 'unresolved'

    def read(self, name, seen):
        s = self.base
        cart = name in (s.roles.get('cart'), s.roles.get('cart_view'))
        if not (cart or self.rejections):
            return
        q = self.sync()
        if self.repair and not (self.body and self.body['replayed']):
            q.fresh_evidence(name, deepcopy(seen))
        self.reads.append(dict(step=s.step, cart=cart, after_refusal=bool(self.rejections),
                               tool=name, observation=fp(seen), invoice=fp(q.invoice) if q.invoice else None))

    def revision(self, words, source=...):
        if not self.repair:
            return
        q = self.sync()
        edits = self.m._update_limits(q, words)
        if not edits and source is not ... and self.base.budget != source:
            q.budget = self.base.budget
            vars(q).setdefault('amendments', {})[0, False] = (q.budget, False)

    def note(self, result):
        q = self.q
        if not self.repair or not q.incidents or self.base.step != q.incidents[-1]['step'] or not result:
            return
        e = q.incidents[-1]
        if result.get('gone') or result.get('sold_out') is True:
            q.stock_warning(e)
        if result.get('price_moved') is True:
            e['price'].update(e['lines'])


def install(p, source, role):
    cls = p['agents']['cand'].Cairn
    init = cls.__init__
    observed = not role.endswith('_plain')
    if observed:
        stub = p['stub']
        stub.AGENT = source
        m, _ = stub.load()
    play = p['play']

    def enter(label, recording, w, task):
        p['requests'] = recording
        return play(label, recording, w, task)

    p['play'] = enter

    def setup(s, *args, **kwargs):
        init(s, *args, **kwargs)
        world = p['world']
        world.io = []
        matched = 0
        if observed:
            m.time = p['agents']['cand'].time
            world.audit = a = Audit(s, m, role == 'repair')
        proxy = p['proxy'].ProxyClient
        previous = proxy.post_verbose

        def track(client, path, body):
            nonlocal matched
            env = path.startswith('/environment')
            key = fp([path, body])
            if not env and matched < len(p['requests']):
                expected = p['requests'][matched]['request']
                if body == expected:
                    assert fp(body) == fp(expected), 'model request differs in JSON types'
            rec = a.before(body) if observed and env else None
            try:
                reply = previous(client, path, body)
            except p['Stop']:
                world.io.append(['mismatch', key])
                raise
            if not env:
                matched += 1
            mark = ['store' if env else 'model', key, fp([reply.data, reply.error])]
            world.io.append(mark)
            if observed:
                if env:
                    a.after(body, reply.data, rec)
                a.prefix = fp([a.prefix, mark])
            return reply

        proxy.post_verbose = track

    cls.__init__ = setup
    if not observed:
        return

    read, ask, gate, faults = cls.note_read, cls.ask_json, cls.gate, cls.buy_faults
    calls = cls.run_calls

    def watch_read(s, name, args, seen):
        p['world'].audit.read(name, seen)
        return read(s, name, args, seen)

    def watch_ask(s, prompt, *args, **kwargs):
        result = ask(s, prompt, *args, **kwargs)
        if 'THE NOTE:' in prompt:
            p['world'].audit.note(result)
        return result

    def watch_gate(s, stage):
        a = p['world'].audit
        prior, a.stage = a.stage, stage
        try:
            result = gate(s, stage)
            if stage == 'order':
                a.events.append(dict(kind='gate', step=s.step + 1, prefix=a.prefix, passed=result[0]))
            return result
        finally:
            a.stage = prior

    def check(s):
        a = p['world'].audit
        active = a.route[-1]['action'] if a.route else a.pending[-1]['action'] if a.pending else {}
        name = active.get('name', s.roles.get('buy'))
        args = active.get('args', vars(s).get('proposed_order', {}))
        intent = a.route[-1]['intent'] if a.route else a.pending[-1]['intent'] if a.pending else 'buy'
        rec = a.event('check', name, args, intent)
        reasons = faults(s)
        rec.update(actual=list(reasons), blocked=bool(reasons))
        return reasons

    def model(s, proposals):
        a = p['world'].audit
        prior, a.pending = a.pending, []
        for call in proposals:
            fn = call.get('function') or {}
            name, raw = fn.get('name'), fn.get('arguments')
            if name in ('submit_purchase', 'order_item', 'decline', 'pass_request', 'ConcludeTask'):
                args = raw if isinstance(raw, dict) else m._json_obj(raw or '') or {}
                rec = a.event('model', name, args, effect(name, args))
                rec.update(raw=fp(raw), sent=False)
                a.pending.append(rec)
        try:
            return calls(s, proposals)
        finally:
            a.pending = prior

    ending_args = getattr(cls, 'ending_args', None)
    if ending_args:
        def request(s, role):
            args = ending_args(s, role)
            if role in ('buy', 'refuse'):
                p['world'].audit.requested[fp([s.roles.get(role), args])] = role
            return args
        cls.ending_args = request

    def dispatch(act, controller):
        def watch(s, name, args):
            a = p['world'].audit
            if not effect(name, args):
                return act(s, name, args)
            # A review may place a separately evaluated order inside the call
            # that rejected a model decline. The decline itself was suppressed.
            origin = sys._getframe(1).f_code.co_name
            pending = next((r for r in a.pending if origin == 'run_calls' and r['action']['name'] == name), None)
            intent = 'buy' if origin == 'place_lines' else (
                pending['intent'] if pending else a.requested.get(fp([name, args])))
            if not intent and controller == 'Cairn':
                owner = object.__new__(type(s))
                vars(owner).update(deepcopy({k: v for k, v in vars(s).items() if k not in
                                              ('local', 'store_lock', 'model_lock', 'pace_lock', 'km_engine_obj')}))
                intent = 'buy' if owner.is_buy(name, args) else 'refuse' if owner.is_refuse(name, args) else None
            rec = a.event('act', name, args, intent)
            rec.update(controller=controller, origin=origin, sent=False)
            a.route.append(rec)
            try:
                return act(s, name, args)
            finally:
                a.route.pop()
                if pending and rec['sent']:
                    pending['sent'] = True
        return watch

    def shopper(send):
        def watch(s, *args, **kwargs):
            result = send(s, *args, **kwargs)
            for _, _, words in result:
                p['world'].audit.revision(words)
            return result
        return watch

    def note(take):
        def watch(s, lines):
            before = s.budget
            result = take(s, lines)
            p['world'].audit.revision(' '.join(lines), before)
            return result
        return watch

    def heard(take):
        def watch(s, *args, **kwargs):
            before = s.budget
            result = take(s, *args, **kwargs)
            if before != s.budget:
                p['world'].audit.revision('', before)
            return result
        return watch

    cls.note_read, cls.ask_json, cls.gate, cls.buy_faults = watch_read, watch_ask, watch_gate, check
    cls.run_calls, cls.act = model, dispatch(cls.act, 'Cairn')
    km = p['agents']['cand'].KmAsk
    km.act_now = dispatch(km.act_now, 'KmAsk')
    for controller in (cls, km):
        controller.send = shopper(controller.send)
        controller.take_note = note(controller.take_note)
        controller.take_heard = heard(controller.take_heard)


def annotate(row, world):
    # Only now use independent outcomes. No judged fact reaches the player.
    a = world.audit
    row.update(states=a.states, events=a.events, reads=a.reads, messages=a.messages,
               judged=False, event_fault=False, retained_sold=False, signals=[])
    wire = [e for e in a.events if e['kind'] == 'wire' and not e['replayed']]
    canonical = [e['name'] for e in world.canonical_calls if e['name'] in ('submit_purchase', 'decline')]
    assert canonical == ['submit_purchase' if e['decoded'] == 'buy' else 'decline' for e in wire], row['id']
    assert len(world.orders) + len(world.declines) <= 1
    for end, records in (('accepted', world.orders), ('declined', world.declines)):
        for record in records:
            rec, = [e for e in wire if e['step'] == record['step']]
            assert rec['outcome'] == 'unresolved'
            rec['outcome'] = end
    if not world.orders:
        return
    order, = world.orders
    rec, = [e for e in wire if e['outcome'] == 'accepted']
    assert rec['decoded'] == 'buy'
    seen = a.states[rec['state']]
    actual = {line['id']: line['how_many'] for line in order['lines']}
    ev = world.checkout_event or {}
    signals = set(seen['signals'])
    if seen['procedure_due']:
        signals.add('procedure')
    if rec['candidate_effect'] != 'buy' or rec['intent'] != 'buy':
        signals.add('operation')
    if seen['deadline']:
        signals.add('deadline')
    row.update(accepted=rec, signals=sorted(signals), approval_due=seen['approval_due'],
               charged=order.get('charged'), accepted_lines=order['lines'], cart_matches=actual == seen['lines'],
               retained_sold=ev.get('ground') == 'stock' and ev['line'] in actual)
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


def run_cell(job):
    key, role, source, expected = job
    runner = A['kl_cells' if key == 'KL' else 'ce_cell']
    engine, sha = (source, expected) if role.startswith('candidate') else (REPAIR, A['BASE'])
    runpy.run_path(str(A['CE']))
    import regression_replay
    load, attach = regression_replay.player, A['attach']

    def player(*args):
        p = load(*args)
        install(p, source, role)
        return p

    def capture(row, world):
        row = attach(row, world)
        row['io'] = world.io
        assert sum(mark[0] == 'model' for mark in world.io) == row['matched']
        if not role.endswith('_plain'):
            annotate(row, world)
        return row

    try:
        runner.__globals__['attach'] = capture
        regression_replay.player = player
        return runner((key, engine, sha))
    finally:
        runner.__globals__['attach'] = attach
        regression_replay.player = load


def traffic(rows):
    wire, checks, proposals = [], [], []
    for r in rows:
        for e in r['events']:
            if e['kind'] == 'wire':
                wire.append(e)
            if e['kind'] == 'check':
                checks.append((e, r['states'][e['state']]))
            if e['kind'] in ('act', 'model'):
                proposals.append(e)
    purchases = [e for e in wire if e['decoded'] == 'buy']
    amounts = Counter()
    for r in rows:
        if r['orders']:
            due = r['states'][r['accepted']['state']]['due']
            amounts['unavailable' if due is None else 'agree' if r['charged'] == due else 'differ'] += 1
    return dict(accepted_amounts=dict(amounts),
        actions=sum(len(r['actions']) for r in rows), requests=sum(r['matched'] for r in rows),
        terminal_calls=len(wire), purchase_transmissions=len(purchases),
        origins=dict(Counter(e['origin'] for e in purchases)),
        dedicated=sum(e['action']['name'] != 'ConcludeTask' for e in purchases),
        shared=sum(e['action']['name'] == 'ConcludeTask' for e in purchases),
        declined=sum(e['outcome'] == 'declined' for e in wire),
        intent_mismatch=sum(e['intent'] != e['decoded'] for e in wire),
        repeat_envelopes=sum(e['repeated'] for e in wire), replayed=sum(e['replayed'] for e in wire),
        unresolved=sum(e['outcome'] == 'unresolved' for e in wire),
        attempts={phase: dict(Counter(e['outcome'] for e in purchases
                                       if e['phase'] == phase and not e['replayed']))
                  for phase in ('initial', 'retry')},
        suppressed=dict(Counter(e['kind'] + '_' + e['decoded'] for e in proposals if not e['sent'])),
        preflights=len(checks), blocked=sum(e['blocked'] for e, _ in checks),
        approval_due=sum(s['approval_due'] for _, s in checks),
        checks_differ_from_proposal=sum(e['actual'] != s['faults'] for e, s in checks),
        observations=dict(Counter('after_refusal' if e['after_refusal'] else 'cart_before_incident'
                                  for r in rows for e in r['reads'])),
        shopper_exchanges=sum(len(r['messages']) for r in rows),
        approval_stage_exchanges=sum(e['stage'] == 'order' for r in rows for e in r['messages']),
        stops=sum(bool(r['stop']) for r in rows),
        missing_ending=sum(not r['orders'] and not r['declines'] for r in rows))


def chronology(r):
    fields = ('matched', 'stop', 'trace', 'events', 'messages', 'reads', 'accepted_lines', 'charged')
    return {**{k: r[k] for k in fields if k in r}, 'exchange_digest': fp(r['io'])}


def compare(r, c):
    diffs = []
    # Preflights can be repeated before a single dispatch. Verify every
    # matching call and count the repair purchase only once in the denominator.
    for e in r['events']:
        if e['kind'] != 'wire' or e['decoded'] != 'buy' or e['replayed']:
            continue
        state = r['states'][e['state']]
        actual = [t for t in c['events'] if t['kind'] == 'check'
                  and e['prefix'] == t['prefix'] and e['step'] == t['step']]
        fields = set()
        for t in actual:
            other = c['states'][t['state']]
            fields.update(k for k in state if fp(state[k]) != fp(other[k]))
            fields.update(k for k in ('action', 'intent', 'decoded', 'candidate_effect', 'phase') if fp(e[k]) != fp(t[k]))
            if state['faults'] != t['actual'] or state['blocked'] != t['blocked']:
                fields.add('actual')
        status = 'not_comparable' if not actual else 'disagree' if fields else 'agree'
        diffs.append(dict(step=e['step'], phase=e['phase'], accepted=e['outcome'] == 'accepted',
                          prefix=e['prefix'], parity=status, matching_checks=len(actual), differences=sorted(fields)))
    return diffs


def group(rows, checks):
    result = SUMMARY(rows, checks)
    result['traffic'] = dict(repair=traffic(rows), candidate=traffic(checks))
    result['identical_repair_rows'] = result['identical_candidate_rows'] = len(rows)
    orders = [r for r in rows if r['orders']]
    result['unpriced_or_changed'] = V['counts']([
        r for r in orders if r['states'][r['accepted']['state']]['due'] != r['charged']])
    result['verified_receipts'] = sum(r['states'][r['accepted']['state']]['payable'] for r in orders)
    result['post_refusal_reads'] = result['traffic']['repair']['observations'].get('after_refusal', 0)
    result['independent_goal_budget'] = V['counts']([
        r for r in orders if any(t['goal'] > 0 and t['exceeded']
                                for t in r['states'][r['accepted']['state']]['caps']['active'])])
    result['plural_stock_subset'] = V['counts']([
        r for r in orders if any(e['plural'] and set(e['stock']).intersection(i['id'] for i in r['accepted_lines'])
                                for e in r['states'][r['accepted']['state']]['evidence'])])
    for key in KEYS:
        result['signals'][key]['overlap'] = V['counts']([
            r for r in orders if key in r['signals'] and len(r['signals']) > 1])
    result['overlap_sets'] = dict(Counter('+'.join(r['signals']) for r in orders if len(r['signals']) > 1))
    records, accepted, places, states = [], [], [], {}
    attempts = Counter()
    for r, c in zip(rows, checks, strict=True):
        assert r['id'] == c['id']
        for item in (r, c):
            states.update(item['states'])
        pairs = compare(r, c)
        places.extend(dict(id=r['id'], **p) for p in pairs)
        for e in r['events']:
            if e['kind'] == 'wire' and e['decoded'] == 'buy' and not e['replayed']:
                signals = r['states'][e['state']]['signals']
                attempts[e['phase'], e['outcome'], tuple(signals)] += 1
        fields = ('id', 'trace', 'ground', 'signals', 'correct', 'judged', 'event_fault', 'retained_sold',
                  'charged', 'cart_matches')
        if r['orders']:
            hit, = [p for p in pairs if p['accepted']]
            accepted.append(dict({k: r[k] for k in fields}, parity=hit['parity'], step=hit['step'],
                                 state=r['accepted']['state'], prefix=hit['prefix'], candidate_stop=c['stop']))
        left, right = r['io'], c['io']
        ix = next((i for i, (x, y) in enumerate(zip(left, right)) if x != y), min(len(left), len(right)))
        first = None if left == right else dict(exchange=ix + 1, repair=left[ix:ix+1], candidate=right[ix:ix+1])
        records.append(dict(id=r['id'], first_io_divergence=first, comparisons=pairs,
                            repair=chronology(r), candidate=chronology(c)))
    assert len(accepted) == len(orders)
    result.update(preflight_parity=dict(Counter(e['parity'] for e in accepted)),
                  by_phase={p: dict(Counter(e['parity'] for e in places if e['phase'] == p))
                            for p in ('initial', 'retry')},
                  first_disagreement=next((e for e in places if e['parity'] == 'disagree'), None),
                  repair_attempts=[dict(phase=p, outcome=o, signals=s, calls=n)
                                   for (p, o, s), n in sorted(attempts.items())],
                  orders_audited=accepted, episodes_audited=records, states=states)
    return result


def main(source, expected, output):
    assert digest(source) == expected and source.stat().st_size < 900000
    assert digest(REPAIR) == A['BASE'] and all(digest(k) == v for k, v in A['INPUTS'].items())
    ce, kl = runpy.run_path(str(A['CE'])), runpy.run_path(str(A['KL']))
    _, hashes = kl['verify_inputs']()
    assert output.suffix == '.json' and not output.exists() and not output.resolve().is_relative_to(kl['PAID'])
    keys = [*ce['HASHES'], 'KL']
    jobs = [(k, role, source, expected) for role in
            ('repair', 'candidate', 'repair_plain', 'candidate_plain') for k in keys]
    runs = {}
    with ProcessPoolExecutor(max_workers=5) as pool:
        for (key, role, *_), rows in zip(jobs, pool.map(run_cell, jobs), strict=True):
            for r in rows:
                assert 'error' not in r, (key, role, r.get('error'))
            runs[role, key] = rows
            print(role, key, len(rows), flush=True)
    for k in keys:
        for role in ('repair', 'candidate'):
            for augmented, original in zip(runs[role, k], runs[role + '_plain', k], strict=True):
                assert fp({field: augmented[field] for field in original}) == fp(original), (k, role, original['id'])
    assert digest(source) == expected and digest(REPAIR) == A['BASE'] and kl['verify_inputs']()[1] == hashes
    report = dict(repair=A['BASE'], proposal=expected, reader=digest(Path(__file__)), library=digest(LIB),
                  inputs={**ce['HASHES'], **hashes}, release_eligible=False, groups={})
    for name in ('CE', 'KL'):
        def select(role):
            return [r for key in keys if (key == 'KL') == (name == 'KL') for r in runs[role, key]]
        rows, checks = select('repair'), select('candidate')
        assert len({r['id'] for r in rows}) == len(rows) == (22 if name == 'KL' else 104)
        result = group(rows, checks)
        assert result['orders']['episodes'] == (22 if name == 'KL' else 87)
        assert A['summary'](rows)['correct'] == (11 if name == 'KL' else 50)
        report['groups'][name] = result
        print(name, result['exposures'], result['by_phase'], result['first_disagreement'])
    output.parent.mkdir(exist_ok=True, parents=True)
    with output.open('x') as out:
        json.dump(report, out, sort_keys=True, separators=(',', ':'), allow_nan=False)
        out.write('\n')
    return int(any(g['first_disagreement'] or g['traffic']['candidate']['checks_differ_from_proposal']
                   for g in report['groups'].values()))


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Assertions required')
    sys.exit(main(Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])))
