from pathlib import Path
for name in ['agent','alternate']:
 p=Path('implementations/multi_optimizer')/(name+'.py');s=p.read_text();m=name=='agent'
 if m:
  old="return bool(re.fullmatch(determiner+head+r'(?: of| is|:)? OPERAND|(?:no more than|at most|up to) (?:an? )?OPERAND (?:outlay|spend|expenditure|budget)|OPERAND (?:being|as) '+determiner+head,form))"
  new="return bool(re.fullmatch(determiner+head+r'(?: of| is|:)? OPERAND|(?:no more than|at most|up to) (?:an? )?OPERAND (?:outlay|spend|expenditure|budget)|OPERAND (?:being|as) '+determiner+head+r'|'+determiner+r'OPERAND (?:upper limit|cap|ceiling)|'+determiner+r'(?:max(?:imum)?|top price)(?: is| of)? OPERAND',form))"
  s=s.replace(old,new)
  s=s.replace("        if (not debt['single_operand'] or not upper", "        approximate=bool(re.fullmatch(r'(?:(?:my|the) (?:budget|target) (?:is )?)?(?:around|approximately|about|roughly)\\s+[0-9]+(?:\\.[0-9]+)?\\s+'+re.escape(debt['budget']['unit'])+r'[.!]?',debt['quote'].strip(),re.I))\n        if (not debt['single_operand'] or not approximate and not upper",1)
  s=s.replace("        if len(operands)!=1:return False\n        value=number", "        interval=verified_money_relation(statement,unit)\n        if interval and (corrected or approximate):\n            self.table.money_bounds.append({'scope':'basket','unit':unit,'quote':statement,'source':source,**interval})\n            self.table.budget=None\n            strict=None\n        elif len(operands)!=1:return False\n        value=number",1)
  # replace the body now with an explicit interval branch, preserving existing readback fallback.
  a=s.index("        if not corrected and value!=number(debt['budget']['value']):");b=s.index("        self.table.pending=",a)
  s=s[:a]+'''        if not (interval and (corrected or approximate)):
            if not corrected and value!=number(debt['budget']['value']):return False
            try:strict=bound_strictness(statement,value,unit,self.table.contract)
            except ValueError:return False
            if strict is None or not money_readback(statement,operands[0][1],unit,strict):return False
            self.table.budget={'value':str(value),'unit':unit,'strict':strict,'quote':statement,'source':source}
'''+s[b:]
 else:
  s=s.replace("r'OPERAND (?:being|as) '+article+nominal)","r'OPERAND (?:being|as) '+article+nominal,article+r'OPERAND (?:upper limit|cap|ceiling)',article+r'(?:max(?:imum)?|top price)(?: is| of)? OPERAND')",1)
  s=s.replace("        if (not gap['single_operand'] or not upper_direction", "        approximate=bool(re.fullmatch(r'(?:(?:my|the) (?:budget|target) (?:is )?)?(?:around|approximately|about|roughly)\\s+[0-9]+(?:\\.[0-9]+)?\\s+'+re.escape(gap['original']['unit'])+r'[.!]?',gap['quote'].strip(),re.I))\n        if (not gap['single_operand'] or not approximate and not upper_direction",1)
  s=s.replace("        if len(numbers)!=1:return False\n        amount=dec", "        interval=declared_money_interval(answer,currency)\n        if interval and (replacement is not None or approximate):\n            self.state.money_bounds.append({'scope':'basket','unit':currency,'quote':answer,'source':source,**interval})\n            self.state.budget=None\n            exclusive=None\n        elif len(numbers)!=1:return False\n        amount=dec",1)
  a=s.index("        if replacement is None and amount!=dec(gap['original']['value']):");b=s.index("        self.state.pending=",a)
  s=s[:a]+'''        if not (interval and (replacement is not None or approximate)):
            if replacement is None and amount!=dec(gap['original']['value']):return False
            try:exclusive=money_operator(answer,amount,currency,self.state.plan)
            except ValueError:return False
            if exclusive is None or not spending_readback(answer,numbers[0][1],currency,exclusive):return False
            self.state.budget={'value':str(amount),'unit':currency,'strict':exclusive,'quote':answer,'source':source}
'''+s[b:]
 # Explain new native request cell without copying the other planner.
 marker='class OptimizerEpisode:' if m else 'class BasketFrontierAgent:'
 prompt='''\n_COMPILE += "\\nNative money_bounds is an optional list of independently sourced price intervals: {scope:basket|item,item:exact item key when item,unit:literal unit,quote:complete exact comparison,lower:{value,strict:boolean},upper:{value,strict:boolean}}. Omit an absent lower or upper. A floor or equality is not an upper budget. Use basket scope for total payable and exact item scope for that line; preserve every independent bound. An approximate target needs money_uncertainty and a bounded shopper clarification, not a fabricated tolerance. Do not mark an unrepresented monetary clause as context.\\n"\n\n'''
 # M1 actual prompt variable inspect first; it uses COMPILE not _COMPILE?
 if m:s=s.replace(marker,prompt+marker,1)
 else:
  # Own native source uses REQUEST_TEXT.
  pass
 p.write_text(s)
