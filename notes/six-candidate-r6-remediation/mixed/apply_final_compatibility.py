from pathlib import Path
p=Path('implementations/mixed_adaptive/agent.py');s=p.read_text()
s=s.replace("contrast=[_bound_speech_act(piece) for piece in re.split(r'\\bbut\\b',text,flags=re.I)]", "contrast=[_bound_speech_act(piece) for piece in re.split(r'\\bbut\\b',text,flags=re.I) if piece.strip()]")
s=s.replace("match[2] != payable.unit", "match[2] != str(self.plan.get('money_unit') or payable.unit)")
p.write_text(s)
p=Path('implementations/mixed_adaptive/alternate.py');s=p.read_text()
needle="for clause in re.split(r'[.!?;](?!\\d)|[—–]|,\\s*(?=I\\b)',text):\n            clause=' '.join(clause.lower().replace('’',\"'\").strip(' ,:').split())"
replace="for clause in re.split(r'[.!?;](?!\\d)|[—–]|,\\s*(?=I\\b)',text):\n            raw_clause=' '.join(clause.strip(' ,:').split())\n            clause=' '.join(clause.lower().replace('’',\"'\").strip(' ,:').split())"
assert needle in s;s=s.replace(needle,replace)
s=s.replace("monetary=re.fullmatch(r'(?:yes|yep|okay|fine)[, ]+(\\d+(?:\\.\\d+)?)\\s+(.+?)\\s+is fine',clause)","monetary=re.fullmatch(r'(?:yes|yep|okay|fine)[, ]+(\\d+(?:\\.\\d+)?)\\s+(.+?)\\s+is fine',raw_clause,re.I)")
p.write_text(s)
