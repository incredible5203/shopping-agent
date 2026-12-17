"""Factorial D20 audit on accepted repair orders. Run with -IB from private/oro."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parents[2]
READER = ROOT/'v10-build/audit.py'
V12 = '9d25be4e87055de8fbfaeebe67ef9d781946498ba7d52d0b981d1a44b7b93bb3'
REFERENCE = '23d3c7a78964addc690ee52c1c55080e10e653164bd05981e3508eb4c23de605'
assert __debug__ and sha256(READER.read_bytes()).hexdigest() == 'e8ad1e8009df29118ff1b805f04c095ac58d9be55686b3eda884775b2e823f34'
audit = runpy.run_path(str(READER))
archive = audit['A']
digest, fp = audit['digest'], audit['fp']
eligible = runpy.run_path(str(ROOT/'v12-build/history.py'))['eligible']
ARMS = ('control', 'B', 'E', 'BE')


def play(job):
    """Only alter the detached observer. The original controller owns every action."""
    key, arm, base, candidate, pin = job
    scope = audit['run_cell'].__globals__
    install = scope['install']

    def detached(player, source, role):
        stub = player['stub']
        stub.AGENT = base
        previous, _ = stub.load()

        class Shadow(audit['Audit']):
            def __init__(self, *args):
                super().__init__(*args)
                assert self.m.Cairn is not previous.Cairn and type(self.base) is not self.m.Cairn
                overrides = {}
                if 'B' not in arm:
                    overrides['allocation_faults'] = previous.Cairn.allocation_faults
                if 'E' not in arm:
                    overrides['record_refusal'] = previous.Cairn.record_refusal
                self.q.__class__ = type('Observation', (type(self.q),), overrides)
                for flag, method in (('B','allocation_faults'), ('E','record_refusal')):
                    expected = self.m if flag in arm else previous
                    assert getattr(self.q,method).__func__ is getattr(expected.Cairn,method)

        scope['Audit'] = Shadow
        install(player, source, role)

    try:
        scope['install'] = detached
        rows = audit['run_cell']((key, 'repair', candidate, pin))
        assert not any('error' in row for row in rows), [r.get('error') for r in rows if 'error' in r]
        return rows
    finally:
        scope.update(install=install, Audit=audit['Audit'])


def chronology(item):
    # Decision-state hashes differ across interventions. Keep every typed action,
    # prefix, observed check, message, read, response, order, amount and verdict.
    return dict(item, events=[{k:v for k,v in e.items() if k != 'state'} for e in item['events']])


def exposure(faults):
    """An additional reason on an already-vetoed order is an overlap."""
    control = set(faults['control'])
    added = {arm: sorted(set(faults[arm])-control) for arm in ARMS[1:]}
    tags = {}
    for arm, reasons in added.items():
        isolated = not control and (arm == 'BE' or not added['B' if arm == 'E' else 'E'])
        if reasons:
            tags[arm] = 'isolated' if isolated else 'overlap'
    return tags


def summarize(group, rows):
    reference = {r['id']:r for r in group['episodes_audited']}
    orders = {r['id']:r for r in group['orders_audited']}
    assert all(set(entries)==set(reference) for entries in rows.values())
    result, changes = [], []
    observed = Counter()
    for key, record in reference.items():
        for arm in ARMS:
            row = rows[arm][key]
            assert fp(chronology(audit['chronology'](row))) == fp(chronology(record['repair'])), (key, arm)
            assert bool(row['orders']) == (key in orders)
        # Compare the proposed checks as well as accepted orders. Earlier
        # proposals can carry a different warning but never the final grade.
        for index, event in enumerate(rows['control'][key]['events']):
            if 'state' not in event:
                continue
            observed[event['kind']] += 1
            snapshots = {}
            for arm in ARMS:
                row = rows[arm][key]
                state = row['states'][row['events'][index]['state']]
                snapshots[arm] = {k:state[k] for k in ('faults','evidence','due','blocked')}
            if len({fp(value) for value in snapshots.values()})>1:
                changes.append(dict(id=key,step=event['step'],prefix=event['prefix'],
                                    kind=event['kind'],action=event['action'],observed=snapshots))
        if key not in orders:
            continue
        baseline = orders[key]
        reasons = {}
        for arm in ARMS:
            row = rows[arm][key]
            assert all(fp(row[k]) == fp(baseline[k]) for k in
                       ('correct','judged','charged','trace','event_fault','retained_sold','cart_matches'))
            accepted = row['accepted']
            assert all(accepted[k] == baseline[k] for k in ('step', 'prefix'))
            state = row['states'][accepted['state']]
            reasons[arm] = sorted(set(state['faults']) | (set(row['signals']) - set(state['signals'])))
        verdict = 'unknown' if not baseline['judged'] else 'pass' if baseline['correct'] else 'fail'
        result.append(dict(id=key, verdict=verdict, step=baseline['step'], prefix=baseline['prefix'],
                           charged=baseline['charged'], reasons=reasons, exposure=exposure(reasons),
                           v12_parity=baseline['parity'], full_state=rows['BE'][key]['accepted']['state']))

    def graded(subset):
        counts = Counter(x['verdict'] for x in subset)
        return {k:counts[k] for k in ('fail','pass','unknown')}

    stats = {}
    for arm in ARMS[1:]:
        isolated = graded(r for r in result if r['exposure'].get(arm)=='isolated')
        stats[arm] = dict(isolated=isolated, overlap=graded(r for r in result if r['exposure'].get(arm)=='overlap'),
                          removed=graded(r for r in result if set(r['reasons']['control'])-set(r['reasons'][arm])),
                          failure_majority=isolated['fail']>isolated['pass'])
    return dict(episodes=len(reference), orders=graded(result), effects=stats, accepted=result,
                observations=dict(observed), changes=changes)


def main(args):
    assert digest(args.base)==V12 and eligible(args.candidate)==args.pin
    assert digest(args.reference)==REFERENCE
    prior = json.loads(args.reference.read_bytes())
    assert prior['proposal']==V12 and digest(audit['REPAIR'])==prior['repair']==archive['BASE']
    assert all(digest(k)==v for k,v in archive['INPUTS'].items())
    ce, kl = (runpy.run_path(str(archive[k])) for k in ('CE','KL'))
    assert prior['inputs']=={**ce['HASHES'], **kl['verify_inputs']()[1]}
    assert not args.output.resolve().is_relative_to(kl['PAID']) and not args.output.exists()
    jobs = [(k, arm, args.base, args.candidate, args.pin) for arm in ARMS for k in [*ce['HASHES'],'KL']]
    groups = {label:{arm:{} for arm in ARMS} for label in ('CE','KL')}
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        for (key,arm,*_), rows in zip(jobs,pool.map(play,jobs),strict=True):
            dest = groups['KL' if key=='KL' else 'CE'][arm]
            for row in rows:
                assert row['id'] not in dest
                dest[row['id']] = row
            print(key,arm,len(rows),flush=True)
    summary = {k:summarize(prior['groups'][k],rows) for k,rows in groups.items()}
    assert digest(args.base)==V12 and eligible(args.candidate)==args.pin
    assert digest(args.reference)==REFERENCE and prior['inputs']=={**ce['HASHES'], **kl['verify_inputs']()[1]}
    result = dict(candidate=args.pin, base=V12, reference=REFERENCE, groups=summary, release_eligible=False)
    for k,item in summary.items():
        print(k,item['effects'])
    with args.output.open('x') as out:
        json.dump(result,out,sort_keys=True,indent=2,allow_nan=False)
        out.write('\n')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('base','reference','candidate','pin','output'):
        parser.add_argument(name,type=str if name=='pin' else Path)
    parser.add_argument('--jobs',type=int,default=5)
    main(parser.parse_args())
