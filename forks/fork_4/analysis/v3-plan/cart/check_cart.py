"""Offline v3 cart comparisons. Supply a paid recording folder, never a provider key."""
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
A, FORK = HERE.parents[1:3]
sys.path[:0] = [str(HERE), str(HERE.parent), str(A/'v1-build'), str(FORK.parent/'fork_1'), str(FORK.parents[1]/'tests')]
from offline import check, load
from basket import seeded, SKU, ALT, SET, READ, run as regression
import room
from trial import transform, protect_probes, protect_dedicated
from recorded import isolated_reads, shelf_events, recorded_probes, sixth_goal

PIN = '8f0692c564e72be6f3b6913560841a1ef5edff2a60b92567b1bcbed55e825846'
WORK = Path('/tmp/oro-f4-v1/v3-cart')


class Offline:
    def __init__(self, replies=()):
        self.replies, self.actions = list(replies), []

    def respond(self, path, body):
        if path != '/environment/call' or not self.replies:
            raise SystemExit('Unexpected model request or shop action')
        name, args, observation = self.replies.pop(0)
        if body['action'] != dict(name=name, args=args):
            raise SystemExit('Unexpected shop arguments')
        self.actions.append(body['action'])
        return SimpleNamespace(error=None, data=dict(step=body['step'], observation=observation,
                                                    finished=name in ('checkout', 'decline')))


def receipts(agent):
    out = {}
    for case in ('empty', 'nested', 'already_empty', 'removed_final', 'no_total', 'nonzero_empty',
                 'malformed', 'partial', 'stale', 'zero_price', 'equal_budget', 'over_budget',
                 'price_mismatch', 'short_stock', 'decline_last_step', 'no_step', 'new_terms'):
        q, _ = seeded(agent, approval=case == 'new_terms')
        data = dict(lines_lines=[], grand_total_cost=0)
        name, args = READ, {}
        if case == 'nested':
            data = dict(observation=data)
        if case == 'already_empty':
            q.cart_lines = {}
        if case == 'removed_final':
            name, args = SET, dict(sku=SKU, qty=0)
        if case == 'no_total':
            data.pop('grand_total_cost')
        if case == 'nonzero_empty':
            data['grand_total_cost'] = 7
        if case == 'malformed':
            data['grand_total_cost'] = 'unavailable'
        if case in ('partial','stale'):
            data[case] = True
        if case in ('zero_price','equal_budget','over_budget','price_mismatch','short_stock'):
            price = 0 if case == 'zero_price' else 9
            data = dict(lines_lines=[dict(sku=SKU, qty=1, price=price)],
                        grand_total_cost=10 if case == 'price_mismatch' else price)
            q.order_limit = 8 if case == 'over_budget' else 9
            if case == 'short_stock':
                q.rows[SKU]['stock'] = 0
        if case in ('decline_last_step','no_step'):
            q.env.step = q.max_steps - (2 if case == 'decline_last_step' else 1)
        if case == 'new_terms':
            q.consent = q.order_key()
        queue = [(name, args, data)]
        if case in ('zero_price','equal_budget'):
            queue.append(('checkout', {}, {'ok': True}))
        if case == 'decline_last_step':
            queue.append(('decline', {}, {'ok': True}))
        if case == 'new_terms':
            queue.append((READ, {}, dict(cart=[dict(sku=ALT, qty=1)], total=8)))
        check.OfflineProxy.case = shop = Offline(queue)
        try:
            q.act(name,args)
            if case == 'new_terms':
                assert not q.cart_lines and q.consent != q.order_key()
                q.act(READ,{})
                assert q.consent != q.order_key() and q.gate_due('order')
            if case == 'decline_last_step':
                q.bare_finish()
            else:
                q.act('checkout',{})
        except TypeError as exc:
            assert "'NoneType' and 'float'" in str(exc)
            out[case] = dict(crash=True, actions=shop.actions)
            continue
        assert not shop.replies and q.calls == q.msg_used == 0 and not q.cost
        out[case] = dict(unclear=q.unclear, total=q.cart_total(), ready=q.basket_ok(),
                         actions=shop.actions, finished=q.finished, left=q.left())
    return out


class FirstRequest(BaseException):
    pass


class StopOnRequest:
    def respond(self,path,body):
        if path != '/environment/call':
            raise SystemExit('No inference is allowed')
        raise FirstRequest(body['action'])


