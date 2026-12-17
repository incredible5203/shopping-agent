"""Reproduce the individual treatment arms and cross missing steps with subsequent edits."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import builder
from builder import CONTROL, FILES, plan, v
sys.path.insert(0, str(v.HERE))
import probes as p

ARMS = {
    'base':'typed', 'K':'typed', 'N':'scope', 'KN':'typed', 'F':'untyped', 'A':'scope',
    'FA':'untyped', 'NFA':'typed', 'J':'clock', 'Y':'clock', 'V':'clock',
    'source':'typed', 'distribution':'typed',
}


def crossed(agent):
    # The 406 cases vary these factors separately. Here the receipt loses its step
    # before one or two real edits are sent from a prescribed continuation.
    evaluate = p.d.f.Shop.evaluate
    def missing(shop, *args, **kwargs):
        original = shop.respond
        def respond(path, body):
            result = original(path, body)
            if path=='/environment/call' and len(shop.steps)==3:
                assert result.data.pop('step')==3
            return result
        with patch.object(shop, 'respond', respond):
            return evaluate(shop, *args, **kwargs)
    rows = {}
    with patch.object(p.d.f.Shop, 'evaluate', missing), patch.dict(p.d.OUTCOMES, p.RECEIPTS):
        for reply in ('standard','short','compound'):
            for edit in ('same','twice','renew'):
                for notice in ('ban','no_retry','declined','flag','progress','invited','poll','retracted'):
                    key = (reply,edit,notice)
                    rows[key] = p.d.entry(agent, reply, notice, refresh=edit)
    return rows


def grade(label, rows, previous):
    assert len(rows)==len(previous)==72
    result = Counter()
    for key, row in rows.items():
        _, edit, notice = key
        old = previous[key]
        actions = [item['name'] for item in row['wire']]
        assert row['wire'][:3]==old['wire'][:3] and row['calls']<=old['calls']
        assert actions[:3]==['set_bag','contact_shopper','pay_now']
        assert actions.count('set_bag') == (3 if edit=='twice' else 2)
        assert not row['attempted'] and not row['finished']
        # All v9 controls resubmit after an edit. A renewal explicitly certifies
        # rejection without a charge and invites resubmission.
        assert old['wire'][-1]==dict(name='pay_now',args={})
        invited = edit=='renew' or notice in ('invited','poll','retracted')
        suppressed = actions[-1]!='pay_now'
        assert row['wire']==(old['wire'][:-1] if suppressed else old['wire'])
        if invited:
            assert not suppressed
            result['permitted_preserved'] += 1
        else:
            result['suppressed' if suppressed else 'adverse_repeat'] += 1
        if suppressed:
            result['pending' if notice in ('flag','progress') else 'prohibition'] += 1
    assert result['permitted_preserved']==42
    expected = (12 if 'K' in label else 0) + (18 if 'K' in label and 'N' in label else 0)
    assert result['suppressed']==expected, (label,result)
    return dict(observations=72, digest=p.d.digest(list(rows.values())), **result)


def measure(label,path):
    arm = plan.ARM if label in FILES else label
    with patch.object(v, 'write', {arm:path}.__getitem__):
        rows = p.measure(arm)
    grid = None
    if label not in ('J','Y','V'):
        agent = p.d.f.load(path)
        assert path.samefile(agent.__file__) and agent.source_digest==v.c.info(v.variant(arm))['sha256']
        grid = crossed(agent)
    return rows,grid


def run():
    builder.actual(FILES['source'])
    builder.actual(FILES['distribution'])
    with tempfile.TemporaryDirectory(dir=v.LAB.parent) as work, ProcessPoolExecutor(max_workers=3) as pool:
        paths = dict(base=CONTROL, **FILES)
        jobs = {}
        for label in ARMS:
            path = paths[label] if label in paths else v.write(label,Path(work))
            jobs[label] = pool.submit(measure,label,path)
        out = {}
        before, control = jobs['base'].result()
        for label, saved in ARMS.items():
            arm = plan.ARM if label in FILES else label
            rows,grid = jobs[label].result()
            observed = p.summarize(arm, rows, before)
            assert observed==v.c.read(v.HERE/'out'/(saved+'.json'))[arm]
            counts = Counter()
            for group in observed['groups'].values():
                counts.update(group)
            item = dict(sha256=observed['sha256'], digest=observed['digest'], totals=counts)
            if grid is not None:
                item['crossed'] = grade(arm,grid,control)
            out[label] = item
            print(label, file=sys.stderr, flush=True)
        assert out['source']==out['distribution']
        return out


if __name__ == '__main__':
    print(json.dumps(run(), sort_keys=True, indent=2))
