from pathlib import Path
for name in ['agent','alternate']:
 p=Path('implementations/multi_optimizer')/(name+'.py');s=p.read_text();m=name=='agent'
 if m:
  s=s.replace("if not selected_loss_declaration(fallback.get('trigger'),self.query)","if not selected_loss_declaration(row.get('trigger'),self.query)")
  # Remove phrase-specific R18 additions. Legacy grammar stays a compatibility
  # recognizer, while registered_money_slot supplies structural authority.
  s=s.replace("+determiner+head+r'|'+determiner+r'OPERAND (?:upper limit|cap|ceiling)|'+determiner+r'(?:max(?:imum)?|top price)(?: is| of)? OPERAND'", "+determiner+head")
 else:
  s=s.replace(",article+r'OPERAND (?:upper limit|cap|ceiling)',article+r'(?:max(?:imum)?|top price)(?: is| of)? OPERAND'",'')
  s=s.replace("if action['role'] in ('cart_view','detail','offer'):","if action['role']=='cart_view':",1)
 helper=r'''
def SLOT(text,value,unit):
    """A closed monetary nominal can receive its missing comparison.

    This is syntax/operand ownership, not a financial-head synonym catalogue.
    Predicative/relational residuals outside the nominal remain unresolved.
    The runtime must still register the exact debt and validate the answer.
    """
    form=NORM(text.replace('’',"'"),unit,True).strip(' .!;:')
    amount=r'(?<![\w.])'+re.escape(str(value))+r'\s+'+re.escape(unit)+r'(?!\w)'
    if len(re.findall(amount,form))!=1:return False
    form=re.sub(amount,'MONEY',form)
    token=r'[^\W\d_]+(?:[-][^\W\d_]+)*'
    # Closed noun-phrase constructors: determiner + attributed amount + nominal,
    # or possessed/determined nominal with an of/is/: monetary complement.
    nominal=token+r'(?:\s+'+token+r'){0,6}'
    forbidden=r'\b(?:not|no|never|unless|if|and|or|must|should|without|to|than|under|over|below|above|at|around|approximately|about|roughly|exactly|equal|between)\b'
    if re.search(forbidden,form,re.I):return False
    return bool(re.fullmatch(r'(?:(?:my|our|the|an?)\s+)(?:MONEY\s+'+nominal+r'|'+nominal+r'\s+(?:of|is|:)\s+MONEY)',form,re.I))

'''.replace('SLOT','registered_money_slot' if m else 'registered_spending_slot').replace('NORM','monetary_source_form' if m else 'monetary_spelling')
 pos=s.index('def sourced_upper_direction(' if m else 'def has_upper_money_direction(');s=s[:pos]+helper+s[pos:]
 if m:
  s=s.replace("not nominal_money_source(debt['quote'],debt['budget']['value'],debt['budget']['unit'])", "not (registered_money_slot(debt['quote'],debt['budget']['value'],debt['budget']['unit']) or nominal_money_source(debt['quote'],debt['budget']['value'],debt['budget']['unit']))",1)
  s=s.replace("if getattr(self,'terminal_cause',None) or set(self.model.OPENROUTER_CONTROLS)","if getattr(self,'terminal_cause',None) or self.model.pin in self.model.global_disabled or set(self.model.OPENROUTER_CONTROLS)",1)
 else:
  s=s.replace("not ordinary_spending_object(gap['quote'],gap['original']['value'],gap['original']['unit'])", "not (registered_spending_slot(gap['quote'],gap['original']['value'],gap['original']['unit']) or ordinary_spending_object(gap['quote'],gap['original']['value'],gap['original']['unit']))",1)
  s=s.replace("if getattr(self,'route_stop',None) or set(self.policy.OPENROUTER_CONTROLS)","if getattr(self,'route_stop',None) or self.policy.pin in self.policy.disabled or set(self.policy.OPENROUTER_CONTROLS)",1)
 p.write_text(s)