def emitted(q, method):
    check.OfflineProxy.case = StopOnRequest()
    try:
        method()
    except FirstRequest as stop:
        return stop.args[0]
    assert not q.calls and not any('crash' in e['kind'] for e in q.trace)
    return None


def search_paths(agent):
    out = {}
    for case in ('cart', 'cart_named', 'ask', 'buy', 'refuse', 'primary', 'secondary',
                 'discovery', 'cart_then_alt', 'tight', 'not_cheapest', 'unassigned', 'shared'):
        q, _ = seeded(agent)
        q.max_steps = 60
        q.env.step = 58 if case == 'tight' else 1
        q.brief['pick'] = 'any' if case == 'not_cheapest' else 'cheapest'
        q.roles['search'] = 'Lookup'
        q.schemas = {'Lookup': check.tool('Lookup', query='string')['function']['parameters']}
        # Set the cart role to a different tool unless this case tests a cart mutation.
        if case in ('ask','buy','refuse','cart','cart_named','cart_then_alt'):
            q.roles[case.split('_')[0]] = 'Action'
        if case in ('cart','ask','buy','refuse','cart_then_alt','unassigned'):
            q.schemas['Action'] = check.tool('Action', chosen_id='string', amount_total='integer')['function']['parameters']
        if case in ('cart_named','primary','secondary','tight','not_cheapest'):
            tool = 'Action' if case == 'cart_named' else 'Lookup' if case == 'primary' else 'ByDept'
            q.schemas[tool] = check.tool(tool, category='string', max_price='integer')['function']['parameters']
        if case in ('cart_then_alt','discovery'):
            q.schemas['ByDept'] = check.tool('ByDept', zone='string', price_cap='integer')['function']['parameters']
        if case == 'shared':
            q.roles['search'] = q.roles['cart'] = 'Offers'
            schema = check.tool('Offers',category='string',max_price='integer',mode='string')['function']['parameters']
            schema['properties']['mode']['enum'] = ['browse','add']
            q.schemas = {'Offers':schema}
        out[case] = dict(caps=q.cap_keys('Action'), action=emitted(q, q.first_lines))
    return out


def variants(source):
    old = 'if self.unclear or not self.cart_lines:\n            return None'
    assert source.count(old) == 1
    global_zero = source.replace(old, 'if self.unclear:\n            return None\n        if not self.cart_lines:\n            return 0')
    skip = source.replace('if self.payable is not None and abs(self.cart_total()-self.payable)',
                          'if lines and self.payable is not None and abs(self.cart_total()-self.payable)')
    primary = protect_probes(source).replace("if tool in map(self.roles.get,('cart','ask','buy','refuse')):",
                                            "if tool != self.roles.get('search'):")
    both = protect_dedicated(transform(source))
    assert both == transform(protect_dedicated(source))
    factored,counts = room.factor(both,1)
    assert room.prove(both,factored,counts)
    return dict(v2=source, E=transform(source), P=protect_dedicated(source), EP=both, REP=factored,
                role_only=protect_probes(source),
                global_zero=global_zero, skip_empty=skip, primary_only=primary)


def regression_cases(agent):
    text = StringIO()
    with redirect_stdout(text):
        regression(agent)
    result = json.loads(text.getvalue())
    assert result['passed'] == 62
    return dict(cases=62,digest=sha256(json.dumps(result['cases'],sort_keys=True).encode()).hexdigest())


