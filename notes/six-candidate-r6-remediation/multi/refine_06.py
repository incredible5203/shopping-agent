from pathlib import Path
R=Path(__file__).resolve().parents[3]
p=R/'implementations/multi_optimizer/agent.py';s=p.read_text()
s=s.replace("        direction=False if re.search", "        participation=False if re.search(r'\\b(?:me|us|i am|we are) out\\b',t) else None\n        direction=participation if participation is not None else False if re.search",1)
s=s.replace("        if re.match(r'^(?:a|an|the|with)\\b',t):return None", "        if re.match(r'^(?:a|an|the|with)\\b',t):return None\n        if not legacy and not re.search(r'\\b(?:i|we|you|me|us)\\b',t) and re.search(r'\\b(?:with|in|on|at|for) (?:it|them|this|that|the)\\b',t):return None\n        if re.fullmatch(r'(?:it|this|that)(?: one)? [a-z]+',t) and not legacy:return None",1)
s=s.replace("            if money and represented_clause", "            if money and money[3]!=self.budget['unit']:return False\n            if money and represented_clause",1)
s=s.replace("                text=reply_text(self.sources[source])\n                if not confirmed:","                text=reply_text(self.sources[source])\n                if target=='budget' and isinstance(value,dict) and isinstance(value.get('unit'),str):\n                    literal_unit=value['unit'];operand=re.search(r'(?<!\\w)'+re.escape(literal_unit)+r'(?!\\w)',quote,re.I)\n                    if operand and operand[0]!=literal_unit:raise ValueError('decoded budget unit differs from its literal source operand')\n                if not confirmed:",1)
p.write_text(s)
p=R/'implementations/multi_optimizer/alternate.py';s=p.read_text()
s=s.replace("        polarity=False if re.search", "        membership=False if re.search(r'\\b(?:me|us|i am|we are) out\\b',source) else None\n        polarity=membership if membership is not None else False if re.search",1)
s=s.replace("        if re.match(r'^(?:an?|the|with)\\b',source):return None", "        if re.match(r'^(?:an?|the|with)\\b',source):return None\n        if not known and not re.search(r'\\b(?:you|we|i|us|me)\\b',source) and re.search(r'\\b(?:at|on|in|with|for) (?:that|this|them|it|the)\\b',source):return None\n        if re.fullmatch(r'(?:this|that|it)(?: one)? [a-z]+',source) and not known:return None",1)
s=s.replace("                if price and instruction_shape", "                if price:\n                    operand=re.search(re.escape(unit)+r'(?!\\w)',price[0],re.I)\n                    if operand and operand[0]!=unit:return False\n                if price and instruction_shape",1)
s=s.replace("                if target=='budget' and op=='replace':\n", "                if target=='budget' and op=='replace':\n                    currency=value.get('unit') if isinstance(value,dict) else None\n                    spelling=re.search(r'(?<!\\w)'+re.escape(currency)+r'(?!\\w)',quote,re.I) if isinstance(currency,str) and currency else None\n                    if spelling and spelling[0]!=currency:raise ValueError('budget source currency spelling is not its decoded literal')\n",1)
p.write_text(s)
p=R/'tests/test_multi_r6_remediation.py';s=p.read_text()
s=s.replace("    'It is weatherproof.', 'It is awful.', 'I am appalled by that.', 'Please repaint it.',", "    'It is weatherproof.', 'It is awful.', 'I am appalled by that.', 'Please repaint it.',\n    'Count me out.', 'Battery with it.', 'It weatherproof.',")
s+='''\n@pytest.mark.parametrize('decoded',['credits','CREDITS'])
def test_source_budget_unit_is_literal_without_erasing_its_requirement(target,decoded):
    first='No. At most 35 CREDITS.'
    def interpret(q,k,v):
        text=h.reply_text(v);out=interpreted(target,q,v,'no' if text==first else 'yes')
        if text==first:
            quote='At most 35 CREDITS'
            out['revisions']=[{'target':'budget','op':'replace','new_value':{'value':35,'unit':decoded},'quote':quote,'explicit':True}]
            out['clauses']=[response_clause(target,q,'No','no'),{'kind':'represented','quote':quote,'targets':['budget']}]
        return out
    w=h.World([h.product('a','Widget A',30)],QUERY,shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
    execute(target,w,compiled(),interpret=interpret)
    assert not w.purchases
'''
p.write_text(s)
