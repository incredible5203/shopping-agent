"""Observe v14 checkout checks without letting an observer choose any action."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy

ROOT = Path(__file__).resolve().parents[2]
READER = ROOT/'v10-build/audit.py'
V13 = '2a7e0061b98e589f43812a4d013662f0c3dc6bceb3f1a04c624ee6f84d660ddc'
PRIOR = 'ac209e33c2bfb4cd2834f1233af21253090467ab25298a4b306160ebd18c7c56'
assert __debug__ and sha256(READER.read_bytes()).hexdigest() == 'e8ad1e8009df29118ff1b805f04c095ac58d9be55686b3eda884775b2e823f34'
audit = runpy.run_path(str(READER))
archive = audit['A']
digest, fp = audit['digest'], audit['fp']
eligible = runpy.run_path(str(ROOT/'v12-build/history.py'))['eligible']
Original = audit['Audit']
ADAPTER = Path(__file__).with_name('compat.py')
compatible = runpy.run_path(str(ADAPTER))['install']


def dispatch(q, args):
    """These checks are outside buy_faults. Observe both even on an earlier hold."""
    q = deepcopy(q)
    q.proposed_order = deepcopy(args)
    q.buy_faults()
    held = bool(q.short_stock(q.cart_lines))
    refreshed = vars(q).pop('refresh_failed', {})
    failed = any(refreshed.get(i) for i in q.cart_lines)
    count = bool(q.short_stock(q.cart_lines))
    assert held == (failed or count)
    return dict(quantity=count, refresh=failed, refresh_seen=bool(set(refreshed) & set(q.cart_lines)),
                duty=not q.stock_ready(),
                stock_steps=len(q.stock_steps()), approval_due=bool(q.approval_due()))


def close(q, rule, coverage, intent):
    q = deepcopy(q)
    q.complete_offers = deepcopy(coverage)
    reasons = []
    if not rule(q):
        reasons.append('permission')
    if q.gate_due('end'):
        reasons.append('procedure')
    if intent != 'refuse':
        reasons.append('operation')
    return reasons


def install_pair(player, source, role, base):
    stub = player['stub']
    stub.AGENT = base
    previous, _ = stub.load()

    class Pair(Original):
        def __init__(self, repair, module, detached):
            super().__init__(repair, module, detached)
            assert detached and previous.Cairn is not module.Cairn
            self.control = Original(repair, module, True)
            # Keep all other changes fixed when isolating the receipt reader.
            methods = {n:getattr(previous.Cairn, n) for n in ('read_bill', 'read_quote', 'fresh_evidence')}
            self.control.q.__class__ = type('PriorReceipts', (module.Cairn,), methods)
            self.prior_ids = set()
            self.points = {}
            self.store = None

        def before(self, body):
            old = self.control
            old.prefix = self.prefix
            old.stage = self.stage
            self.old_event = old.before(body)
            rec = super().before(body)
            if not rec or rec['repeated']:
                return rec
            assert self.old_event['step'] == rec['step'] and self.old_event['prefix'] == rec['prefix']
            key = rec['step'], rec['prefix']
            assert key not in self.points
            if rec['decoded'] == 'buy':
                args = rec['action']['args']
                self.points[key] = dict(prior=self.old_event['state'], current=rec['state'],
                                        before=dispatch(old.q,args), after=dispatch(self.q,args))
            elif rec['decoded'] == 'refuse':
                before, after = previous.Cairn.may_decline, self.m.Cairn.may_decline
                coverage = vars(self.q).get('complete_offers', set())
                self.points[key] = dict(control=close(old.q,before,self.prior_ids,rec['intent']),
                    receipt=close(self.q,before,self.prior_ids,rec['intent']),
                    closing=close(old.q,after,coverage,rec['intent']),
                    combined=close(self.q,after,coverage,rec['intent']))
            return rec

        def after(self, body, data, rec):
            self.store = deepcopy((body['action'], data or {}))
            self.control.after(body, data, self.old_event)
            super().after(body, data, rec)

        def read(self, name, seen):
            self.control.read(name, seen)
            super().read(name, seen)
            action, data = self.store
            assert action['name'] == name
            args, replay = action['args'], data.get('replayed')
            current = self.sync()
            old = self.control.sync()
            if name == current.roles.get('search'):
                current.record_page(name, deepcopy(args), deepcopy(seen), replay)
                # Same single-page condition as the pinned v13 search branch.
                if 'open' in old.request.lower():
                    self.prior_ids = set()
                    if (isinstance(seen,dict) and seen.get('has_more') is False
                            and seen.get('page')==1 and seen.get('total_pages')==1):
                        ids = {i for i,_ in old.records_in(seen)}
                        if len(ids) == seen.get('total'):
                            self.prior_ids = ids
            for q in (old, current):
                # The last detail observation is recorded in act, outside read_stock.
                if q.cart_lines and name in (q.roles.get('open'),q.roles.get('offer')):
                    ident = args.get(q.single_target(name))
                    if isinstance(ident,str) and ident in q.cart_lines:
                        doc = self.m._words(' '.join(t['function'].get('description') or '' for t in q.tools))
                        if re.search(r'\b(?:no (?:inventory|stock) is reserved|not reserved|(?:does|do) not reserve|(?:no|without) (?:(?:cart|stock|inventory) )?reservations?|zero stock (?:means|cannot)|backorders are prohibited)\b',doc):
                            row = seen if isinstance(seen,dict) else {}
                            n = row.get(q.stock_key or 'stock')
                            units = re.search(r'\bstock (?:field )?(?:in|counts|is|shows)(?: available| individual| physical)* units\b',doc)
                            invalid = any(row.get(k) for k in ('stale','partial','cached','historical','preview','expired')) or row.get('current') is False
                            vars(q).setdefault('refresh_failed',{})[ident] = bool(
                                invalid or replay or q.ident(row)!=ident or n is False or n==0
                                or units and (type(n)!=int or n<q.cart_lines[ident]))
                if q.cart_lines and q.stock_steps():
                    q.read_stock(name, deepcopy(args), deepcopy(data.get('observation')), replay)

        def note(self, result):
            self.control.note(result)
            super().note(result)

        def revision(self, words, source=...):
            self.control.revision(words, source)
            super().revision(words, source)

    audit['run_cell'].__globals__['Audit'] = Pair
    compatible(audit['install'],player,source,role)


def capture(row, world):
    # The grade enters after the last store reply. No refusal, retry or proposal
    # can borrow it. An accepted decline needs its own independent verdict.
    audit['annotate'](row, world)
    final, = [e for e in row['events'] if e.get('outcome') in ('accepted','declined')]
    row['point'] = world.audit.points[final['step'], final['prefix']]
    if final['outcome']=='declined' and not row['stop']:
        if hasattr(world,'parts'):
            row['judged'] = not world.basket_verdict()['unjudged']
        else:
            import r20_replica_world as rw
            row['judged'] = bool(rw.judge(world).judged)


def play(job):
    key, base, candidate, pin = job
    scope = audit['run_cell'].__globals__
    scope['install'] = lambda *args: install_pair(*args, base)
    scope['annotate'] = capture
    try:
        rows = audit['run_cell']((key, 'repair', candidate, pin))
        assert not any('error' in row for row in rows), [r.get('error') for r in rows if 'error' in r]
        return rows
    finally:
        scope.update(install=audit['install'], annotate=audit['annotate'], Audit=Original)


def exchange(r):
    # Some observations depend on the proposal. Bind the repair chronology
    # separately to compare what the archive controller actually did.
    events = [{k:v for k,v in e.items() if k not in ('state','candidate_effect')} for e in r['events']]
    reads = [{k:v for k,v in e.items() if k!='invoice'} for e in r['reads']]
    messages = [{k:v for k,v in e.items() if k!='terms'} for e in r['messages']]
    return fp(dict(r, events=events, reads=reads, messages=messages))


def compact(group, rows):
    reference = {r['id']:r['repair'] for r in group['episodes_audited']}
    orders = {r['id']:r for r in group['orders_audited']}
    assert set(rows) == set(reference)
    result = {}
    for key, row in rows.items():
        trace = audit['chronology'](row)
        assert exchange(trace) == exchange(reference[key])
        assert bool(row['orders']) == (key in orders)
        pt = row['point']
        if key in orders:
            order = orders[key]
            assert pt['prior'] == order['state']
            assert all(fp(order[k])==fp(row[k]) for k in
                       ('correct','judged','charged','trace','event_fault','retained_sold','cart_matches'))
            assert pt['current'] == row['accepted']['state']
        verdict = 'unknown' if not row['judged'] else 'pass' if row['correct'] else 'fail'
        result[fp(key)] = dict(historical=fp(trace), point=pt, verdict=verdict)
    return result


def main(args):
    assert digest(args.base)==V13 and digest(args.reference)==PRIOR and eligible(args.candidate)==args.pin
    prior = json.loads(args.reference.read_bytes())
    assert prior['proposal']==V13 and digest(audit['REPAIR'])==prior['repair']==archive['BASE']
    assert all(digest(k)==v for k,v in archive['INPUTS'].items())
    ce, kl = (runpy.run_path(str(archive[k])) for k in ('CE','KL'))
    assert prior['inputs']=={**ce['HASHES'], **kl['verify_inputs']()[1]}
    assert not args.output.resolve().is_relative_to(kl['PAID']) and not args.output.exists()
    jobs = [(k,args.base,args.candidate,args.pin) for k in [*ce['HASHES'],'KL']]
    groups = {label:{} for label in ('CE','KL')}
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        for (key,*_), rows in zip(jobs,pool.map(play,jobs),strict=True):
            dest = groups['KL' if key=='KL' else 'CE']
            for row in rows:
                assert row['id'] not in dest
                dest[row['id']] = row
    summary = {k:compact(prior['groups'][k],rows) for k,rows in groups.items()}
    assert digest(args.base)==V13 and eligible(args.candidate)==args.pin
    assert digest(args.reference)==PRIOR and prior['inputs']=={**ce['HASHES'], **kl['verify_inputs']()[1]}
    result = dict(candidate=args.pin, base=V13, reference=PRIOR, reader=digest(Path(__file__)), adapter=digest(ADAPTER),
                  groups=summary, release_eligible=False)
    print({k:len(v) for k,v in summary.items()})
    with args.output.open('x') as out:
        json.dump(result, out, sort_keys=True, indent=2, allow_nan=False)
        out.write('\n')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('base','reference','candidate','pin','output'):
        parser.add_argument(name,type=str if name=='pin' else Path)
    parser.add_argument('--jobs',type=int,default=5)
    main(parser.parse_args())
