"""Verify the exposure accounting and cross-check a fresh v10-style full audit."""
import argparse
from collections import Counter
import json
from pathlib import Path
import runpy

reader = runpy.run_path(str(Path(__file__).with_name('veto.py')))
exposure = reader['exposure']


def test_exposure():
    def classify(existing=(), b=(), e=(), both=None):
        return exposure(dict(control=existing, B=existing+b, E=existing+e,
                             BE=existing+(b+e if both is None else both)))
    assert classify() == {}
    assert classify(('stock',), ('stock',)) == {}
    assert classify(b=('color',)) == {'B':'isolated','BE':'isolated'}
    assert classify(e=('price',)) == {'E':'isolated','BE':'isolated'}
    assert classify(('stock',), ('color',)) == {'B':'overlap','BE':'overlap'}
    assert classify(b=('color',), e=('price',)) == {'B':'overlap','E':'overlap','BE':'isolated'}
    assert classify(both=('interaction',)) == {'BE':'isolated'}


def compare(focused, full):
    assert focused['candidate']==full['proposal'] and full['repair']==reader['archive']['BASE']
    report = dict(candidate=focused['candidate'], base=focused['base'], reference=focused['reference'],
                  repair=full['repair'], groups={}, release_eligible=False)
    for label, group in full['groups'].items():
        rows = focused['groups'][label]
        assert group['first_disagreement'] is None and not group['traffic']['candidate']['checks_differ_from_proposal']
        assert len(group['episodes_audited'])==rows['episodes']
        orders = {r['id']:r for r in group['orders_audited']}
        assert set(orders)=={r['id'] for r in rows['accepted']}
        parity = Counter()
        for row in rows['accepted']:
            order = orders[row['id']]
            assert order['state']==row['full_state']
            assert all(order[k]==row[k] for k in ('step', 'prefix', 'charged'))
            assert row['verdict']==('unknown' if not order['judged'] else 'pass' if order['correct'] else 'fail')
            parity[order['parity']] += 1
        unscored = {r['id'] for r in group['episodes_audited'] if r['candidate']['stop']}
        unmatched = {r['id'] for r in orders.values() if r['parity']=='not_comparable'}
        print(label,dict(parity), 'unscored',len(unscored), 'intersection',len(unscored & unmatched))
        assert parity==({'agree':60,'not_comparable':27} if label=='CE' else {'agree':22})
        assert (len(unscored),len(unscored & unmatched))==((25,24) if label=='CE' else (0,0))
        report['groups'][label] = dict(episodes=rows['episodes'], orders=rows['orders'],
            matching_accepted_states=len(orders), accepted_preflights=dict(parity), unscored=len(unscored),
            unscored_and_incomparable=len(unscored & unmatched), observations=rows['observations'],
            changed_observations=len(rows['changes']), effects=rows['effects'])
    return report


if __name__=='__main__':
    test_exposure()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('ledgers', nargs='*', type=Path)
    parser.add_argument('--summary', type=Path)
    args = parser.parse_args()
    if args.ledgers or args.summary:
        assert len(args.ledgers)==2
        report = compare(*(json.loads(path.read_bytes()) for path in args.ledgers))
        if args.summary:
            report['focused_sha256'], report['full_sha256'] = map(reader['digest'],args.ledgers)
            with args.summary.open('x') as out:
                json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
                out.write('\n')
