"""Finite corrections after the stable first full family diagnostic."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
def edit(s,a,b):
 assert s.count(a)==1,(a[:100],s.count(a));return s.replace(a,b)
for name in ['agent.py','alternate.py']:
 p=ROOT/'implementations/multi_optimizer'/name;s=p.read_text()
 for variable in (('previous_timeout','dispatch_timeout') if name=='agent.py' else ('saved_timeout','timeout_before')):
  s=edit(s,variable+'=self.proxy.timeout',variable+"=getattr(self.proxy,'timeout',None)")
 if name=='agent.py':
  s=edit(s,"coordinates={'id','sku','title','price','unit','stock','attributes'}","coordinates={'id','title','price','unit','stock'}")
  s=edit(s,"value=at(row,owner[route[-1]])\n                    field=route[-1]", "value=at(row,owner[route[-1]])\n                    prior_owner=at(original,list(route[:-1])) if len(route)>1 else original\n                    prior_value=at(row,prior_owner[route[-1]])\n                    if prior_value is not ABSENT and canonical(prior_value)!=canonical(value):raise ValueError('record repair rewrote a present coordinate')\n                    field=route[-1]")
  s=edit(s,"        upper=sourced_upper_direction(debt['source_text'],debt['budget']['value'],debt['budget']['unit'],self.table.contract)","        upper=sourced_upper_direction(monetary_source_form(debt['quote'],debt['budget']['unit'],grouping=True),debt['budget']['value'],debt['budget']['unit'],self.table.contract)")
  s=edit(s,"if (not debt['single_operand'] or prohibited and not upper) and not corrected:return False", "if (not debt['single_operand'] or not upper and (prohibited or not nominal_money_source(debt['quote'],debt['budget']['value'],debt['budget']['unit']))) and not corrected:return False")
  start=s.index('def unowned_selection_arguments(');end=s.index('\n\ndef opaque_response_head',start)
  s=s[:start]+'''def unowned_selection_arguments(clause,ledger):
    """Retain open command objects and every unowned sibling of a closed act.

    Closed demonstrative identities and closed command arguments retain their
    native meaning route. Unknown introductory cells need independent evidence
    or actual withdrawal, including when their values have not been observed.
    """
    if type(ledger.get('answer')) is not bool:return []
    cells=proposal_source_units(clause)
    roles=[proposal_unit_role(raw,ledger['answer']) for _,raw in cells]
    purchase=r'(?:buy|order|purchase|acquire|obtain|get|take|pick|choose|select)'
    closed=any(role and re.search(r'\\b'+purchase+r'\\b',raw,re.I) for (_,raw),role in zip(cells,roles))
    result=[]
    for (offset,raw),role in zip(cells,roles):
        if role is not None:continue
        fragment=raw.strip(' .!;,:—–-')
        if not fragment:continue
        surface=normalized(fragment.replace('’',"'"))
        surface=re.sub(r"\\b(that|this|it)'s\\b",r'\\1 is',surface)
        if re.fullmatch(r'(?:this|that|it)(?: one)? is (?:[a-z]+ly )?(?:not )?(?:the )?one(?: for (?:me|us))?',surface):continue
        # A command embedded in a refusal can still have a closed object;
        # the refusal itself stays on its original registered meaning route.
        command=re.search(r'\\b'+purchase+r'\\s+(.+)$',surface)
        open_object=command and not re.fullmatch(r'(?:it|this|that)(?: one| selection| order| proposal)?',command[1])
        nominal=re.search(r'\\b(?!(?:this|that|the|it)\\b)[^\\W_][^\\s]*\\s+ones?\\b',surface)
        if closed or open_object or nominal:
            start=clause.find(fragment,offset)
            result.append({'quote':fragment,'span':[start,start+len(fragment)]})
    return result
''' + s[end:]
  helper='''def nominal_money_source(text,value,unit):
    """Own an ordinary one-operand monetary nominal, never an opaque relation."""
    form=normalized(monetary_source_form(text,unit,grouping=True)).strip(' .!;:')
    operand=r'(?<![\\w.])'+re.escape(str(value))+r'\\s+'+re.escape(unit.lower())+r'(?!\\w)'
    if len(re.findall(operand,form))!=1:return False
    form=re.sub(operand,'OPERAND',form)
    determiner=r'(?:(?:my|our|the|an?) )?'
    head=r'(?:(?:hard|spending|overall|total|absolute|upper) )?(?:budget|cap|ceiling|limit)'
    return bool(re.fullmatch(determiner+head+r'(?: of| is|:)? OPERAND|(?:no more than|at most|up to) (?:an? )?OPERAND (?:outlay|spend|expenditure|budget)|OPERAND (?:being|as) '+determiner+head,form))


'''
  s=edit(s,'def sourced_upper_direction(',helper+'def sourced_upper_direction(')
 else:
  s=edit(s,"names=('id','sku','title','price','unit','stock','attributes')","names=('id','title','price','unit','stock')")
  s=edit(s,"v=path_read(row,owner[field])\n                    good=v is not MISSING", "v=path_read(row,owner[field])\n                    prior_owner=mapping.get('variants') if entry[0]=='variants' else mapping\n                    previous=path_read(row,prior_owner[field])\n                    if previous is not MISSING and stable(previous)!=stable(v):raise ValueError('record repair changed a present source coordinate')\n                    good=v is not MISSING")
  s=edit(s,"upper_direction=has_upper_money_direction(origin_text,gap['original']['value'],gap['original']['unit'],self.state.plan)","upper_direction=has_upper_money_direction(monetary_spelling(gap['quote'],gap['original']['unit'],grouping=True),gap['original']['value'],gap['original']['unit'],self.state.plan)")
  s=edit(s,"if (not gap['single_operand'] or forbidden and not upper_direction) and replacement is None:return False", "if (not gap['single_operand'] or not upper_direction and (forbidden or not ordinary_spending_object(gap['quote'],gap['original']['value'],gap['original']['unit']))) and replacement is None:return False")
  start=s.index('def open_selection_cells(');end=s.index('\n\ndef unknown_selection_head',start)
  s=s[:start]+'''def open_selection_cells(part,event):
    """Keep open selection arguments apart from native closed local acts."""
    if type(event.get('vote')) is not bool:return []
    cells=[m for m in re.finditer(r'[^.!?;\\n,—–]+(?:[!?])?',part) if m[0].strip()]
    frames=[selection_cell(m[0].strip(),event['vote']) for m in cells]
    verbs=r'(?:buy|order|purchase|acquire|obtain|get|take|pick|choose|select)'
    anchored=any(frame and re.search(r'\\b'+verbs+r'\\b',m[0],re.I) for m,frame in zip(cells,frames))
    unbound=[]
    for match,frame in zip(cells,frames):
        if frame is not None:continue
        text=match[0].strip(' .!;,:—–-')
        if not text:continue
        form=words(text.replace('’',"'"))
        form=re.sub(r"\\b(that|this|it)'s\\b",r'\\1 is',form)
        if re.fullmatch(r'(?:this|that|it)(?: one)? is (?:[a-z]+ly )?(?:not )?(?:the )?one(?: for (?:me|us))?',form):continue
        action=re.search(r'\\b'+verbs+r' +(.+)$',form)
        open_object=action and not re.fullmatch(r'(?:this|that|it)(?: one| selection| order| proposal)?',action[1])
        modified=re.search(r'\\b(?!(?:this|that|the|it)\\b)[^\\W_][^\\s]* +ones?\\b',form)
        if anchored or open_object or modified:
            start=part.find(text,match.start());unbound.append({'quote':text,'range':[start,start+len(text)]})
    return unbound
''' + s[end:]
  helper='''def ordinary_spending_object(text,amount,currency):
    """A narrow nominal source may receive its same-operand relation readback."""
    phrase=words(monetary_spelling(text,currency,grouping=True)).strip(' .!;:')
    literal=r'(?<![\\w.])'+re.escape(str(amount))+r' +'+re.escape(currency.lower())+r'(?!\\w)'
    if len(re.findall(literal,phrase))!=1:return False
    phrase=re.sub(literal,'OPERAND',phrase)
    article=r'(?:(?:my|our|the|an?) )?'
    nominal=r'(?:(?:spending|hard|overall|total|absolute|upper) )?(?:budget|cap|ceiling|limit)'
    patterns=(article+nominal+r'(?: of| is|:)? OPERAND',r'(?:no more than|at most|up to) (?:an? )?OPERAND (?:outlay|spend|expenditure|budget)',r'OPERAND (?:being|as) '+article+nominal)
    return any(re.fullmatch(pattern,phrase) for pattern in patterns)


'''
  s=edit(s,'def has_upper_money_direction(',helper+'def has_upper_money_direction(')
 p.write_text(s)
