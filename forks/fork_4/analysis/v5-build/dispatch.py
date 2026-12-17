"""Trace W on the real source and distribution. Offline CPython 3.12, assertions enabled."""
from collections import Counter
import dis
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from stages import (APPROVAL as PLAN_COMMIT, SOURCE as SOURCE_COMMIT, PIN as V5,
                    INITIAL, INITIAL_SOURCE, FORK, PLAN, committed, v)

STOCK = PLAN / 'stock'
BASE, V4 = v.BUILD, v.PIN


def digest(value, escaped=False):
    return sha256(json.dumps(value, sort_keys=True, ensure_ascii=escaped).encode()).hexdigest()


def trace_entry(a, renewal):
    # The plan's actual() records Runtime.blocked calls. Separately count individual
    # field writes and reads, including the comparison that short-circuits checkout.
    code = a.Runtime.act.__code__
    init = a.CatalogNotes._state.__code__
    locations = {}
    sites = {}
    for fn, names in ((init, ['initialize']), (code, ['check', 'reset', 'capture'])):
        access = [i for i in dis.get_instructions(fn) if i.argval == 'stale_order']
        for op, name in zip(access, names, strict=True):
            assert op.opname == ('LOAD_ATTR' if name == 'check' else 'STORE_ATTR')
            locations[(fn, op.offset)] = name
            sites[name] = dict(function=fn.co_qualname, line=op.positions.lineno)
    timelines = []

    def observe(fn, offset):
        name = locations.get((fn, offset))
        if name == 'initialize':
            timelines.append([])
        if name:
            timelines[-1].append(name)

    mon = sys.monitoring
    event, tool = mon.events.INSTRUCTION, mon.COVERAGE_ID
    mon.use_tool_id(tool, 'stock dispatch')
    try:
        mon.register_callback(tool, event, observe)
        for fn in (code, init):
            mon.set_local_events(tool, fn, event)
        actual = renewal['actual'](a)
    finally:
        for fn in (code, init):
            mon.set_local_events(tool, fn, 0)
        mon.register_callback(tool, event, None)
        mon.free_tool_id(tool)
    captured = []
    counts = Counter()
    for (name, row), timeline in zip(actual['rows'].items(), timelines, strict=True):
        counts.update(timeline)
        if 'capture' in timeline:
            captured.append(name)
        assert timeline.count('reset') == len(row['wire'])
        assert timeline.count('capture') == int(row['wire'][-1] == 'skip_sale')
        assert timeline.count('check') == 2
        if 'capture' in timeline:
            assert timeline[-3:] == ['capture', 'check', 'reset']
    assert [r['episode'] for r in actual['blocked']] == captured
    assert len(captured) == 16 and len(timelines) == 32
    return actual, dict(sites=sites, counts=dict(counts), captured=captured,
        examples={name:dict(instructions=timeline, **row)
                  for (name,row),timeline in zip(actual['rows'].items(),timelines,strict=True)
                  if name in ('replace_1_5','sold_0_1','temporary_1_5','valid_0_1')})


def transitions(a, review):
    # Contrast a rejected local request with real inspection. A positive row alone
    # is not evidence that the earlier shortage was corrected.
    outcomes = {}
    for case in ('duplicate','local_rejection','reserved','withdrawn','plain_read','zero'):
        a.time, a._PACE.at = review.Clock(), 0
        q, shop = review.seed(a, [], require=False, messages=0, steps=6)
        q.no_credit = True
        item = review.ITEM
        original = shop.respond
        calls = []

        def hold():
            return getattr(q, 'stale_order', None) == q.cart_lines

        def respond(path, body):
            calls.append(hold())
            out = original(path, body)
            if len(shop.wire) == 1:
                note = 'One of your selected items has sold out.'
                if case == 'reserved':
                    note += ' Your allocation is confirmed. Please retry.'
                out.data.update(finished=False, observation=dict(ok=False, notice=note))
            if body.get('action', {}).get('name') == 'inspect':
                obs = dict(q.rows[item], stock=0 if case == 'zero' else 2)
                if case == 'withdrawn':
                    obs['notice'] = 'The shortage report is withdrawn. Your unit is reserved. Please resubmit.'
                out.data.update(observation=obs)
            return out

        shop.respond = respond
        assert not q.act('checkout', {})['finished']
        at_refusal = hold()
        if case == 'local_rejection':
            q.act('ask', dict(message='Could you clarify the color?'))
            assert len(shop.wire) == 1 and q.block_reason == 'message unavailable'
        if case in ('withdrawn','plain_read','zero'):
            q.act('inspect', dict(sku=item))
        before_retry = hold()
        q.act('checkout', {})
        sent = sum(n=='checkout' for n,_ in shop.wire) == 2
        assert not shop.model and not q.msg_used and q.left() >= 0 and not any(calls)
        assert not any(t['kind']=='crash' for t in q.trace)
        outcomes[case] = dict(hold_after_refusal=at_refusal, hold_before_retry=before_retry,
            authorized=case in ('reserved','withdrawn'), sent=sent, wire=shop.wire,
            finished=q.finished, reason=q.block_reason)
    return outcomes


