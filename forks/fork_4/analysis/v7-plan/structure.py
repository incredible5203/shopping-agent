"""Pin every accepted source, verify both layout tiers and map shared state."""
import ast
import json
from pathlib import Path
import sys
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import trials as v
import dependencies

TARGET='TAKLBNR'
CANDIDATE='dc71256ad515b72b6272ce338015d160f4d375ec5952a1a5634b27d6334d7b7c'
FIELDS="""cart_view cart_seen_at cart_lines money payable options rows consent denied_key _once
stale_order cancelled cancel_at uncertain_terms stop_key proven gate_stage msg_used msg_limit
process view schemas request lanes step_rows charges no_credit pending_us direct_edit""".split()
METHODS="""act message_evidence withdrawn amend order_question grants quote_matches direct_order
unit_question order_key basket_key basket_effect basket_ok choice_fields choice_due choice_ready
stopped due gate_due quiet limited simple_view direct_result is_buy is_refuse""".split()

def funcs(text):
    return {f'{c.name}.{n.name}':ast.dump(n) for c in ast.parse(text).body if isinstance(c,ast.ClassDef)
            for n in c.body if isinstance(n,ast.FunctionDef)}

def stage():
    base=v.control()
    selected=v.trial(TARGET)
    stages={key:v.info(v.trial(key)) for key in ['v6','S','T','TAKLB','TAKLBN',TARGET,'TAKLBNGR','AKLBNR']}
    assert stages[TARGET]['sha256']==CANDIDATE and stages[TARGET]['usable']>0
    assert stages['AKLBNR']['usable']<0
    for old,new in [('v6','S'),('S','T'),('AKLBNR',TARGET)]:
        assert v.layout.equivalent(v.trial(old),v.trial(new))
    breach=v.once(selected,'if self.left()<2 or not getattr','if self.left()<1 or not getattr')
    assert not v.layout.equivalent(breach,selected)
    a,b=funcs(base),funcs(selected)
    assert not a.keys()-b.keys()
    changed=sorted(k for k in a if b[k]!=a[k])
    added=sorted(b.keys()-a.keys())
    assert {k.split('.')[-1] for k in changed}=={'act','message_evidence'}
    assert {k.split('.')[-1] for k in added}=={'limited','simple_view','direct_result'}
    return dict(build=v.BUILD,source=v.SOURCE,freeze=v.FROZEN,v5=v.V5,v0=v.V0,
                stages=stages,changed=changed,added=added,identical_layout_semantics=True,
                reduced_reserve_rejected=True)

def index():
    with patch.object(dependencies,'FIELDS',FIELDS),patch.object(dependencies,'METHODS',METHODS):
        result=dependencies.index(v.trial(TARGET))
    result['sha256']=CANDIDATE
    assert all(r['definitions'] for r in result['methods'].values())
    assert all(result['fields'][k] for k in FIELDS)
    return json.loads(json.dumps(result,default=sorted))

if __name__=='__main__':
    print(json.dumps(index() if '--index' in sys.argv else stage(),sort_keys=True,indent=2))
