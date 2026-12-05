from pathlib import Path
for name in ['agent.py','alternate.py']:
 p=Path('implementations/mixed_adaptive')/name;s=p.read_text()
 if name=='agent.py':
  needle="no_preference=any(part['kind']=='no_preference' for part in parts)"
  insert="""no_preference=any(part['kind']=='no_preference' for part in parts)
        if no_preference and (re.search(r"\\b(?:i have|i've got) (?:a|some|an explicit|a strong) preference\\b",text,re.I) or re.search(r"\\b(?:am|'m) (?:very |quite )?(?:picky|particular|fussy)\\b",text,re.I)):return False"""
 else:
  needle="optional=any(piece['type']=='optional' for piece in pieces)"
  insert="""optional=any(piece['type']=='optional' for piece in pieces)
        if optional and (re.search(r"\\b(?:i have|i've got) (?:a|some|an explicit|a strong) preference\\b",text,re.I) or re.search(r"\\b(?:am|'m) (?:very |quite )?(?:picky|particular|fussy)\\b",text,re.I)):return False"""
 assert needle in s;s=s.replace(needle,insert);p.write_text(s)
