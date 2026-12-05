from pathlib import Path
for name in ['agent','alternate']:
 p=Path('implementations/multi_optimizer')/(name+'.py');s=p.read_text();m=name=='agent'
 if m:
  old="    choices=body.get('choices');message=choices[0].get('message') if isinstance(choices,list) and choices and isinstance(choices[0],dict) else None"
  new="""    choices=body.get('choices')
    if not isinstance(choices,list) or not choices or not isinstance(choices[0],dict):
        projected=deepcopy(body);projected['choices']=[{'message':{'content':''}}]
        return projected
    message=choices[0].get('message')"""
  s=s.replace(old,new,1)
  s=s.replace("closed=any(role is not None for role in roles)","closed=any(role is not None and role.get('role')!='answer_particle' and (not role.get('legacy') or any(part.get('role')!='literal_response' for part in role['legacy'])) for role in roles)",1)
  needle="    command=r'(?:buy|order|purchase|get|take|acquire|obtain|choose|select|pick|grab)'"
  s=s.replace(needle,needle+"\n    if re.fullmatch(deictic,core):return {'role':'selection_reference','arguments':['current_proposal']}",1)
  s=s.replace("        approximate=bool(re.fullmatch", "        source_cells=debt['quote'].strip().split(',')\n        approximate_source=source_cells[-1].strip() if all(proposal_unit_role(cell,True) is not None for cell in source_cells[:-1]) else debt['quote'].strip()\n        approximate=bool(re.fullmatch",1)
  s=s.replace("debt['quote'].strip(),re.I))\n        if (not debt['single_operand']", "approximate_source,re.I))\n        if (not debt['single_operand']",1)
  s=s.replace('Use basket scope for total payable and exact item scope for that line;', 'Use basket_payable only for a sourced whole-basket payable interval; item scope defaults to unit_price and line_payable requires an explicit line total;')
  # Account prefix as well as suffix literal currency spellings.
  s=s.replace("    for unit in {r['unit'] for r in rows}:\n        for operand", "    for unit in {r['unit'] for r in rows}:\n        normalized_source=monetary_source_form(source,unit,True)\n        normalized_owners=[monetary_source_form(quote,unit,True) for quote in owners]\n        for operand",1)
  start=s.index('def verify_money_coverage');end=s.index('\n\ndef ',start+5)
  block=s[start:end].replace("r'(?!\\w)',source)","r'(?!\\w)',normalized_source)").replace("source.count(quote)==1 and source.index(quote)<=operand.start() and operand.end()<=source.index(quote)+len(quote) for quote in owners", "normalized_source.count(quote)==1 and normalized_source.index(quote)<=operand.start() and operand.end()<=normalized_source.index(quote)+len(quote) for quote in normalized_owners")
  s=s[:start]+block+s[end:]
 else:
  s=s.replace("    choices=envelope.get('choices',[])\n    if not choices or not isinstance(choices[0],dict):return envelope", "    choices=envelope.get('choices')\n    if not isinstance(choices,list) or not choices or not isinstance(choices[0],dict):\n        result=deepcopy(envelope);result['choices']=[{'message':{'content':''}}]\n        return result",1)
  s=s.replace("anchored=any(frame is not None for frame in frames)","anchored=any(frame is not None and frame.get('frame')!='response_particle' and (not frame.get('local') or any(part.get('construction')!='answer_particle' for part in frame['local'].get('parts',[]))) for frame in frames)",1)
  needle="    commands={'buy','order','purchase','get','take','acquire','obtain','choose','select','pick','grab'}"
  s=s.replace(needle,needle+"\n    if body in objects:return {'frame':'selection_reference','subject':'selection'}",1)
  s=s.replace("        approximate=bool(re.fullmatch", "        monetary_cells=gap['quote'].strip().split(',')\n        approximate_source=monetary_cells[-1].strip() if all(selection_cell(cell,True) is not None for cell in monetary_cells[:-1]) else gap['quote'].strip()\n        approximate=bool(re.fullmatch",1)
  s=s.replace("gap['quote'].strip(),re.I))\n        if (not gap['single_operand']", "approximate_source,re.I))\n        if (not gap['single_operand']",1)
  s=s.replace('{scope:basket|item,item:exact item key when item,unit:literal unit,quote:complete exact relation,','{scope:basket|item,basis:unit_price|line_payable|basket_payable,item:exact item key when item,unit:literal unit,quote:complete exact relation,',1)
  s=s.replace('Never disguise a lower bound as budget or a basket total as a per-item predicate.', 'Item scope defaults to unit_price, line_payable requires explicit line-total source, and basket_payable requires actual whole-basket payable scope. Never disguise a lower bound as budget or a basket total as a per-item predicate.',1)
  s=s.replace("    for unit in {r['unit'] for r in rows}:\n        for operand", "    for unit in {r['unit'] for r in rows}:\n        normalized_source=monetary_spelling(source,unit,True)\n        normalized_owners=[monetary_spelling(quote,unit,True) for quote in owners]\n        for operand",1)
  start=s.index('def price_interval_coverage');end=s.index('\n\ndef ',start+5)
  block=s[start:end].replace("r'(?!\\w)',source)","r'(?!\\w)',normalized_source)").replace("source.count(quote)==1 and source.index(quote)<=operand.start() and operand.end()<=source.index(quote)+len(quote) for quote in owners", "normalized_source.count(quote)==1 and normalized_source.index(quote)<=operand.start() and operand.end()<=normalized_source.index(quote)+len(quote) for quote in normalized_owners")
  s=s[:start]+block+s[end:]
 p.write_text(s)
