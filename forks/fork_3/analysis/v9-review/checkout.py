"""Audit v9 checkout replays. All diagnostic variations run in local scripted stores only."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
from types import FunctionType

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / 'v8-recovery/archived.py'
REPORT = HERE.parent / 'v9-build/out/archived.json'
SHADOW = HERE.parent / 'v9-build/out/shadow.json'
CANDIDATE = '163faba1ddac5d1b1654c0127e3e40e82e32755df6ec2ed439d79a9894285e10'
RECOVERY = 'edefc6c9688178a6ad67734a81ac95dffa49c9938f6fa0de8ba10c244b7df938'
PRICE = 'verify the changed amount payable'
STOCK = 'verify which held listing sold out'
DIGEST = lambda p: sha256(p.read_bytes()).hexdigest()
READ = lambda p: json.loads(p.read_bytes())
assert DIGEST(OLD) == 'e3afac29ecc5f613bbccc517d518eb0ae7e9d48e7486973e0904bdd6580c0661'
assert DIGEST(REPORT) == 'e917199383312491d39d8d3bcab68cdd9b109b3dbc53ebb49874e9e8f6105db7'
assert DIGEST(SHADOW) == '6cfd21a07c3f45183f1ae6ae76acb088888b47ec8e304c6c380e1f046fad8766'
A = runpy.run_path(str(OLD))
CE = A['CE']


def monitor(player, label):
    cls = player['agents']['cand'].Cairn
    original = cls.__init__

    def init(s, *args, **kwargs):
        original(s, *args, **kwargs)
        world = player['world']
        log = world.audit9 = dict(checks=[], verification=[], preflight=[], reads=[])
        check, verify, room = s.buy_faults, s.verify_cart, s.read_room
        read = s.reread_offers
        post = player['proxy'].ProxyClient.post_verbose

        def watch_request(client, path, body):
            try:
                return post(client, path, body)
            except player['Stop'] as ex:
                log['stop'] = dict(step=s.step, left=s.left(), reason=str(ex),
                                   used_blocks=vars(s).get('c0_blocks', 0))
                raise

        def verify_cart():
            start = s.step
            result = verify()
            if s.incidents:
                log['verification'].append(dict(step=start, actions=s.step-start, cart_tool=bool(s.roles.get('cart_view'))))
            return result

        def reread(*args, **kwargs):
            start = s.step
            result = read(*args, **kwargs)
            if s.incidents:
                log['reads'].append(dict(step=start, actions=s.step-start, changed=bool(result)))
            return result

        def read_room():
            ok = room()
            if s.incidents:
                log['preflight'].append(dict(step=s.step, room=ok, left=s.left(), risks=s.checkout_risks()))
            return ok

        def buy_faults():
            reasons = check()
            if not s.incidents:
                return reasons
            event = s.incidents[-1]
            held = {i: q for i, q in s.cart_lines.items() if q}
            due = event['price'].intersection(held)
            quotes = event.get('quotes', {})
            seen = {i: dict(original=event['lines'][i][1], quote=quotes.get(i),
                            price=s.price_of(i), units=held[i]) for i in sorted(due)}
            caller = sys._getframe(1)
            log['checks'].append(dict(step=s.step, left=s.left(), caller=caller.f_code.co_name,
                                      line=caller.f_lineno, reasons=list(reasons), prices=seen,
                                      bill_present=bool(s.payable()), bill_seen='bill' in event,
                                      suspects=sorted(event['stock'].intersection(held)),
                                      approval_due=s.approval_due(), scalar_limit=s.budget))
            remove = {'price': {PRICE}, 'stock': {STOCK}, 'both': {PRICE, STOCK},
                      'both_read': {PRICE, STOCK}}.get(label, set())
            return [r for r in reasons if r not in remove]

        player['proxy'].ProxyClient.post_verbose = watch_request
        s.buy_faults, s.verify_cart, s.read_room, s.reread_offers = buy_faults, verify_cart, read_room, reread

    cls.__init__ = init


def run_cell(args):
    label, key, src, digest = args
    if label in ('repair', 'v8', 'plain'):
        return [dict(row=r) for r in A['ce_cell']((key, src, digest))]
    ce = runpy.run_path(str(CE))

    def load(path, pin, version):
        player = ce['player'](path, pin, version)
        player['_ce'] = ce
        monitor(player, label)
        return player

    def observe(p, group, task, calls, episode, recording, native):
        row = A['observe'](p, group, task, calls, episode, recording, native)
        assert not row.get('error'), (row['id'], row.get('error'))
        world = p['world']
        event = world.checkout_event or {}
        audit = world.audit9
        if event:
            audit['event_step'] = event['step']
            if event['ground'] == 'stock':
                audit['visibility'] = ce['stock_evidence'](world, event)
        if not row['stop']:
            if '+' in task:
                grade = world.basket_verdict()
                assert grade['complete'] == row['correct']
                audit['grade'] = dict(
                    event_fault=bool(grade.get('checkout_event_fault') or
                                     any(q.get('checkout_event') for q in grade['parts'])),
                    extras=grade['extra_lines'],
                    parts=[dict(category=q['category'], basis=q.get('basis'), task=q['task'],
                                prior=q.get('judged'), event_fault=bool(q.get('checkout_event')))
                           for q in grade['parts'] if q['category'] != 'correct'])
            else:
                g = p['rw'].judge(world)
                assert g.correct == row['correct']
                audit['grade'] = dict(event_fault=g.basis == 'checkout_event', extras=0,
                                      parts=[] if g.correct else [dict(category=g.category, basis=g.basis, task=task)])
        return dict(row=row, audit=audit)

    fn = ce['play_cell']
    local = dict(fn.__globals__, player=load, outcome=observe, V8=digest)
    return FunctionType(fn.__code__, local)((key, src))


def run(source, out):
    assert DIGEST(source) == CANDIDATE
    assert all(DIGEST(path) == want for path, want in A['INPUTS'].items())
    cells = runpy.run_path(str(CE))['HASHES']
    prior = HERE.parents[1] / 'candidates/v8-recovery/agent.py'
    assert DIGEST(prior) == RECOVERY
    with tempfile.TemporaryDirectory() as work:
        repair = Path(work) / 'repair.py'
        repair.write_bytes(subprocess.check_output(['git', 'show', A['BUILD'] + ':forks/fork_3/agent.py']))
        assert DIGEST(repair) == A['BASE']
        old = "reread = self.reread_offers() if self.read_room() and not self.checkout_risks() else ''"
        data = source.read_text()
        assert data.count(old) == 1
        extra = Path(work) / 'read.py'
        extra.write_text(data.replace(old, "reread = self.reread_offers() if self.read_room() else ''"))
        jobs = dict(repair=repair, v8=prior, plain=source, monitored=source, price=source, stock=source,
                    both=source, read=extra, both_read=extra)
        groups = {}
        with ProcessPoolExecutor(max_workers=5) as pool:
            for label, src in jobs.items():
                batch = [(label, key, src, DIGEST(src)) for key in cells]
                rows = [r for part in pool.map(run_cell, batch) for r in part]
                assert len(rows) == 104 and len(set(r['row']['id'] for r in rows)) == 104
                assert not any('error' in r['row'] for r in rows)
                groups[label] = {r['row']['id']: r for r in rows}
                print(label, A['summary']([r['row'] for r in rows]), flush=True)
        assert DIGEST(source) == CANDIDATE
        assert all(DIGEST(p) == h for p, h in A['INPUTS'].items())
        kl = A['kl_cells'](('KL', source, CANDIDATE))
        assert A['summary'](kl) == READ(REPORT)['summary']['KL']['candidate']
        export(groups, out, cells, DIGEST(extra), A['summary'](kl))


def export(groups, out, cells, read_hash, kl):
    prior = READ(REPORT)['summary']['CE']
    rows = {k: [r['row'] for r in group.values()] for k, group in groups.items()}
    for label, reference in [('plain','candidate'), ('repair','repair')]:
        assert A['summary'](rows[label]) == prior[reference]
    assert rows['monitored'] == rows['plain']
    assert json.loads(json.dumps(A['compare'](rows['repair'],rows['plain']))) == prior['vs_repair']
    assert A['summary'](rows['v8']) == READ(OLD.parent / 'out/archived.json')['summary']['CE']['candidate']
    shadow = {x['id']:x for x in READ(SHADOW)['groups']['CE']['orders_audited']}
    cases = {}
    for key, entry in groups['monitored'].items():
        now, audit = entry['row'], entry['audit']
        before = groups['repair'][key]['row']
        old = groups['v8'][key]['row']
        def result(r):
            return dict(correct=r.get('correct'), stop=r['stop'], matched=r['matched'],
                        sold_repurchase=r.get('repurchased'), orders=r['orders'], declines=r['declines'],
                        same_ending_as_repair=bool(r.get('ending') and r.get('ending') == before.get('ending')),
                        same_as_repair=r['trace'] == before['trace'])
        interventions = {k:result(v[key]['row']) for k,v in groups.items() if k not in ('plain','monitored','repair','v8')}
        same = next((i for i,(l,r) in enumerate(zip(now['actions'],before['actions'])) if l != r),
                    min(len(now['actions']),len(before['actions'])))
        if now['correct'] and old['correct'] and before['correct'] and not shadow.get(key, {}).get('signals'):
            if all(x['row']['trace'] == now['trace'] and x['row']['stop'] == now['stop']
                   for k, g in groups.items() if k not in ('repair', 'v8') for x in [g[key]]):
                continue
        cases[key] = dict(ground=now['ground'], requests=now['requests'], repair=result(before), recovery=result(old),
                          v9=result(now), common_actions=same, shadow_flags=shadow.get(key,{}).get('signals',[]),
                          interventions=interventions, audit=audit)
    report = dict(diagnostic_only=True, cost_usd=0, sha256=CANDIDATE, recovery=RECOVERY,
                  repair=A['BASE'], reader=DIGEST(Path(__file__)), read_variant=read_hash,
                  inputs={str(p):h for p,h in A['INPUTS'].items()}, cells=cells,
                  kl=kl, summary={k:A['summary'](vs) for k,vs in rows.items()}, cases=cases)
    with out.open('x') as stream:
        json.dump(report, stream, sort_keys=True, indent=2)
        stream.write('\n')


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Enable assertions')
    run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]))
