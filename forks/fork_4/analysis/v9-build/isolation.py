"""Show which v9 checks change each dispatch and which require two checks together."""
import json
from pathlib import Path
import runpy
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from controls import LAB, FILES, CONTROL, builder, plan, v
import discriminate as d
import holds

# A case with more than one component requires all listed components to block.
PROBES = {
    'wrong_step': ('U', 'standard', 'flag', dict(reported=4)),
    'pending_refresh': ('P', 'standard', 'progress', dict(refresh='twice')),
    'short': ('W', 'short', 'ban', {}),
    'phrase': ('C', 'compound', 'withdrawn', {}),
    'direct_stop': ('D', 'standard', 'direct', {}),
    'neutral_exit': ('D', 'standard', 'acknowledge', {}),
    'earlier_terms': ('K', 'standard', 'contract', {}),
    'fee': ('H', 'limited', 'limited', {}),
    'short_step': ('WU', 'short', 'higher', dict(reported='3')),
    'phrase_refresh': ('CP', 'sure', 'text', dict(refresh='same')),
    'short_stop': ('WD', 'short', 'direct', {}),
    'phrase_ack': ('CD', 'compound', 'acknowledge', {}),
}
PROTECTED = {
    'invited': ('standard', 'invited', {}),
    'explicit_poll': ('short', 'poll', {}),
    'rejection_after_edit': ('standard', 'flag', dict(refresh='renew')),
    'zero_cost': ('limited', 'zero', {}),
    'withdrawn_ban': ('standard', 'withdrawn_stop', {}),
    'insufficient_reserve': ('limited', 'success', dict(limit=3)),
    'contradictory': ('contradiction', 'success', {}),
    'exact_price': ('exact', 'success', {}),
    'below_ceiling': ('limited', 'success', {}),
    'ceiling_equality': ('equal', 'success', {}),
}


def observe(file):
    agent = d.f.load(file)
    assert Path(agent.__file__).samefile(file)
    results = {}
    original = d.f.Shop.respond
    def with_terms(shop, path, body):
        result = original(shop, path, body)
        if path == '/environment/call' and len(shop.steps) == 1:
            result.data['terms'] = holds.RISK
        return result
    with patch.dict(d.OUTCOMES, {k: entry[1] for k, entry in holds.CASES.items()}):
        for key, (_, answer, outcome, kwargs) in PROBES.items():
            dispatch = with_terms if key == 'earlier_terms' else original
            with patch.object(d.f.Shop, 'respond', dispatch):
                results[key] = d.entry(agent, answer, outcome, **kwargs)
        for key, (answer, outcome, kwargs) in PROTECTED.items():
            results[key] = d.entry(agent, answer, outcome, **kwargs)
    return results


def describe(row):
    return [action['name'] for action in row['wire']] + row['attempted']


def run():
    assert CONTROL.read_bytes() == v.base().encode()
    for path in FILES.values():
        builder.actual(path)
    LAB.mkdir(exist_ok=True, parents=True)
    records = {}
    info = {}
    with tempfile.TemporaryDirectory(dir=LAB) as tmp:
        folder = Path(tmp)
        # G contains the direct warning D and the earlier contract check K.
        apply = runpy.run_path(str(v.HERE/'receipt/guarded.py'))['apply']
        contract = folder/'context.py'
        contract.write_text(apply(v.base(), 'context'))
        paths = dict(base=CONTROL)
        paths.update({k: v.write(k, folder) for k in ('W','C','WC','U','P','UPWC','D','G','H','UPWCG')})
        paths.update(K=contract, **FILES)
        for name, path in paths.items():
            records[name] = observe(path)
            info[name] = v.c.info(path.read_text())
    base = records['base']
    final = records['source']
    assert records['distribution'] == final
    assert all(describe(base[k]).count('pay_now') == 2 for k in ('invited','explicit_poll','rejection_after_edit'))
    assert all('pay_now' not in describe(base[k]) for k in ('insufficient_reserve','contradictory','ceiling_equality'))
    for k in ('exact_price', 'below_ceiling'):
        assert describe(base[k]).count('pay_now') == 1 and base[k]['finished']
    changes = {}
    for key, (needs, _, _, _) in PROBES.items():
        before, after = base[key], final[key]
        assert before['wire'][:3] == after['wire'][:3] and after['calls'] <= before['calls'], key
        old, new = describe(before), describe(after)
        assert old != new and new.count('pay_now') == 1, (key, old, new)
        if key in ('neutral_exit','phrase_ack'):
            assert new[-1] == 'skip_sale' and after['finished']
        if key in ('wrong_step','short_step','fee','direct_stop','earlier_terms','short_stop'):
            assert after['state'][-1]['held'] and not after['finished']
        changes[key] = dict(requires=needs, before=old, after=new, calls=[before['calls'],after['calls']])
    for name, rows in records.items():
        parts = plan.ARM if name in FILES else '' if name == 'base' else name
        parts = set(parts.replace('G','DK'))
        for key, expected in base.items():
            assert rows[key]['wire'][:3] == expected['wire'][:3], (name, key)
            if key in PROTECTED:
                assert rows[key] == expected, (name,key)
            else:
                required = set(PROBES[key][0])
                ref = final[key] if required <= parts else expected
                # A partial treatment can mark a first response without changing dispatch.
                for field in ('wire','attempted','calls','finished'):
                    assert rows[key][field] == ref[field], (name,key,field,rows[key],ref)
        info[name].update(digest=d.digest(rows), changed_dispatches=sum(
            describe(row) != describe(base[key]) for key, row in rows.items()))
    return dict(arms=info, changes=changes, protected=sorted(PROTECTED))


if __name__ == '__main__':
    print(json.dumps(run(), sort_keys=True, indent=2))
