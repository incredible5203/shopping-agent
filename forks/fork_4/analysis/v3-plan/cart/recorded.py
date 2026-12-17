"""Read-only evidence from recorded store actions and sanitized trace fields."""
import json

import r20_replica_world as rw
from replica_basket import ReplicaBasket
from offline import check
from types import SimpleNamespace


def read(path):
    return json.loads(path.read_bytes())


def world(log):
    tasks = log['task'].split('+')
    if len(tasks) == 1:
        return rw.ReplicaWorld(tasks[0],variants=log['variants'])
    return ReplicaBasket(tasks,variants=log['variants'])


def isolated_reads(agent, base, analysis):
    class Receipt:
        def respond(self,path,body):
            if path != '/environment/call' or body != expected or self.used:
                raise SystemExit('Mismatched or additional request')
            self.used = True
            return SimpleNamespace(error=None,data=dict(step=step,observation=observation,finished=False))

    reference = read(analysis/'v2-eval/fault/result.json')
    result = []
    for case in reference['matched_reads']:
        step = case['step']
        folder = base/case['cell']
        file = 'X0-'+case['task']+'.json'
        log, events = read(folder/'worlds'/file), read(folder/'events'/file)
        action = log['calls'][step-1]
        observation = log['canonical_observations'][step-1]
        assert action == dict(name='trolley_contents',args={}) and observation == reference['receipt']
        problem = world(log).episode()
        expected = dict(problem['environment']['binding'],step=step,action=action)
        check.OfflineProxy.case = transport = Receipt()
        transport.used = False
        q = agent.Heron(problem)
        q.brief = next(e['brief'] for e in events if e['kind']=='brief')
        q.roles, q.env.step = q.brief['roles'], step-1
        try:
            q.act(action['name'], action['args'])
        except TypeError as exc:
            assert 'TypeError: '+str(exc) == reference['exception']
            result.append('crash')
        else:
            assert not q.cart_lines and not q.unclear and q.cart_total() is None and not q.basket_ok()
            result.append('empty')
        assert transport.used and not q.calls and q.step == step
    return result


def shelf_events(base):
    out = []
    for file in sorted(base.glob('*-v[02]-s0/events/*.json')):
        events = read(file)
        for i,event in enumerate(events):
            if event['kind'] != 'shelf_probe':
                continue
            calls = next(e['steps'] for e in events if e['kind']=='calls')
            log = read(file.parents[1]/'worlds'/file.name)
            turn = next(e for e in reversed(events[:i]) if e['kind']=='turn')
            matches = [(j,action) for j,action in enumerate(log['calls'],1)
                       if action['name'] == event['tool'] and event['arg'] in action['args']
                       and log['canonical_observations'][j-1].get('issue') == 'no article has that id'
                       and any(s[0] == j and turn['at'] <= s[1] <= event['at'] for s in calls)]
            (step, action), = matches
            assert not any(c['name']==action['name'] and json.loads(c['arguments']) == action['args']
                           for c in turn['calls'])
            first = next(e for e in events if e['kind']=='brief')
            assert first['brief']['roles']['cart'] == event['tool']
            out.append(dict(cell=file.parents[1].name,task=log['task'],step=step,
                            quantity=action['args']['AmountTotal'],termination=log['termination_code']))
    return out


def seeded_context(agent, folder, task, step):
    """No agent transcript. Seed parsed items and fold listing records and cart receipts into a fresh state."""
    file = 'X0-'+task+'.json'
    log, events = read(folder/'worlds'/file), read(folder/'events'/file)
    local = world(log)
    assert log['contract_style'] == local.contract_style == 'B'
    q = agent.Heron(local.episode())
    br = next(e['brief'] for e in events if e['kind']=='brief')
    q.brief, q.roles = br, {k:v for k,v in br['roles'].items() if v in q.schemas}
    q.bind_fits(br,q.read_items(br))
    q.read_limits(br)
    q.shapes = {e['tool']:e['shape'] for e in events if e['kind']=='shape'}
    shape = q.shapes[q.roles['search']]
    q.price_key, q.stock_key = shape['price'], shape['stock']
    for i,(action,c,obs) in enumerate(zip(log['calls'],log['canonical_calls'],log['canonical_observations'],strict=True),1):
        if i > step:
            break
        q.env.step = i
        local.calls = log['calls'][:i]
        tool, name = action['name'], c['name']
        if name in ('find_goods','detail_product','contrast_products'):
            q.absorb(q.unspelled(tool,local.wrap(local.present(name,obs))))
            if name != 'find_goods':
                q.opened.update(q.full)
        if name == 'put_quantity':
            if 'id' in obs:
                row = q.rows[obs['id']]
                local.trolley[:] = [r for r in local.trolley if r['id'] != obs['id']]
                if obs['qty']:
                    local.trolley.append(dict(obs,price=row[q.price_key],name=row['item_label']))
            seen = q.unspelled(tool,local.wrap(local.present(name,obs)))
            q.basket_effect(tool,action['args'],dict(observation=seen,step=i))
    return q,log,events


def recorded_probes(agent,base,events,emitted):
    results = []
    for hit in events:
        if '-v2-' not in hit['cell']:
            continue
        q,log,_ = seeded_context(agent,base/hit['cell'],hit['task'],hit['step']-1)
        request = emitted(q,q.first_lines)
        if request is not None:
            assert request == log['calls'][hit['step']-1]
        results.append('same edit' if request else 'no request')
    return results


def sixth_goal(agent,base,emitted):
    folder = base/'K6-v2-s0'
    task = next((folder/'events').glob('X0-t-a38af7fbd2+*.json')).stem[3:]
    q,log,events = seeded_context(agent,folder,task,110)
    leads = next(e['got']['fits']['6'] for e in events if e['kind']=='audit')
    assert all(i in q.full for i in leads) and q.missing_items() == [6] and not q.bound
    assert q.stated_fit(6,q.cart_lines) is None and not q.fill_short_cart()
    assert not q.calls and q.unclear
    q.unclear = False
    assert q.stated_fit(6,q.cart_lines) is None and not q.fill_short_cart()
    statuses = [q.hr_line_report(i,6)[0][2] for i in leads]
    assert statuses == ['other']*3
    assert all(agent._fact_block(q.full[i])['closure'] == 'slip-on' for i in leads)
    assert q.items[5].musts == ['fastening: slip-on']
    # One isolated wording change. Stop at the first new action, even if it is an edit rather than a checkout.
    q.items[5].musts = ['closure: slip-on']
    accepted = [i for i in leads if q.states_needs(i,6)]
    pick = q.stated_fit(6,q.cart_lines)
    assert pick in accepted and q.price_of(pick) == 107
    request = emitted(q,q.fill_short_cart)
    assert request == dict(name=q.roles['cart'],args=dict(ChosenListingId=pick,AmountTotal=1))
    v0 = read(base/'K6-v0-s0/worlds'/('X0-'+task+'.json'))
    earlier = next(i['id'] for i in v0['orders'][0]['lines'] if i['id'] in leads)
    seen = [i for i,obs in enumerate(log['canonical_observations'],1) if earlier in str(obs)]
    return dict(lines=len(q.cart_lines), held_cents=q.cart_total(), budget=q.budget,
                earlier_id=earlier, observed_at=seen, audit_candidates=len(leads), verdicts=statuses,
                pick_original=None, pick_after_uncertainty_cleared=None,
                after_property_rename=dict(accepted=len(accepted), attempted=pick, cents=q.price_of(pick)))
