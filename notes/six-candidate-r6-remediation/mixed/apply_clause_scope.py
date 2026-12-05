from pathlib import Path
p=Path('implementations/mixed_adaptive/agent.py');s=p.read_text()
needle="if _bound_speech_act(piece) is not None:continue\n            if field is not None and _property_rationale(piece):continue"
replacement=needle+'''
            if field is None and re.match(r"(?:it|this|that)(?:'s| is| has| supports| offers| includes)\\b",piece):return True
            directive=re.match(r'(?:please |kindly )?([a-z]+) (?:it|this|that)\\b',piece)
            if field is None and directive and directive[1] not in {'go','do','get','buy','order','purchase','proceed','place','submit','approve','authorize','accept','refuse','reject','decline','take'}:return True
'''
assert needle in s;s=s.replace(needle,replacement)
p.write_text(s)
p=Path('implementations/mixed_adaptive/alternate.py');s=p.read_text()
needle="if known is not None:continue\n            if property_field is not None and self.property_explanation(clause):continue"
replacement=needle+'''
            if property_field is None and re.match(r"(?:it|this|that)(?:'s| is| has| supports| offers| includes)\\b",clause):return False
            directive=re.match(r'(?:please |kindly )?([a-z]+) (?:it|this|that)\\b',clause)
            if property_field is None and directive and directive[1] not in {'go','do','get','buy','order','purchase','proceed','place','submit','approve','authorize','accept','refuse','reject','decline','take'}:return False
'''
assert needle in s;s=s.replace(needle,replacement)
p.write_text(s)
