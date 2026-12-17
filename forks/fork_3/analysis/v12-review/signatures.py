"""Measure proposal identity before and after the same price changes in two forms."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


def run(source):
    loader = runpy.run_path(str(Path(__file__).parent/'property/probe.py'))
    m, api, _ = loader['load'](source)
    rows = []
    for before, after in ((41,43),(43,41)):
        for conditional in (True,False):
            question = 'What is your budget?'
            reply = ('If the vase is blue, my' if conditional else 'My') + f' budget is {after} US cents.'
            c, wire = api['case'](m, query='Buy one vase.', approval=False, reply=reply, question=question)
            c.rows['VS-823']['properties'] = dict(color='blue')
            c.budget = before
            c.brief.update(budget_unit='US cents', budget_scope='total')
            old, blocked = json.loads(c.terms({})), bool(c.price_limit())
            c.send([(1,'',question)],1)
            new, now = json.loads(c.terms({})), bool(c.price_limit())
            assert wire==[dict(name='contact',args=dict(text=question))]
            assert (blocked, now)==(before<42, after<42)
            assert bool(c.__dict__.get('conditional_caps'))==conditional
            assert (old==new)==conditional and old[:-4]==new[:-4]
            # Mirror the proposed append-only change outside the agent. Its
            # actual value drops out of the positional comparison in both cases.
            same = (old+[None])[:-4]==(new+[None])[:-4]
            assert same==conditional and not c.__dict__.get('approved_sig')
            rows.append(dict(reply=reply, original_cap=before, blocked_before=blocked,
                             blocked_after=now, same_terms=old==new, same_prefix_now=True,
                             same_prefix_after_naive_append=same,
                             changed_indices=[i for i,(a,b) in enumerate(zip(old,new,strict=True)) if a!=b]))
    assert sha256(source.read_bytes()).hexdigest()==loader['PIN']
    return dict(sha256=loader['PIN'],rows=rows)


if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1]).resolve()), indent=2, sort_keys=True))
