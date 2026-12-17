"""Cross-check both pinned ledgers, then count accepted actions only once."""
import argparse
import ast
from collections import Counter
import json
from pathlib import Path
import re
import runpy

reader = runpy.run_path(str(Path(__file__).with_name('veto.py')))
digest, fp = reader['digest'], reader['fp']


def verify_refresh(source):
    """The inline detail callback must track the exact reviewed dispatch logic."""
    def branch(path):
        tree = ast.parse(path.read_bytes())
        entry, = [node for node in ast.walk(tree) if isinstance(node,ast.If)
                  and 'cart_lines and name in' in ast.unparse(node.test)]
        return ast.unparse(entry)
    observed = branch(Path(__file__).with_name('veto.py'))
    observed = re.sub(r'(?<!\.)\bident\b','i',observed).replace('self.m._words','_words')
    observed = observed.replace('vars(q)','self.__dict__').replace('q.','self.')
    assert observed.replace('replay or', "data.get('replayed') or") == branch(source)


def counts(rows):
    c = Counter(r['grade'] for r in rows)
    return {k:c[k] for k in ('pass','fail','unknown')}


def tag(arms):
    control = set(arms['control'])
    extra = {k:set(v)-control for k,v in arms.items() if k!='control'}
    singles = {k for k,v in extra.items() if k!='combined' and v}
    return {k:('overlap' if control or k!='combined' and len(singles)>1 else 'isolated')
            for k,v in extra.items() if v}


def effect(rows, arm):
    def filtered(label, comparable):
        return counts(r for r in rows if r['effects'].get(arm)==label and r['matched']==comparable)
    isolated = filtered('isolated',True)
    removed = counts(r for r in rows if set(r['arms']['control'])-set(r['arms'][arm]))
    return dict(isolated=isolated, overlap=filtered('overlap',True), removed_all=removed,
                unmatched_isolated=filtered('isolated',False), unmatched_overlap=filtered('overlap',False),
                failure_majority=isolated['fail']>isolated['pass'])


def test_counts():
    def case(base=(), a=(), b=(), both=None):
        return dict(control=base, receipt=base+a, quantity=base+b, combined=base+(a+b if both is None else both))
    assert tag(case()) == {}
    assert tag(case(('x',),('x',))) == {}
    assert tag(case(a=('x',))) == {'receipt':'isolated','combined':'isolated'}
    assert tag(case(b=('x',))) == {'quantity':'isolated','combined':'isolated'}
    assert tag(case(('old',),('x',))) == {'receipt':'overlap','combined':'overlap'}
    assert tag(case(a=('x',),b=('y',))) == {'receipt':'overlap','quantity':'overlap','combined':'isolated'}
    assert tag(case(both=('interaction',))) == {'combined':'isolated'}
    sample = case(a=('x',))
    def row(grade,matched=True):
        return dict(grade=grade,matched=matched,effects=tag(sample),arms=sample)
    result = effect([row('fail'),row('pass'),row('fail',False),row('unknown')],'receipt')
    assert result['isolated']=={'pass':1,'fail':1,'unknown':1}
    assert result['unmatched_isolated']['fail']==1 and not result['failure_majority']
    assert not effect([],'receipt')['failure_majority']
    assert effect([row('fail')],'receipt')['failure_majority']
    class Observed:
        def __init__(self, low, stale, due):
            self.cart_lines = {'a':2}
            self.refresh_failed = {'a':stale, 'b':True}
            self.low, self.due = low, due
        def buy_faults(self):
            return ['earlier blocker']
        def short_stock(self, lines):
            return self.low or any(vars(self).get('refresh_failed', {}).get(i) for i in lines)
        def stock_ready(self):
            return not self.due
        def stock_steps(self):
            return ['verify'] if self.due else []
        def approval_due(self):
            return False
    for mask in range(8):
        flags = [bool(mask & (1<<i)) for i in range(3)]
        source = Observed(*flags)
        state = reader['dispatch'](source,{})
        assert [state[k] for k in ('quantity','refresh','duty')]==flags
        assert state['refresh_seen'] and len(addition(state))==sum(flags)
        assert source.refresh_failed['b'] and not hasattr(source,'proposed_order')


def indexed(group,field):
    rows = group[field]
    result = {fp(r['id']):r for r in rows}
    assert len(result)==len(rows)
    return result


def line(group, item):
    state = group['states'][item['state']]
    assert fp(state)==item['state']
    return set(state['faults']) | (set(item['signals'])-set(state['signals']))


def addition(point):
    return {label for name,label in (('quantity','short_stock'),('refresh','refresh_failed'),
                                     ('duty','stock_ready')) if point[name]}


def purchases(groups, records, pt):
    a,b = records
    assert a['state']==pt['prior'] and b['state']==pt['current']
    assert all(fp(a[k])==fp(b[k]) for k in ('correct','judged','charged','trace','step','prefix',
                                            'retained_sold','cart_matches','event_fault'))
    control, changed = (line(g,x) for g,x in zip(groups,records,strict=True))
    extra = addition(pt['before'])
    return dict(control=control, receipt=changed, quantity=control|(extra & {'short_stock'}),
                refresh=control|(extra & {'refresh_failed'}),
                duty=control|(extra & {'stock_ready'}), combined=changed | addition(pt['after']))


