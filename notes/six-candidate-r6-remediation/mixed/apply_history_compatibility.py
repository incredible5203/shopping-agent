from pathlib import Path
p=Path('implementations/mixed_adaptive/agent.py');s=p.read_text()
needle="normalized=' '.join(text.casefold().replace('’',\"'\").split()).strip(' ,.!;:')\n        if not normalized:return True"
insert=needle+'''
        # Complete legacy productions remain useful affirmative/negative
        # diagnostics; they are not required for a current model decision.
        diagnosed=_bound_speech_act(text)
        if diagnosed is None:
            contrast=[_bound_speech_act(piece) for piece in re.split(r'\\bbut\\b',text,flags=re.I)]
            votes=[vote for vote in contrast if vote in {'yes','no'}]
            if contrast and None not in contrast and votes and len(set(votes))==1:diagnosed=votes[0]
        if field is None and diagnosed in {'yes','no'}:return (diagnosed=='yes') is not claimed
'''
assert needle in s;s=s.replace(needle,insert)
s=s.replace("if _reply_frame(piece) or _conversational_frame(piece):continue", "if _bound_speech_act(piece) is not None:continue")
s=s.replace("'refuse|reject|decline|skip)","'refuse|reject|decline|skip)") # no-op for precise next replacement
s=s.replace("uncomfortable|displeased|refuse|reject|decline|skip)", "uncomfortable|displeased|refuse|reject|decline|skip|deny|denied|withhold|withheld|withdrawn|rescinded|disallowed|unwilling|refused|rejected|declined)")
s=s.replace("if field is None:\n            if _property_disposition", "if field is None:\n            if claimed is True and re.search(r'\\b(?:something else|elsewhere|give (?:it|that|this) a miss)\\b',normalized):return True\n            if _property_disposition")
p.write_text(s)
p=Path('implementations/mixed_adaptive/alternate.py');s=p.read_text()
needle="if property_field is None:\n            if re.search(r\"\\b(?:if|unless|provided|except|assuming|after|before|until|without|must|needs?|required|require|should|ensure|preference|picky|matter|fussed)\\b\",text):return False"
insert='''if property_field is None:
            known=transaction_act(literal)
            if known is None:
                contrast=[transaction_act(value) for value in re.split(r'\\bbut\\b',literal,flags=re.I)]
                choices=[value for value in contrast if type(value) is bool]
                if None not in contrast and choices and len(set(choices))==1:known=choices[0]
            if type(known) is bool:return known is vote
            if re.match(r'(?:whatever|anything|either|any)\\b',text):return False
            if vote is True and re.search(r'\\b(?:something else|elsewhere|give (?:it|that|this) a miss)\\b',text):return False
            if re.search(r"\\b(?:if|unless|provided|except|assuming|after|before|until|without|must|needs?|required|require|should|ensure|preference|picky|matter|fussed|returned)\\b|as long as",text):return False'''
assert needle in s;s=s.replace(needle,insert)
s=s.replace("uncomfortable|displeased|refuse|reject|decline|skip)", "uncomfortable|displeased|refuse|reject|decline|skip|deny|denied|withhold|withheld|withdrawn|rescinded|disallowed|unwilling|refused|rejected|declined)")
p.write_text(s)
