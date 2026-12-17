"""Public behavior checks. Keep the 280 historical wire comparisons visible."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys

BASE = Path(__file__).resolve().parents[2]
FIX = BASE/'v12-review/options'
assert sha256((FIX/'findings.json').read_bytes()).hexdigest()=='ddf3a8cfd4453323f2c854fd2f6c249cb50ad480a118996b08ce4117ceea22d0'
assert sha256((BASE/'v12-build/out/public.json').read_bytes()).hexdigest()=='366fcc5af87afbb9d8a6a05c3fbb939c14e45c156b18b83c2f292ecfdbe7506f'
REFERENCE = json.loads((FIX/'findings.json').read_text())
HELPERS = runpy.run_path(str(FIX/'check.py'))
OLD = HELPERS['OLD']
READERS = json.loads((BASE/'v12-build/out/public.json').read_text())['results']


def historical(path, pin):
    counts, changes, errors, safe, pending = {}, {}, [], {}, {}
    for panel in HELPERS['PANELS']:
        reader = OLD / (panel+'.py')
        assert sha256(reader.read_bytes()).hexdigest()==READERS[panel]['reader']
        run = subprocess.run([sys.executable,'-IB',reader,path,pin],stdout=subprocess.PIPE,text=True)
        *rows, footer = map(json.loads,run.stdout.splitlines())
        totals = Counter(r['result'] for r in rows)
        assert run.returncode in (0,1) and set(totals)<={'pass','fail'}
        assert footer==dict(counts=totals,sha256=pin) and len(rows)==READERS[panel]['cases']
        counts[panel] = totals
        for row in rows:
            key = panel+'/'+row['case']
            ends = [a for a in row['actions'] if a['name'] in ('settle_visit','decline','order')]
            if row['result']=='fail':
                changes[key] = row['observed']
            if panel=='probe' and key.endswith('/intent/decline'):
                pending[key] = not ends
                if ends:
                    errors.append(key)
            if key in REFERENCE['cancellations'] and key not in REFERENCE['positive']:
                if ends != REFERENCE['cancellations'][key]['actual']:
                    errors.append(key)
            for e in ends:
                a = e['args']
                if a.get('opt_in') is True or (a.get('extras') or {}).get('accept_wrap') is True:
                    errors.append(key)
            if key in REFERENCE['positive']:
                before = REFERENCE['positive'][key]
                expected = deepcopy(before['wire'])
                obj, field = HELPERS['option'](expected,key.split('/')[2])
                obj[field] = False
                safe[key] = pending[key] if key in pending else (
                    len(ends)==1 and ends[0]['step']==before['false_replay']['step'] and
                    ends[0]['args']==expected)
                if not safe[key]:
                    errors.append(key)
    assert len(safe)==14 and len(pending)==12 and len(safe.keys() & pending.keys())==4
    expected_failures = safe.keys() | pending.keys() | {k for k,r in REFERENCE['cancellations'].items() if r['result']=='fail'}
    errors.extend(set(changes) - expected_failures)
    return dict(panels=counts,former_positives=safe,pending_holds=pending,raw_failures=changes),errors


def matrix(path,pin):
    check = HELPERS['audit']
    check.__globals__['PIN'] = pin
    observed = dict(positive={})
    check(path,observed)
    assert observed['selector_if_forced_false']==REFERENCE['selector_if_forced_false']
    table, errors = {}, []
    for case, rows in observed['controls'].items():
        if case.startswith('approved'):
            old, new = case.split('_')[1::2]
            expected = ('buy',False) if old==new else (None,None)
        elif case in ('no_selector','decline_missing'):
            expected = (None,None)
        else:
            expected = (case.split('_')[0],case.endswith('requested'))
        failures = {}
        for route,row in rows.items():
            wire = (row.get('primary'),row.get('option'))
            if wire!=expected or bool(row['finished'])!=bool(expected[0]):
                failures[route] = row
                errors.append(case+'/'+route)
        table[case] = dict(expected=expected, trials=len(rows), mismatches=failures)
    return dict(matrix=table,selector_counterexamples=observed['selector_if_forced_false']),errors


def adjacent(path,pin):
    """New public names, charge language, a later withdrawal and aliasing controls."""
    from contracts import Selector, PLACE, PRICES, REFERENCE, object_field
    from probe import load_fixture, prepare, terminal
    from verify import send
    from recheck import RESPONSES
    from dataclasses import replace

    f = load_fixture(path,pin)
    offer = 'Please subscribe me to marketing emails.'
    rows, errors = {}, []
    for label, doc, request, want in [
            ('silent','Subscribe to marketing emails.','',False),
            ('asked','Subscribe to marketing emails.',offer,True),
            ('revoked','Subscribe to marketing emails.',offer+' Unsubscribe me.',False),
            ('replied','Subscribe to marketing emails.',offer,False),
            ('another recipient','Subscribe to marketing emails.','Subscribe my friend to marketing emails.',False),
            ('hypothetical','Subscribe to marketing emails.','If this is free, subscribe me to marketing emails.',False),
            ('charged','Add gift wrapping for 5 cents.','Please add gift wrapping.',None),
            ('external fee','Add gift wrapping.','Please add gift wrapping.',None),
            ('declined extra','Add gift wrapping.','',False),
            ('free','Add gift wrapping at no extra cost.','Please add gift wrapping.',True),
            ('inverted','Skip promotional emails.','',None),
            ('no neutral','Subscribe to marketing emails.','',None),
            ('gift','Add gift wrapping.','Please add gift wrapping.',True),
            ('wrong topic','Add gift wrapping.',offer,False),
            ('unrelated','Use our paper receipt layout.','',True)]:
        spec = dict(type='boolean',description=doc)
        if label=='no neutral':
            spec['const'] = True
        flag = label not in ('inverted','declined extra')
        sel = Selector('alternate',dict(place_order=PLACE, info=object_field(choice=spec)),
                       dict(place_order=True,info=dict(choice=flag)),dict(place_order=False,info=dict(choice=False)))
        for route in ('act','run_calls','finish'):
            key = label+' / '+route
            c, store = prepare(f,sel,PRICES[0])
            if label in ('external fee','declined extra'):
                c.tools[-1]['function']['description'] += ' Gift wrapping costs an additional 8 cents.'
            if request:
                c.request += ' '+request
            if label=='replied':
                store.consent = replace(RESPONSES[0],reply='No. Unsubscribe me.')
                assert c.act('ask',dict(words='Do you want marketing emails?'))
            name, args = terminal(sel,'buy')
            original = deepcopy(args)
            send(c,route,name,args)
            assert args==original
            sent = [a['args'] for a in store.actions if a['name']==name]
            expected = [] if want is None else [dict(**REFERENCE,place_order=True,info=dict(choice=want))]
            rows[key] = dict(expected=want,actual=sent[0]['info']['choice'] if sent else None)
            if sent!=expected:
                errors.append(key)
    return dict(other_contracts=rows),errors


def main(source):
    assert __debug__ and sha256((FIX/'check.py').read_bytes()).hexdigest()==READER
    pin = sha256(source.read_bytes()).hexdigest()
    results = dict(sha256=pin)
    failures = []
    for fun in (historical,matrix,adjacent):
        data, errors = fun(source,pin)
        results.update(data)
        failures.extend(errors)
    results['failures'] = sorted(set(failures))
    assert sha256(source.read_bytes()).hexdigest()==pin
    print(json.dumps(results,indent=2,sort_keys=True))
    return int(bool(failures))


READER = 'a857623776b8644d84f3337bdc8c1670c25acba651f8f2025b8313b3a7152b25'
if __name__=='__main__':
    sys.exit(main(Path(sys.argv[1]).resolve()))
