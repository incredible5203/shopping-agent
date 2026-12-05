from pathlib import Path
R=Path(__file__).resolve().parents[3]
p=R/'implementations/multi_optimizer/agent.py';s=p.read_text()
s=s.replace("        participation=False if re.search", "        state=re.fullmatch(r'i am ([a-z]+) (?:with|about|by|at) (?:this|that|it)(?: one)?',t)\n        if valence is None and state and discourse_only(state[1],'approval'):\n            valence=False if speech_vote(state[1]) is False else True\n        participation=False if re.search",1)
s=s.replace("and proposal_orientation(t) is None:return None\n        if re.match", "and valence is None:return None\n        if re.match",1)
p.write_text(s)
p=R/'implementations/multi_optimizer/alternate.py';s=p.read_text()
s=s.replace("        membership=False if re.search", "        personal=re.fullmatch(r'i am ([a-z]+) (?:with|about|at|by) (?:it|this|that)(?: one)?',source)\n        if attitude is None and personal and conversational(personal[1],'approval'):\n            attitude=False if response_polarity(personal[1]) is False else True\n        membership=False if re.search",1)
s=s.replace("and selection_sign(source) is None:return None\n        if re.match", "and attitude is None:return None\n        if re.match",1)
p.write_text(s)
p=R/'tests/test_multi_r6_remediation.py';s=p.read_text()
s+='''\n# The published mixed helper corpus also contains no-preference pairs. Only its\n# eight proposal decision pairs belong in this actual approval task.\ndef decision_pairs():
    import ast
    tree=ast.parse((ROOT/'notes/review-evidence/wesley-probes/round12-6a2e845/mixed/r12_x2_minimal_pairs.py').read_text())
    pairs=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='PAIRS' for t in n.targets))
    return [(kind,label,text) for kind,base,variant in pairs if kind in ('approve','reject') for label,text in [('base',base),('variant',variant)]]

@pytest.mark.parametrize('extended',[False,True])
@pytest.mark.parametrize('kind,label,first',decision_pairs())
def test_published_minimal_decision_pairs_through_actual_entrypoint(target,extended,kind,label,first):
    w=h.World([h.product('a','Widget A',30),h.product('b','Widget B',40)],QUERY,shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
    interpret=lambda q,k,v:interpreted(target,q,v,'no' if kind=='reject' and h.reply_text(v)==first else 'yes')
    execute(target,w,compiled(),interpret=interpret,**({'reject':semantic_proxy(target,interpret)} if extended else {}))
    assert w.purchases==[{'product_id':'b' if kind=='reject' else 'a','quantity':1}]
    assert len(w.messages)==(2 if kind=='reject' else 1)

@pytest.mark.parametrize('extended',[False,True])
@pytest.mark.parametrize('limit',[1,3])
@pytest.mark.parametrize('first,vote,expected',[
    ("Yes, I'm okay with that.",'yes','a'),
    ('I am okay about that.','yes','a'),
    ('I am okay with that.','no',None),
    ('I am not okay with that.','no','b'),
    ('I am not okay with that.','yes',None),
    ('I am purple with that.','yes',None),
    ('I am appalled by that.','yes',None),
])
def test_existing_particle_as_personal_complement_keeps_polarity_and_unknowns(target,extended,limit,first,vote,expected):
    query=QUERY.replace('Total of 3 messages',f'Total of {limit} messages')
    c=compiled();c['question_limit']={'value':limit,'quote':f'Total of {limit} messages'}
    w=h.World([h.product('a','Widget A',30),h.product('b','Widget B',40)],query,shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
    interpret=lambda q,k,v:interpreted(target,q,v,vote if h.reply_text(v)==first else 'yes')
    execute(target,w,c,interpret=interpret,**({'reject':semantic_proxy(target,interpret)} if extended else {}))
    want=None if expected=='b' and limit==1 else expected
    assert w.purchases==([{'product_id':want,'quantity':1}] if want else [])
    if want:assert len(w.messages)==(2 if want=='b' else 1)
'''
p.write_text(s)
