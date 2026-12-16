"""Locate unmatched requests in the pinned CE replay. Never supply an unmatched response."""
from collections import Counter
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
OLD = HERE.parent / 'v8-recovery'
REPORT = OLD / 'out/archived.json'
SOURCE = 'edefc6c9688178a6ad67734a81ac95dffa49c9938f6fa0de8ba10c244b7df938'
PIN = 'c35a25ed3adf8dab8545a85e3c3834a06e66f7c7982c12d8ebadb9aeeabc2d48'
A = runpy.run_path(str(OLD / 'archived.py'))
digest = A['digest']
assert digest(OLD / 'archived.py') == 'e3afac29ecc5f613bbccc517d518eb0ae7e9d48e7486973e0904bdd6580c0661'
assert digest(REPORT) == PIN
REPORT_ROWS = json.loads(REPORT.read_bytes())['summary']['CE']['vs_repair']['changes']
TARGET = {r['id']: r for r in REPORT_ROWS if r['candidate']['stop']}
assert len(TARGET) == 32 and all(not r['reference']['stop'] for r in TARGET.values())


def route():
    frames = []
    f = sys._getframe(2)
    while f:
        if f.f_code.co_filename.endswith('.py') and f.f_code.co_name in (
                'work', 'run_calls', 'run', 'finish', 'buy_repair', 'place_lines', 'gate', 'review_buy',
                'find_sold', 'verify_cart', 'check_cart', 'ask_json', 'think', 'reread_offers',
                'take_note', 'buy_faults', 'act', 'fill_facts', 'last_chance', 'read_pages',
                'unread_pages', 'judge', 'respond', 'suggest', 'review', '_v16_rescue'):
            frames.append(f.f_code.co_name + '@' + str(f.f_lineno))
        if f.f_code.co_name == 'run':
            break
        f = f.f_back
    return frames


def difference(a, b):
    # Store indices and lengths instead of shopper or model text.
    for i, (x, y) in enumerate(zip(a, b)):
        if x != y:
            return dict(index=i, fields=sorted(k for k in set(x) | set(y) if x.get(k) != y.get(k)),
                        before_role=x.get('role'), after_role=y.get('role'), before_size=len(a), after_size=len(b))
    return dict(index=min(len(a), len(b)), before_size=len(a), after_size=len(b))


