from pathlib import Path
R=Path(__file__).resolve().parents[3]
for name,legacy,var in [('agent.py','legacy','imperative'),('alternate.py','known','command')]:
 p=R/'implementations/multi_optimizer'/name;s=p.read_text()
 s=s.replace("if re.fullmatch(r'[a-z]+ (?:it|this|that|them)(?: one)?(?: please)?',imperative) and imperative.split()[0] not in", "if not legacy and imperative.split()[0] not in {'no','not','nah','nope'} and re.fullmatch(r'[a-z]+ (?:it|this|that|them)(?: one)?(?: please)?',imperative) and imperative.split()[0] not in")
 s=s.replace("if re.fullmatch(r'[a-z]+ (?:this|that|it|them)(?: one)?(?: please)?',command) and command.split()[0] not in", "if not known and command.split()[0] not in {'no','not','nah','nope'} and re.fullmatch(r'[a-z]+ (?:this|that|it|them)(?: one)?(?: please)?',command) and command.split()[0] not in")
 p.write_text(s)
p=R/'tests/test_multi_r6_remediation.py';s=p.read_text()
s=s.replace("@pytest.mark.parametrize('fault',['exact_value','canonical_id','literal_money_unit'])", "@pytest.mark.parametrize('fault',['exact_value','canonical_id'])")
s=s.replace("'No. Steel, please.' if fault=='exact_value' else 'No. Select AbC, please.' if fault=='canonical_id' else 'No. At most 35 CREDITS.'", "'No. Steel, please.' if fault=='exact_value' else 'No. Select AbC, please.'")
s=s.replace("out['revisions']=[{'target':'budget','op':'replace','new_value':{'value':35,'unit':'credits'},'quote':quote,'explicit':True}] if fault=='literal_money_unit' else [{'target':'predicate:case','op':'add','new_value':value,'quote':quote,'explicit':True}]", "out['revisions']=[{'target':'predicate:case','op':'add','new_value':value,'quote':quote,'explicit':True}]")
s=s.replace("['budget' if fault=='literal_money_unit' else 'predicate:case']", "['predicate:case']")
s=s.replace("if fault in ('dependencies','residual'):record[fields[fault]]=['unproved material condition']", "if fault in ('dependencies','residual'):record[fields[fault]]=['unproved material condition']\n        if fault=='unit_case':record[fields['target']]=record[fields['target']].replace('credits','CREDITS')\n        if fault=='id_case':record[fields['target']]=record[fields['target']].replace('AbC','abc')")
s+='''\n@pytest.mark.parametrize('fault',['unit_case','id_case'])
def test_runtime_target_keeps_literal_unit_and_opaque_identifier_case(target,fault):
    first='Count me in.'
    w=h.World([h.product('AbC','Widget A',30)],QUERY,shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
    interpret=lambda q,k,v:interpreted(target,q,v)
    execute(target,w,compiled(),interpret=interpret,reject=semantic_proxy(target,interpret,fault))
    assert not w.purchases
'''
p.write_text(s)
