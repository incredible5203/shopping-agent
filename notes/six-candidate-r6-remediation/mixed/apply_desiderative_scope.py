from pathlib import Path
pattern=r"\b(?:i|we)(?:(?:'d| would)|(?:'m| am| are))?\s+(?:(?:really|also|still)\s+)?(?:want|need|require|like|prefer|expect|request|insist|after)\b"
p=Path('implementations/mixed_adaptive/agent.py');s=p.read_text()
needle="if _property_rationale(clause) or _bound_speech_act(clause)=='context':continue"
replace="if re.search("+repr(pattern)+",clause,re.I):return False\n                "+needle
assert needle in s;s=s.replace(needle,replace)
p.write_text(s)
p=Path('implementations/mixed_adaptive/alternate.py');s=p.read_text()
needle="if self.property_explanation(clause) or transaction_act(clause)=='context':continue"
replace="if re.search("+repr(pattern)+",clause,re.I):return False\n                "+needle
assert needle in s;s=s.replace(needle,replace)
p.write_text(s)
