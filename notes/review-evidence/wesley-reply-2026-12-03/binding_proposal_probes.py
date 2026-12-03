"""Offline audit of proposed C3/C5 rules, not production implementation.

Uses only current private literal helpers. Proposed-rule functions below are
an explicit reading of reply C3 and C5, not a claim that those rules exist.
"""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
import hashlib, json
PRIVATE = next(p for p in Path(__file__).resolve().parents if (p / 'mining_runtime.py').is_file())
ROOT = PRIVATE.parents[1]
sys.path[:0]=[str(ROOT/'private/oro'),str(ROOT/'public/oro')]
from strategy_engine import StrategyEngine, Constraint, _label

def tokens(value):
 return _label(value).split()

def value_equal(left,right):
 return _label(left)==_label(right)

def c3_candidates(quote,expected,observed):
 # C3.1 literal reading; numeric comparability is additional, not a substitute.
 expected_values=expected if isinstance(expected,list) else [expected]
 eligible=[field for field,values in observed.items() if all(any(value_equal(v,x) for x in values) for v in expected_values)]
 if len(eligible)<=1:return {'domain_candidates':eligible,'selection':eligible[0] if eligible else None,'reason':'sole value-domain candidate' if eligible else 'no value-domain candidate'}
 named=[f for f in eligible if set(tokens(f))<=set(tokens(quote))]
 return {'domain_candidates':eligible,'token_qualified':named,'selection':named[0] if len(named)==1 else None,'reason':'unique all-token match' if len(named)==1 else 'clarification'}

def c5_literal(value,observed):
 return any(value_equal(value,x) for x in observed)

engine=StrategyEngine('mixed_adaptive')
checks=[]
def check(name,**payload):checks.append({'case':name,**payload})
check('C3 sole compatible field can be wrong component',quote='red handle',observed={'bodyColor':['red'],'handleColor':['blue']},proposed=c3_candidates('red handle','red',{'bodyColor':['red'],'handleColor':['blue']}),required='No silent rebind to bodyColor; preserve handle qualifier or clarify.')
check('C3 published handle example does not satisfy all-field-token rule',quote='red handle',field_tokens=tokens('handleColor'),quote_tokens=tokens('red handle'),proposed=c3_candidates('red handle','red',{'bodyColor':['red'],'handleColor':['red']}),required='As written, both color tokens are missing, so rule cannot select handleColor; semantic evidence or targeted question is needed.')
check('C3 ge threshold need not occur',threshold=100,observed={'capacity':[80,120]},proposed=c3_candidates('capacity at least 100',100,{'capacity':[80,120]}),literal_compare_120_ge_100=engine._compare(120,100,'ge','u','u'),required='Observed key and compatible units may bind capacity even though threshold is absent.')
check('C3 ne excluded value need not occur',excluded='red',observed={'color':['blue','green']},proposed=c3_candidates('not red','red',{'color':['blue','green']}),literal_blue_ne_red=engine._compare('blue','red','ne'),required='Do not require excluded value in samples; preserve neq intent and field-binding evidence.')
check('C3 one_of alternatives need not all occur',alternatives=['red','blue'],observed={'color':['red']},proposed=c3_candidates('red or blue',['red','blue'],{'color':['red']}),literal_red_one_of=engine._compare('red',['red','blue'],'one_of'),required='Do not require every permissible alternative in observed inventory.')
check('C3 unit comparability cannot prove property identity',quote='handle weight at most 100 u',candidate_fields=['bodyWeight','handleWeight'],unit='u',required='Same unit dimension is necessary for numeric comparison but does not establish handle/body intent.')
check('C5 exact black elsewhere does not settle Jet Black exclusion',expected='black',observed=['black','Jet Black'],proposed_literal=c5_literal('black',['black','Jet Black']),literal_jet_black_ne_black=engine._compare('Jet Black','black','ne'),required='For natural-language not black, Jet Black requires meaning resolution even when another observed enum equals black.')
check('C5 observed removal cannot change original intent kind',expected='black',observations=[['Jet Black'],['black','Jet Black']],proposed_literal_by_observation=[c5_literal('black',x) for x in [['Jet Black'],['black','Jet Black']]],required='Discovery of another value may add evidence, not silently convert natural-language exclusion to exact-only exclusion.')
check('C5 absent code remains exact with authoritative identifier binding',request={'field':'catalogCode','op':'ne','value':'AB12','matching':'exact'},observed=['AB12 Pro'],proposed_literal=c5_literal('AB12',['AB12 Pro']),literal_AB12_Pro_ne_AB12=engine._compare('AB12 Pro','AB12','ne'),required='A contract/shopper established exact code comparison remains literal although AB12 is absent.')
check('C5 label normalization not identity proof for codes',raw=['AB12','ab12'],normalized=[_label(x) for x in ['AB12','ab12']],required='Use contract-defined identifier equality. Do not silently casefold a case-sensitive code to establish identity.')
check('C4 semantic pending must not confuse mention with actual revision',answers=['M, and actually make it blue.','M, but do not change the red color to blue.','M; the seller suggested blue, but keep red.'],required='First answer proposes a color revision; other two retain red. Word/value occurrence alone must not create adopted changes.')
check('C4 ambiguity must stay latched',answer='M, and actually make it blue.',two_possible_targets=['bodyColor','handleColor'],required='Record unresolved actual source and possible requirement targets; no arbitrary target or later omission may restore old eligibility.')
out={'scope':'Proposal counterexamples only; no production implementation, model, network, environment or archived winner execution.','source_hashes':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'private/oro/strategy_engine.py',ROOT/'private/oro/notes/wesley-review-decisions-reply.md')},'case_count':len(checks),'checks':checks}
print(json.dumps(out,ensure_ascii=False,indent=2))
