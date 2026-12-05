from pathlib import Path
R=Path(__file__).resolve().parents[3]
p=R/'implementations/multi_optimizer/agent.py';s=p.read_text()
s=s.replace("        participation=False if re.search", "        valence=proposal_orientation(re.sub(r'\\bnot a problem\\b','',t))\n        participation=False if re.search",1)
s=s.replace("direction=participation if participation is not None else False if re.search", "direction=participation if participation is not None else valence if valence is not None else False if re.search",1)
s=s.replace("'proposal':context.get('proposal_witness'),'payable'", "'lines':(context.get('proposal_witness') or {}).get('lines'),'revision':self.table.request_revision,'proposal':hashlib.sha256((fingerprint or '').encode()).hexdigest(),'payable'",1)
p.write_text(s)
p=R/'implementations/multi_optimizer/alternate.py';s=p.read_text()
s=s.replace("        membership=False if re.search", "        attitude=selection_sign(re.sub(r'\\bnot a problem\\b','',source))\n        membership=False if re.search",1)
s=s.replace("polarity=membership if membership is not None else False if re.search", "polarity=membership if membership is not None else attitude if attitude is not None else False if re.search",1)
s=s.replace("'selection':self.state.journal[source].get('selection_event'),'payable'", "'lines':(self.state.journal[source].get('selection_event') or {}).get('lines'),'epoch':before,'selection':hashlib.sha256(scope.encode()).hexdigest(),'payable'",1)
p.write_text(s)
p=R/'tests/test_multi_r6_remediation.py';s=p.read_text().replace("    'Count me out.', 'Battery with it.', 'It weatherproof.',", "    'Count me out.', 'Battery with it.', 'It weatherproof.',\n    'I am not happy with that.',")
p.write_text(s)
