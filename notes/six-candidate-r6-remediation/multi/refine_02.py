from pathlib import Path
R=Path(__file__).resolve().parents[3]
p=R/'implementations/multi_optimizer/agent.py';s=p.read_text()
s=s.replace("        if re.search(r'[^a-z0-9", "        legacy=proposal_parts(fragment) is not None\n        if re.search(r'[^a-z0-9",1)
s=s.replace("|within|under|over|before|after)","|within|under|over)",1)
s=s.replace("        direction=speech_vote(fragment)","        if re.search(r'\\b(?:before|after)\\b',t) and not legacy:return None\n        direction=False if re.search(r'\\b(?:skip|leave) (?:it|that|this)\\b',t) else speech_vote(fragment)",1)
s=s.replace("        if not anchor and not particle:return None","        if not anchor and not particle and not legacy:return None",1)
p.write_text(s)
p=R/'implementations/multi_optimizer/alternate.py';s=p.read_text()
s=s.replace("        if re.search(r\"[^a-z0-9", "        known=selection_expression(part) is not None\n        if re.search(r\"[^a-z0-9",1)
s=s.replace("|without|before|after|within|under|over)","|without|within|under|over)",1)
s=s.replace("        polarity=response_polarity(part)","        if re.search(r'\\b(?:before|after)\\b',source) and not known:return None\n        polarity=False if re.search(r'\\b(?:skip|leave) (?:this|that|it)\\b',source) else response_polarity(part)",1)
s=s.replace("        if not refers and not token:return None","        if not refers and not token and not known:return None",1)
p.write_text(s)
