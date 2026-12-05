from pathlib import Path
p=Path('implementations/mixed_adaptive/agent.py');s=p.read_text()
needle="if field is None and diagnosed in {'yes','no'}:return (diagnosed=='yes') is not claimed"
insert=needle+'''
        if field is None and re.search(r'(?:^|[.!?;]\\s*)(?:please|kindly)\\s+(?!(?:go|do|get|buy|order|purchase|proceed|place|submit|approve|authorize|accept|refuse|reject|decline|take)\\b)\\w+',normalized):return True
'''
assert needle in s;s=s.replace(needle,insert)
p.write_text(s)
p=Path('implementations/mixed_adaptive/alternate.py');s=p.read_text()
needle="if type(known) is bool:return known is vote"
insert=needle+'''
            if re.search(r'(?:^|[.!?;]\\s*)(?:please|kindly)\\s+(?!(?:go|do|get|buy|order|purchase|proceed|place|submit|approve|authorize|accept|refuse|reject|decline|take)\\b)\\w+',text):return False
'''
assert needle in s;s=s.replace(needle,insert)
p.write_text(s)
