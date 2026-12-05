from pathlib import Path
R=Path(__file__).resolve().parents[3]
p=R/'implementations/multi_optimizer/agent.py';s=p.read_text()
s=s.replace("            if parts is None:continue\n            start=text.find(quote);event=", "            if parts is None:\n                if 'ownership' in row:self.pending.append({'target':'semantic_response_ownership','detail':quote,'quote':quote,'source':source,'source_residual':True,'detail_only':True,'attempted':True})\n                continue\n            start=text.find(quote);event=",1)
p.write_text(s)
p=R/'implementations/multi_optimizer/alternate.py';s=p.read_text()
s=s.replace("            if expression is None:continue\n            directions=", "            if expression is None:\n                if 'semantic_event' in record:self.pending.append({'target':'selection_role_ownership','detail':literal,'quote':literal,'source':source,'instruction_residue':True,'detail_only':True,'attempted':True})\n                continue\n            directions=",1)
p.write_text(s)
p=R/'tests/test_multi_r6_remediation.py';s=p.read_text()
s=s.replace("@pytest.mark.parametrize('first,pieces',corpus.APPROVE)\n@pytest.mark.parametrize('limit',[1,3])\ndef test_current_bound_approval_needs_one_message(target,first,pieces,limit):", "@pytest.mark.parametrize('extended',[False,True])\n@pytest.mark.parametrize('first,pieces',corpus.APPROVE)\n@pytest.mark.parametrize('limit',[1,3])\ndef test_current_bound_approval_needs_one_message(target,first,pieces,limit,extended):")
s=s.replace("    execute(target,w,c,interpret=lambda q,k,v:interpreted(target,q,v,pieces=pieces))\n    assert w.purchases", "    interpret=lambda q,k,v:interpreted(target,q,v,pieces=pieces)\n    execute(target,w,c,interpret=interpret,**({'reject':semantic_proxy(target,interpret)} if extended else {}))\n    assert w.purchases",1)
s=s.replace("@pytest.mark.parametrize('fault',['target','span','actor','object','decision','dependencies','residual'])\ndef test_incomplete_or_stale_role_witness_is_not_a_valid_bound_event(target,fault):\n    first='Count me in.'", "@pytest.mark.parametrize('first',['Count me in.','Yes.'])\n@pytest.mark.parametrize('fault',['target','span','actor','object','decision','dependencies','residual'])\ndef test_incomplete_or_stale_role_witness_is_not_a_valid_bound_event(target,fault,first):")
p.write_text(s)