def examine(path, arm, renewal, cross, integrated, planned):
    pin = V4 if arm == 'v4' else V5
    assert sha256(path.read_bytes()).hexdigest() == pin
    review = renewal['review']
    a = review.load(path)
    assert a.source_digest == pin and Path(a.__file__).samefile(path)
    assert Path(a.Runtime.act.__code__.co_filename).samefile(path)
    if arm == 'v4':
        entry, executed = renewal['actual'](a), {}
    else:
        entry, executed = trace_entry(a, renewal)
    assert entry == planned[arm]['entry']
    rows = renewal['exercise'](a)
    expected = dict(planned['v4']['renewal']['changed'])
    expected.update(planned[arm]['renewal']['changed'])
    assert rows == expected
    a.time = cross['clock']()
    actions = cross['run'](a)
    assert digest(actions) == integrated[arm]['cross_digest']
    states = transitions(a, review)
    groups = cross['probe']['exercise'](path)
    stock = integrated[arm]['stock']
    for group, records in groups.items():
        assert digest(records, True) == stock['groups'][group]['digest']
    assert sum(map(len,groups.values())) == 173
    assert sum(row['ok'] for g in groups.values() for row in g.values()) == stock['passed']
    assert sha256(path.read_bytes()).hexdigest() == pin
    return dict(sha256=pin, entry=dict(episodes=len(entry['rows']), passed=entry['passed'],
        finished=sum(r['finished'] for r in entry['rows'].values()), requests=entry['requests'],
        actions=sum(len(r['wire']) for r in entry['rows'].values()),
        contacts=sum(len(r['messages']) for r in entry['rows'].values()),
        digest=digest(entry), vetoes=entry['blocked'], trace=executed),
        renewal=dict(cases=len(rows), passed=sum(r['passed'] for r in rows.values()),
            residual=sorted(k for k,r in rows.items() if not r['passed']), digest=digest(rows)),
        cross=dict(cases=len(actions), passed=sum(r['ok'] for r in actions.values()),
            residual=sorted(k for k,r in actions.items() if not r['ok']), digest=digest(actions)),
        stock=dict(cases=173, passed=stock['passed'], digest=digest(groups)), transitions=states)


def run():
    assert __debug__
    for path in [STOCK/(s+'.py') for s in ('renewal','entry','cross','probe')] + [
            STOCK/'renewal.json', PLAN/'integrated.json']:
        assert path.read_bytes() == committed(PLAN_COMMIT,path)
    renewal = runpy.run_path(str(STOCK/'renewal.py'))
    cross = runpy.run_path(str(STOCK/'cross.py'))
    integrated = json.loads((PLAN/'integrated.json').read_bytes())
    planned = json.loads((STOCK/'renewal.json').read_bytes())
    source, dist = FORK/'agent.py', FORK/'dist/agent.py'
    baseline = committed(BASE,source)
    assert baseline == committed(BASE,dist)
    assert committed(SOURCE_COMMIT, source) == source.read_bytes() == dist.read_bytes()
    scratch = Path('/tmp/oro-f4-v1')
    scratch.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=scratch) as folder:
        control = Path(folder)/'control.py'
        control.write_bytes(baseline)
        ref = examine(control,'v4',renewal,cross,integrated,planned)
    actual = examine(source,'LWGV',renewal,cross,integrated,planned)
    artifact = examine(dist,'LWGV',renewal,cross,integrated,planned)
    assert actual == artifact
    # The receipt correction touches a separate gate. Compare these measured
    # dispatch traces, including delayed-retry failures, against the first build.
    previous = json.loads((HERE/'initial/dispatch.json').read_bytes())
    assert previous['source_commit'] == INITIAL_SOURCE and previous['artifact_sha256'] == INITIAL
    assert previous['candidate'] == dict(actual, sha256=INITIAL) and previous['v4'] == ref
    for name,row in actual['transitions'].items():
        old = ref['transitions'][name]
        assert row['hold_after_refusal'] == (name!='reserved')
        assert row['hold_before_retry'] == (name in ('duplicate','local_rejection'))
        if row['hold_before_retry']:
            assert old['sent'] and not row['sent'] and row['reason']=='order not verified'
        else:
            assert row['wire'] == old['wire'] and row['sent']==old['sent']==(name!='zero')
    assert [actual[k]['passed'] for k in ('stock','cross','renewal','entry')] == [129,17,33,32]
    assert [ref[k]['passed'] for k in ('stock','cross','renewal','entry')] == [103,16,32,16]
    assert all(actual['entry'][k] == ref['entry'][k] for k in ('requests','contacts','actions','finished'))
    assert len(actual['entry']['vetoes']) == 16 and not ref['entry']['vetoes']
    return dict(source_commit=SOURCE_COMMIT, baseline_commit=BASE, plan_commit=PLAN_COMMIT, source_equals_distribution=True,
        artifact_sha256=artifact['sha256'], source_digest=digest(actual), distribution_digest=digest(artifact),
        v4=ref, candidate=actual)


if __name__ == '__main__':
    print(json.dumps(run(), sort_keys=True, indent=2))