def same_decline(episode):
    declined, = [e for e in episode['repair']['events'] if e.get('outcome')=='declined']
    assert declined['decoded']=='refuse' and not declined['replayed']
    return any(e.get('outcome')=='declined' and not e['replayed'] and all(
        fp(e[k])==fp(declined[k]) for k in ('action','step','prefix','response','decoded','candidate_effect','intent'))
               for e in episode['candidate']['events'])


def outcomes(rows, arms):
    return dict(accepted=counts(rows), paired=counts(r for r in rows if r['matched']),
                unpaired=counts(r for r in rows if not r['matched']),
                control_blocked=counts(r for r in rows if r['arms']['control']),
                multiple_new_checks=counts(r for r in rows if len(set(r['effects'])-{'combined'})>1),
                effects={arm:effect(rows,arm) for arm in arms})


def compare(groups, focused):
    prior, full = groups
    histories = [indexed(g,'episodes_audited') for g in groups]
    orders = [indexed(g,'orders_audited') for g in groups]
    assert set(histories[0])==set(histories[1])==set(focused) and set(orders[0])==set(orders[1])
    for g in groups:
        assert g['first_disagreement'] is None and not g['traffic']['candidate']['checks_differ_from_proposal']
    purchases_seen, closes, observations, changed = [], [], Counter(), Counter()
    for key, entry in focused.items():
        past, now = (d[key] for d in histories)
        assert entry['historical']==fp(now['repair'])
        assert reader['exchange'](past['repair'])==reader['exchange'](now['repair'])
        for a,b in zip(past['repair']['events'],now['repair']['events'],strict=True):
            if 'state' in a:
                observations[a['kind']] += 1
                if a['state']!=b['state']:
                    changed[a['kind']] += 1
        grade,pt = entry['verdict'],entry['point']
        assert grade in ('pass','fail','unknown')
        if key in orders[0]:
            records = [d[key] for d in orders]
            order = records[1]
            assert grade==('unknown' if not order['judged'] else 'pass' if order['correct'] else 'fail')
            arms = purchases(groups, records, pt)
            matched = all(o['parity']=='agree' for o in records)
            target = purchases_seen
        else:
            assert set(pt)=={'control','receipt','closing','combined'}
            arms = pt
            matched = same_decline(past) and same_decline(now)
            target = closes
        target.append(dict(grade=grade, matched=matched, effects=tag(arms), arms=arms))
    stopped = {k for k,r in histories[1].items() if r['candidate']['stop']}
    unmatched = {k for k,r in orders[1].items() if r['parity']=='not_comparable'}
    pairs = [r['point'] for k,r in focused.items() if k in orders[0]]
    return dict(histories=len(focused), preflight_parity=full['preflight_parity'],
                candidate_unscored=len(stopped), unscored_and_incomparable=len(stopped & unmatched),
                observations=dict(observations), changed_snapshots=sum(changed.values()),
                changed_accepted_snapshots=sum(pt['prior']!=pt['current'] for pt in pairs),
                approvals_due=sum(pt['after']['approval_due'] for pt in pairs),
                stock_duties=sum(bool(pt['after']['stock_steps']) for pt in pairs),
                refresh_observed=sum(pt['after']['refresh_seen'] for pt in pairs),
                orders=outcomes(purchases_seen,('receipt','quantity','refresh','duty','combined')),
                declines=outcomes(closes,('receipt','closing','combined')))


def main(args):
    source = args.full.with_name('agent.py')
    assert reader['eligible'](source)==args.pin
    verify_refresh(source)
    old, compact, full = (json.loads(p.read_bytes()) for p in (args.prior,args.observer,args.full))
    assert digest(args.prior)==reader['PRIOR']==compact['reference']
    assert compact['base']==old['proposal']==reader['V13']
    assert digest(Path(__file__).with_name('veto.py'))==compact['reader']
    assert digest(reader['ADAPTER'])==compact['adapter']
    assert compact['candidate']==full['proposal']==args.pin
    assert all(old[k]==full[k] for k in ('inputs','repair','reader','library'))
    assert set(old['groups'])==set(full['groups'])==set(compact['groups'])=={'CE','KL'}
    report = dict(base=compact['base'],candidate=args.pin,repair=old['repair'],release_eligible=False,
                  reference=digest(args.prior),full_sha256=digest(args.full),
                  focused_sha256=digest(args.observer),observer=compact['reader'],adapter=compact['adapter'],groups={})
    for label in ('CE','KL'):
        result = compare([x['groups'][label] for x in (old,full)],compact['groups'][label])
        assert result['histories']==(104 if label=='CE' else 22)
        assert result['orders']['accepted']==(
            {'pass':46,'fail':38,'unknown':3} if label=='CE' else {'pass':11,'fail':11,'unknown':0})
        report['groups'][label] = result
        print(label,result['orders']['accepted'],result['declines']['accepted'])
    with args.output.open('x') as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write('\n')


if __name__=='__main__':
    test_counts()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--self-test',action='store_true')
    parser.add_argument('inputs',nargs='*')
    args = parser.parse_args()
    if args.inputs or not args.self_test:
        if len(args.inputs)!=5:
            parser.error('expected PRIOR.json OBSERVER.json FULL.json SHA OUTPUT.json')
        a,b,c,pin,d = args.inputs
        main(argparse.Namespace(prior=Path(a),observer=Path(b),full=Path(c),pin=pin,output=Path(d)))
