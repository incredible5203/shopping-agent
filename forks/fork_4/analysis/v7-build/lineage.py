"""Check the approved base, all layout tiers and the exact boundary of behavioral changes."""
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import revision as r
from revision import v, structure as st


def lineage():
    assert __debug__
    for path in [*r.PLAN.rglob('*.py'),*r.PLAN.rglob('*.json'),
                 v.FORK/'update-plan-agent-v7-2026-12-17.md']:
        assert path.read_bytes()==v.git(r.APPROVAL,str(path.relative_to(v.FORK)))
    assert v.git(r.APPROVAL,'agent.py')==v.git(r.APPROVAL,'dist/agent.py')==v.control().encode()
    assert v.info(r.original(r.ARM))['sha256']==st.CANDIDATE
    approved=v.read(r.PLAN/'structure.json')
    assert st.stage()==approved
    result=r.revised()
    assert result==r.FILES[0].read_bytes().decode('utf-8')
    assert v.info(result)==dict(sha256=r.PIN,bytes=899791,usable=208)
    expanded=r.revised('AKLBNR',layout=False)
    before=r.revised(layout=False)
    assert v.layout.equivalent(expanded,before) and v.layout.equivalent(before,result)
    assert v.layout.equivalent(r.original(r.ARM),r.compact(r.original(r.ARM)))
    assert not v.layout.equivalent(result,v.once(result,'if (linked or current)','if (linked and current)'))
    base,first,final=map(st.funcs,[v.control(),r.original(r.ARM),result])
    assert first.keys()==final.keys() and base.keys()<=final.keys()
    corrected=sorted(k for k in first if first[k]!=final[k])
    assert corrected==['CartGate.limited','Runtime.act']
    assert sorted(k for k in base if base[k]!=final[k])==approved['changed']
    assert sorted(final.keys()-base.keys())==approved['added']
    fields=['limited_order','hold_exit','direct_edit','_once','consent','cart_lines','step_rows','roles','schemas']
    with patch.object(st.dependencies,'FIELDS',fields),patch.object(st.dependencies,'METHODS',st.METHODS):
        refs=st.dependencies.index(result)
    for k in ('limited_order','hold_exit','direct_edit'):
        access=refs['fields'][k]
        assert access['read'] and access['write']
        assert all(w.split('@')[0] in corrected for group in access.values() for w in group)
    return dict(plan=r.APPROVAL,control=v.BUILD,sha256=r.PIN,frozen=v.FROZEN,
                unchanged_layout_execution=True,mutation_detected=True,
                approved=approved['stages'][r.ARM],added=approved['added'],changed=approved['changed'],
                corrected=corrected,expanded=v.info(expanded),before_final_spacing=v.info(before),
                built=v.info(result),access=refs['fields'],methods=refs['methods'])


if __name__=='__main__':
    print(json.dumps(lineage(),sort_keys=True,indent=2,default=sorted))
