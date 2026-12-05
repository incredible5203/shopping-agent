from pathlib import Path
R=Path(__file__).resolve().parents[3]
p=R/'implementations/multi_optimizer/agent.py';s=p.read_text()
s=s.replace("            if money and money[3]!=self.budget['unit']:return False", "            if money and money[3]!=self.budget['unit']:\n                corrected=ledger.get('confirmed') and any(change.get('target')=='budget' and change.get('unit')==self.budget['unit'] and number(change.get('new'))==number(money[2]) for change in ledger.get('updates',[]))\n                return bool(corrected and represented_clause(clause,[money[2],money[3]],item='total'))",1)
p.write_text(s)
p=R/'implementations/multi_optimizer/alternate.py';s=p.read_text()
s=s.replace("                    if operand and operand[0]!=unit:return False", "                    if operand and operand[0]!=unit:\n                        correction=report.get('confirmed') and any(change.get('target')=='budget' and change.get('unit')==unit and dec(change.get('new'))==dec(price[2]) for change in report.get('changes',[]))\n                        return bool(correction and instruction_shape(part,[price[2],operand[0]],('total','budget','price')))",1)
p.write_text(s)
p=R/'tests/test_multi_r6_remediation.py';s=p.read_text()
s=s.replace("@pytest.mark.parametrize('decoded',['credits','CREDITS'])\ndef test_source_budget_unit_is_literal_without_erasing_its_requirement(target,decoded):", "@pytest.mark.parametrize('decoded',['credits','CREDITS'])\ndef test_source_budget_unit_is_literal_without_erasing_its_requirement(target,decoded):")
s=s.replace("    w=h.World([h.product('a','Widget A',30)],QUERY,shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')\n    execute(target,w,compiled(),interpret=interpret)\n    assert not w.purchases\n", "    w=h.World([h.product('a','Widget A',30)],QUERY,shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.' if q.lower().startswith('may i buy') else 'No.')\n    execute(target,w,compiled(),interpret=interpret)\n    assert not w.purchases\n",1 if False else 0)
# Change exactly the final budget fixture's shopper, preserving other controls.
start=s.index('def test_source_budget_unit_is_literal_without_erasing_its_requirement')
prefix=s[:start];tail=s[start:]
tail=tail.replace("shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.'", "shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.' if q.lower().startswith('may i buy') else 'No.'",1)
s=prefix+tail
s+='''\ndef test_explicit_scoped_unit_correction_needs_fresh_purchase_consent(target):
    first='No. At most 35 CREDITS.'
    def interpret(q,k,v):
        text=h.reply_text(v);out=interpreted(target,q,v,'no' if text==first else 'yes')
        if text==first:
            out['revisions']=[{'target':'budget','op':'replace','new_value':{'value':35,'unit':'credits'},'quote':'At most 35 CREDITS','explicit':True}]
            out['clauses']=[response_clause(target,q,'No','no'),{'kind':'represented','quote':'At most 35 CREDITS','targets':['budget']}]
        return out
    w=h.World([h.product('a','Widget A',30)],QUERY,shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
    execute(target,w,compiled(),interpret=interpret)
    assert w.purchases==[{'product_id':'a','quantity':1}]
    assert len(w.messages)==3
    assert 'unit' in w.messages[1] and 'credits' in w.messages[1]
    assert w.messages[-1].startswith('May I buy')
'''
p.write_text(s)
