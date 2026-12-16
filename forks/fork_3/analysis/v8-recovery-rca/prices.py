"""Diagnose completed CE price regressions with the original strict offline player.

From private/oro, run
python3 -I -B forks/fork_3/analysis/v8-recovery-rca/prices.py CANDIDATE.py OUT.json

Only the two completed prior successes that became declines are replayed. Each
arm starts from a fresh agent. No responses or store events are supplied by
this script. The in-memory interventions are diagnostic controls only.
"""
import json
from hashlib import sha256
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
VETO = 'verify the changed amount payable'
ARMS = ('reference', 'candidate', 'cart_at_preflight', 'cart_on_absorb', 'without_price_veto')


def instrument(cls, arm, evidence):
    """Trace real call sites. Projections use only the agent's own recorded quotes."""
    risks, faults, absorb = cls.checkout_risks, cls.buy_faults, cls.absorb
    requote, verify = cls.requote, cls.verify_cart

    def quote(s, ident, value, units):
        if units is None and ident in s.incidents[-1]['lines']:
            evidence['detail_prices'][s.step] = {ident: value}
        return requote(s, ident, value, units)

    def verification(s):
        start = s.step
        result = verify(s)
        if s.incidents:
            evidence['verification'].append(dict(step=start, used_steps=s.step-start,
                                                  caller=sys._getframe(1).f_code.co_name))
        return result

    def prices(s):
        return {i: s.rows[i].get(s.price_key) for i in s.cart_ids()}

    def payable(s, i):
        p, q = s.incidents[-1].get('quotes', {}).get(i, (None, None))
        if p is not None and q and q == s.held_units(i):
            return p
        return None

    def read(s, obs):
        if not s.incidents:
            return absorb(s, obs)
        before = prices(s)
        result = absorb(s, obs)
        after = prices(s)
        if before != after:
            evidence['price_updates'].append(dict(step=s.step, before=before, after=after))
            if arm == 'cart_on_absorb':
                for i, p in before.items():
                    if p is not None and p == payable(s, i) and p != after.get(i):
                        s.rows[i][s.price_key] = p
                        s.full[i][s.price_key] = p
        return result

    def check(s):
        result = risks(s)
        if s.incidents:
            caller = sys._getframe(1)
            evidence['risk_checks'].append(dict(step=s.step, caller=caller.f_code.co_name,
                                                line=caller.f_lineno, reasons=result))
            if arm == 'without_price_veto':
                return [r for r in result if r != VETO]
        return result

    def preflight(s):
        if not s.incidents:
            return faults(s)
        caller = sys._getframe(1)
        if arm == 'cart_at_preflight':
            original = s.price_of

            def projected(i):
                price = payable(s, i)
                return original(i) if price is None else price
            s.price_of = projected
            try:
                result = faults(s)
            finally:
                del s.price_of
        else:
            result = faults(s)
        evidence['preflight'].append(dict(step=s.step, left=s.left(), caller=caller.f_code.co_name,
                                          line=caller.f_lineno, faults=result))
        return result

    init = cls.__init__

    def start(s, *args, **kwargs):
        init(s, *args, **kwargs)
        evidence['agent'] = s

    cls.__init__, cls.absorb, cls.checkout_risks, cls.buy_faults = start, read, check, preflight
    cls.requote, cls.verify_cart = quote, verification