def instrument(p, variant):
    mod = p['agents']['cand']
    cls = mod.Cairn
    original = cls.__init__

    def setup(s, *args, **kwargs):
        original(s, *args, **kwargs)
        world = p['world']
        store, flags, reads = [], [], []
        world.evidence = dict(store=store, risks=flags, reads=reads, quotes=[], changes=[])
        proxy = p['proxy'].ProxyClient
        previous = proxy.post_verbose
        n = 0

        def watch(client, path, body):
            nonlocal n
            if path.startswith('/environment'):
                info = dict(step=body['step'], name=body['action']['name'], route=route(), left=s.left())
                store.append(info)
                response = previous(client, path, body)
                seen = response.data['observation']
                if isinstance(seen, dict) and seen.get('refusal'):
                    world.evidence['refusal'] = info
                return response
            try:
                reply = previous(client, path, body)
            except p['Stop'] as exc:
                matched = p['requests']
                entry = dict(why=str(exc), number=n+1, step=s.step, left=s.left(), route=route(),
                             kind=mod._spend_kind(body['messages']), blocks=vars(s).get('c0_blocks', 0))
                if n < len(matched):
                    before = matched[n]['request']
                    assert before != body
                    entry['diff'] = difference(before['messages'], body['messages'])
                world.evidence['stop'] = entry
                raise
            n += 1
            return reply

        proxy.post_verbose = watch
        reread = s.reread_offers

        def log_read(*args, **kwargs):
            record = dict(step=s.step, route=route(), left=s.left())
            result = reread(*args, **kwargs)
            record.update(used=s.step-record['step'], message=bool(result))
            reads.append(record)
            return result

        s.reread_offers = log_read
        if not hasattr(s, 'checkout_risks'):
            return
        check = s.checkout_risks

        quote, absorb = s.requote, s.absorb

        def observe_price(ident, value, units):
            result = quote(ident, value, units)
            if s.incidents and ident in s.incidents[-1]['price']:
                world.evidence['quotes'].append(dict(step=s.step, ident=ident, amount=value, units=units,
                                                   held=s.cart_lines.get(ident), source=store[-1]['name'],
                                                   stored=s.incidents[-1].get('quotes', {}).get(ident)))
            return result

        def cache():
            if not s.incidents:
                return {}
            return {i: s.rows.get(i, {}).get(s.price_key) for i in s.incidents[-1]['price']}

        def watch_absorb(*args, **kwargs):
            before = cache()
            result = absorb(*args, **kwargs)
            for i, amount in cache().items():
                if before.get(i) != amount:
                    world.evidence['changes'].append(dict(step=s.step, ident=i, previous=before.get(i),
                                                          amount=amount, source=store[-1]['name']))
            return result

        s.requote, s.absorb = observe_price, watch_absorb
        if 'receipt' in variant:
            # Offline intervention only. Do not change any rows, gate policy or recorded replies.
            previous_check = s.buy_faults

            def check_receipt():
                original_price = s.price_of

                def quote_for_held(i):
                    if s.incidents:
                        amount, units = s.incidents[-1].get('quotes', {}).get(i, (None, None))
                        if amount is not None and units and s.cart_lines.get(i) == units:
                            return amount
                    return original_price(i)

                s.price_of = quote_for_held
                try:
                    return previous_check()
                finally:
                    s.price_of = original_price

            s.buy_faults = check_receipt

        def risks():
            result = check()
            if result:
                frame = sys._getframe(1).f_code.co_name
                veto = frame == 'buy_faults'
                event = s.incidents[-1]
                quotes = event.get('quotes', {})
                prices = {i: dict(original=event['lines'][i][1], quote=quotes.get(i),
                                  row=s.rows.get(i, {}).get(s.price_key), units=s.cart_lines.get(i))
                          for i in event['price']}
                flags.append(dict(step=s.step, route=route(), reasons=result, veto=veto, prices=prices,
                                  suspects=sorted(event['stock']), examined=sorted(i for i in s.examined if i),
                                  held=sorted(i for i, q in s.cart_lines.items() if q)))
                if veto and 'veto' in variant:
                    return []
            return result

        s.checkout_risks = risks

    cls.__init__ = setup


def cell(job):
    key, label, file, h = job
    ce = runpy.run_path(str(A['CE']))

    def player(path, sha, version):
        p = ce['player'](path, sha, version)
        p['_ce'] = ce
        instrument(p, label)
        return p

    def observe(p, group, task, calls, episode, recording, native):
        uid = group + '/' + task
        if uid not in TARGET and label not in ('candidate', 'receipt'):
            return
        p['requests'] = calls
        result = A['observe'](p, group, task, calls, episode, recording, native)
        assert not result.get('error'), (uid, result.get('error'))
        evidence = p['world'].evidence
        assert len(evidence['store']) == len(result['actions'])
        if uid in TARGET and label in ('reference', 'candidate'):
            old = TARGET[uid][label]
            assert {k: v for k, v in result.items() if k != 'actions'} == old, (uid, label)
        if uid in TARGET and label == 'candidate':
            assert evidence['stop']['why'] == result['stop']
            assert evidence['stop']['number'] == result['matched'] + 1
        event = p['world'].checkout_event
        if event and event['ground'] == 'stock':
            evidence['stock'] = ce['stock_evidence'](p['world'], event)
        return dict(row=result, evidence=evidence)

    fn = ce['play_cell']
    local = dict(fn.__globals__, player=player, outcome=observe, V8=h)
    result = FunctionType(fn.__code__, local)((key, file))
    return label, [r for r in result if r]


def change(src, label):
    def edit(a, b):
        nonlocal src
        assert src.count(a) == 1, (a, src.count(a))
        src = src.replace(a, b)
    if 'preflight' in label:
        edit("reread = self.reread_offers() if self.left() >= 9 and not self.checkout_risks() else ''",
             'reread = self.reread_offers()')
    if label == 'threshold':
        edit("reread = self.reread_offers() if self.left() >= 9 and not self.checkout_risks() else ''",
             "reread = self.reread_offers() if not self.checkout_risks() else ''")
    if label == 'warning':
        edit("reread = self.reread_offers() if self.left() >= 9 and not self.checkout_risks() else ''",
             "reread = self.reread_offers() if self.left() >= 9 else ''")
    if 'stock' in label:
        edit('        if self.incidents and self.checkout_risks():\n            return self.verify_cart()\n', '')
    return src