def main(base, candidate=None):
    if not __debug__:
        raise SystemExit('Assertions required')
    source = (FORK/'agent_v2.py').read_bytes()
    assert sha256(source).hexdigest() == PIN
    os.environ['REPLICA_SHOPPER_SEED'] = '0'
    events = shelf_events(base) if base else []
    work = variants(source.decode())
    if candidate:
        work['integrated'] = candidate.read_text()
    summary = dict(source=PIN, shelf_events=events, arms={})
    WORK.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=WORK) as tmp:
        for name, text in work.items():
            path = Path(tmp)/(name+'.py')
            path.write_text(text)
            agent = load(path)
            row = dict(sha256=agent.source_digest, bytes=path.stat().st_size)
            if name in ('v2','E','P','EP','REP','integrated'):
                row['regression'] = regression_cases(agent)
            if base and 'regression' in row:
                row['empty_reads'] = isolated_reads(agent, base, A)
                row['recorded_probes'] = recorded_probes(agent,base,events,emitted)
                row['sixth_goal'] = sixth_goal(agent,base,emitted)
            if name not in ('primary_only','role_only'):
                row['receipts'] = receipts(agent)
                q,_ = seeded(agent)
                q.cart_lines, q.msg_limit = {}, 3
                q.process = [dict(step='Tell me the total before paying.',when='order',messages=1,reply=False)]
                assert emitted(q, lambda:q.gate('order')) is None
                row['isolated_total_message'] = emitted(q,lambda:q.tell_total(q.process))
            if name not in ('global_zero','skip_empty'):
                row['search'] = search_paths(agent)
            summary['arms'][name] = row
            if name == 'EP':
                q,_ = seeded(agent)
                q.items = [agent.Item('shoe','shoes',1,['fastening: slip-on'])]
                q.full[SKU] = dict(q.rows[SKU],category='shoes',facts={'closure':'slip-on','fastening':'lace-up'})
                before = q.states_needs(SKU,1)
                q.items[0].musts = ['closure: slip-on']
                assert not before and q.states_needs(SKU,1)
                summary['conflicting_fields'] = dict(original=False, renamed=True)
    audit(summary['arms'])
    return compact(summary)


def audit(arms):
    ref, joint = arms['v2'], arms['EP']
    if 'empty_reads' in ref:
        assert ref['empty_reads'] == ['crash']*10 and joint['empty_reads'] == ['empty']*10
        assert ref['recorded_probes'] == ['same edit']*4 and joint['recorded_probes'] == ['no request']*4
    for name in ('v2','E','P','EP','REP','integrated'):
        if name not in arms:
            continue
        row = arms[name]
        for field in ('empty_reads','receipts','isolated_total_message'):
            assert row.get(field) == (ref if name in ('v2','P') else joint).get(field), (name,field)
        for field in ('recorded_probes','search'):
            assert row.get(field) == (ref if name in ('v2','E') else joint).get(field), (name,field)
        assert row.get('sixth_goal') == ref.get('sixth_goal') and row['regression'] == ref['regression']
    for case, r in joint['receipts'].items():
        old = ref['receipts'][case]
        assert old.get('crash') or r == old
        assert r['ready'] == (case in ('new_terms','zero_price','equal_budget'))
        assert r['finished'] == (case in ('zero_price','equal_budget','decline_last_step'))
        assert r['unclear'] == (case in ('nonzero_empty','malformed','stale','partial','price_mismatch'))
        if case in ('empty','already_empty','removed_final','nested','no_total'):
            assert r['total'] is None
    assert not joint['isolated_total_message'] and arms['global_zero']['isolated_total_message']
    assert not arms['skip_empty']['receipts']['nonzero_empty']['unclear']
    for case in ('primary','secondary','discovery','shared','tight','not_cheapest','unassigned'):
        assert joint['search'][case] == ref['search'][case]
    for case in ('cart','cart_named','ask','buy','refuse'):
        assert ref['search'][case]['action'] and not joint['search'][case]['action']
    assert joint['search']['cart_then_alt']['action']['name'] == 'ByDept'
    assert joint['search']['shared']['action']['args']['mode'] == 'browse'
    assert not arms['role_only']['search']['shared']['action']
    assert not arms['primary_only']['search']['secondary']['action']
    assert not arms['primary_only']['search']['discovery']['action']


def compact(summary):
    # Keep the full baseline and the changed fields from each arm.
    arms = summary['arms']
    baseline = arms['v2']
    summary['reference'] = {k:v for k,v in baseline.items() if k not in ('sha256','bytes')}
    for name, row in arms.items():
        out = dict(sha256=row['sha256'],bytes=row['bytes'],tested=[],changes={})
        for field,val in row.items():
            if field in ('sha256','bytes'):
                continue
            out['tested'].append(field)
            if val != baseline[field]:
                if isinstance(val,dict) and isinstance(baseline[field],dict):
                    val = {k:v for k,v in val.items() if v != baseline[field][k]}
                out['changes'][field] = val
        arms[name] = out
    return summary


if __name__ == '__main__':
    data = main(None if sys.argv[1] == '--fixtures' else Path(sys.argv[1]), *map(Path,sys.argv[2:]))
    print(json.dumps(data,indent=2))