def replay(archive, ce, change, arm, path):
    key, task = change['id'].rsplit('/', 1)
    expected = archive['BASE'] if arm == 'reference' else SOURCE
    evidence = dict(preflight=[], price_updates=[], risk_checks=[], detail_prices={}, verification=[])

    def player(*args):
        p = ce['player'](*args)
        if arm != 'reference':
            instrument(p['agents']['cand'].Cairn, arm, evidence)
        return p

    def run(p, group, name, calls, episode, recording, native):
        if name != task:
            return None
        row = ce['outcome'](p, group, name, calls, episode, recording, native)
        world = p['world']
        archive['attach'](row, world)
        actions = row.pop('actions')
        if arm in ('reference', 'candidate'):
            assert row == change[arm]
            n = change['common_store_actions']
            assert actions[:n] == recording['calls'][:n]
            assert actions[n:] == change[arm + '_suffix']
        result = {k: row[k] for k in ('matched', 'requests', 'stop', 'trace', 'correct')}
        if not row['stop']:
            end = (world.orders or world.declines)[0]
            result.update(step=end['step'], ending=world.canonical_calls[-1]['name'],
                          charged=end.get('charged'))
        if arm == 'reference':
            # Inspect the existing judge's assignments after scoring. Never pass labels to the agent.
            terms = {}
            for part, aisle in zip(world.parts, world.aisles, strict=True):
                order = part.orders[0]
                rules = part.task['labels']['rules']
                terms[order['lines'][0]['id']] = dict(aisle=aisle, budget_us_cents=rules['budget'],
                                                      cheapest=rules['cheapest'], catalog=order['charged'])
            result.update(terms=terms, order=end['lines'])
        if arm == 'candidate':
            s = evidence.pop('agent')
            event, = s.incidents
            assert event['step'] == world.checkout_event['step'] and event['notice'] == world.checkout_event['text']
            assert all(x['faults'] == [VETO] for x in evidence['preflight']) and evidence['preflight']
            tool = next(t['function'] for t in world.tools if t['function']['name'] == s.roles['cart'])
            detail = evidence.pop('detail_prices')
            assert {i for values in detail.values() for i in values} == set(event['lines'])
            post = []
            for step in range(event['step'] + 1, len(actions) + 1):
                call, obs = actions[step-1], world.observations[step-1]
                action = dict(step=step, tool=call['name'])
                if call['name'] == tool['name']:
                    receipt = {r['product_id']: (r['list_price'], r['amount']) for r in obs['trolley_items']}
                    assert sum(p*q for p, q in receipt.values()) == obs['order_cart_total']
                    action.update(receipt=receipt, total=obs['order_cart_total'])
                elif step in detail:
                    assert call['name'] == s.offer_tool()
                    action['held_detail'] = detail[step]
                post.append(action)
            result.update(evidence, post_refusal=post, event_for_audit=world.checkout_event,
                          prior_lines_units_price=event['lines'], quotes_price_units=event['quotes'],
                          final_prices={i: s.price_of(i) for i in event['lines']},
                          cart_tool=tool['description'], cart_view=s.roles.get('cart_view'),
                          agent_budget=s.budget, approval_due=s.approval_due(), max_steps=world.max_steps)
        return result

    # Keep the original file, build, ledger, response and cell digest checks around each run.
    fn = ce['play_cell']
    local = dict(fn.__globals__, player=player, outcome=run, V8=expected)
    result, = filter(None, FunctionType(fn.__code__, local)((key, path)))
    return result


def main(source, output, folder):
    digest = lambda p: sha256(p.read_bytes()).hexdigest()
    assert digest(OLD / 'archived.py') == 'e3afac29ecc5f613bbccc517d518eb0ae7e9d48e7486973e0904bdd6580c0661'
    assert digest(source) == SOURCE and digest(REPORT) == PIN
    archive = runpy.run_path(str(OLD / 'archived.py'))
    assert digest(archive['CE']) == archive['INPUTS'][archive['CE']]
    ce = runpy.run_path(str(archive['CE']))
    assert digest(ce['PLAY']) == 'c9348c1ef0c8063c129cd774a06836fef79322fe63bcbd7784859f85d58a367f'
    repair = folder / 'repair.py'
    repair.write_bytes(subprocess.check_output(['git', 'show', archive['BUILD'] + ':forks/fork_3/agent.py']))
    assert digest(repair) == archive['BASE']
    report = json.loads(REPORT.read_bytes())
    assert report['candidate_sha256'] == SOURCE and report['repair_sha256'] == archive['BASE']
    pair = report['summary']['CE']['vs_repair']
    losses = [r for r in pair['changes'] if r['reference']['correct'] and r['candidate']['correct'] is False]
    assert len(losses) == pair['counts']['lost'] == 2
    cases = {}
    for change in losses:
        assert change['candidate']['declines'] == 1 and change['candidate']['ground'] == 'price'
        arms = {arm: replay(archive, ce, change, arm, repair if arm == 'reference' else source) for arm in ARMS}
        ref, test = arms['reference'], arms['candidate']
        assert arms['without_price_veto']['trace'] == ref['trace']
        cart = any('receipt' in row for row in test['post_refusal'])
        assert arms['cart_at_preflight']['trace'] == (ref if cart else test)['trace']
        if cart:
            assert arms['cart_on_absorb']['stop'] == "request 24 fields ['messages']"
        else:
            assert arms['cart_on_absorb']['trace'] == test['trace']
        cases[change['id']] = dict(common_store_actions=change['common_store_actions'], **arms)
        print(change['id'], {k: v['stop'] or v['ending'] for k, v in arms.items()})
    data = dict(diagnostic_only=True, candidate=SOURCE, reference=archive['BASE'], archive=PIN,
                reader=digest(Path(__file__)), compared=pair['counts']['compared'], cases=cases)
    with output.open('x') as out:
        json.dump(data, out, sort_keys=True, indent=2, allow_nan=False)
        out.write('\n')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    with tempfile.TemporaryDirectory() as work:
        main(Path(sys.argv[1]), Path(sys.argv[2]), Path(work))