def summarize(arms, hashes):
    results = {}
    counts = {k: Counter() for k in arms}
    for uid, original in TARGET.items():
        before, after = (arms[k][uid] for k in ('reference', 'candidate'))
        a, b = before['row'], after['row']
        common = next((i for i, (u, v) in enumerate(zip(a['actions'], b['actions'])) if u != v),
                      min(len(a['actions']), len(b['actions'])))
        assert common == original['common_store_actions']
        proof = after['evidence']
        event = proof['refusal']['step']
        row = dict(ground=b['ground'], prior_correct=a['correct'], prior_sold_repurchase=a['repurchased'],
                   common_store_actions=common, refusal_step=event, stop=proof['stop'],
                   risks=proof['risks'], checks={}, quotes=proof['quotes'], changes=proof['changes'],
                   stock=proof.get('stock'))
        for key, trace in [('reference', before), ('candidate', after)]:
            signals = trace['evidence']
            row[key] = dict(next_actions=signals['store'][common:common+3],
                            reads=[v for v in signals['reads'] if v['step'] >= event-6])
        for key, group in arms.items():
            r = group[uid]['row']
            same = r['trace'] == a['trace'] and r['stop'] == a['stop']
            outcome = ('unmatched' if r['stop'] else 'same_trace' if same else 'different_trace')
            row['checks'][key] = dict(result=outcome, stop=r['stop'], matched=r['matched'])
            counts[key][outcome] += 1
        results[uid] = row
    # Cross-check the receipt intervention on the full cohort. No other variant
    # can provide a grade for any missing suffix of the unchanged candidate.
    def all_rows(key):
        return [r['row'] for _, r in sorted(arms[key].items())]

    baseline = all_rows('candidate')
    tested = all_rows('receipt')
    assert A['summary'](baseline) == json.loads(REPORT.read_bytes())['summary']['CE']['candidate']
    full = dict(unchanged=A['summary'](baseline), projected=A['summary'](tested),
                delta=A['compare'](baseline, tested))
    for label, src in [('candidate', baseline), ('receipt', tested)]:
        assert len(src) == 104 and len({r['id'] for r in src}) == 104
    return dict(candidate=SOURCE, reference=A['BASE'], archive=PIN, reader=digest(Path(__file__)),
                receipt_intervention=full,
                source_digests=hashes, counts=counts, cases=results)


def main(source, output, folder):
    assert digest(source) == SOURCE
    ce = runpy.run_path(str(A['CE']))
    assert digest(ce['PLAY']) == 'c9348c1ef0c8063c129cd774a06836fef79322fe63bcbd7784859f85d58a367f'
    assert all(digest(path) == expected for path, expected in A['INPUTS'].items())
    prior = subprocess.check_output(['git', 'show', A['BUILD'] + ':forks/fork_3/agent.py'])
    assert sha256(prior).hexdigest() == A['BASE']
    labels = ['reference', 'candidate', 'veto', 'preflight', 'stock', 'veto_preflight', 'threshold', 'warning', 'receipt', 'receipt_preflight']
    arms = {k: {} for k in labels}
    jobs, hashes = [], {}
    for label in labels:
        target = folder / (label + '.py')
        target.write_bytes(prior if label == 'reference' else change(source.read_text(), label).encode())
        hashes[label] = digest(target)
        jobs.extend((k, label, target, hashes[label]) for k in ce['HASHES'])
    with ProcessPoolExecutor(max_workers=8) as pool:
        for label, rows in pool.map(cell, jobs):
            for r in rows:
                uid = r['row']['id']
                assert uid not in arms[label]
                arms[label][uid] = r
            print(label, len(arms[label]), flush=True)
    assert all(arm.keys() == TARGET.keys() for label, arm in arms.items() if label not in ('candidate', 'receipt'))
    assert arms['candidate'].keys() == arms['receipt'].keys()
    result = summarize(arms, hashes)
    print(result['counts'])
    with output.open('x') as out:
        json.dump(result, out, indent=2, sort_keys=True, allow_nan=False)
        out.write('\n')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    with tempfile.TemporaryDirectory() as work:
        main(Path(sys.argv[1]), Path(sys.argv[2]), Path(work))
