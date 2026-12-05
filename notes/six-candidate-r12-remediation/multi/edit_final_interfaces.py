from pathlib import Path
for name in ['agent','alternate']:
 p=Path('implementations/multi_optimizer')/(name+'.py');s=p.read_text();m=name=='agent';qt='quoted' if m else 'in_source';read='at' if m else 'path_read';missing='ABSENT' if m else 'MISSING'
 helper=r'''
def NO_EXEC(contract,description,observation):
    """Use only a declared, affirmative typed non-execution result contract."""
    row=contract.get('nonexecution')
    if not isinstance(row,dict):return False
    quote=row.get('quote');path=row.get('path');codes=row.get('codes')
    if not QUOTED(quote,description) or not isinstance(path,list) or not path or not isinstance(codes,list) or not codes:return False
    if any(not isinstance(part,str) or part not in quote for part in path):return False
    if re.search(r"\b(?:may|might|could|not necessarily|no guarantee)\b",quote,re.I) or not re.search(r'\b(?:does not run|did not run|not executed|no purchase was placed)\b',quote,re.I):return False
    if any(code not in {'invalid_arguments','unknown_tool','budget_exceeded'} or code not in quote for code in codes):return False
    actual=READ(observation,path)
    return isinstance(actual,str) and actual in codes

'''.replace('NO_EXEC','declared_nonexecution' if m else 'nonexecution_result').replace('QUOTED',qt).replace('READ',read)
 pos=s.index('class CandidateTable:' if m else 'class FrontierLedger:');s=s[:pos]+helper+s[pos:]
 if m:
  s=s.replace("offer.step<=event['step']","self.source_steps.get(offer.source,0)<=event['step']",1)
  s=s.replace("        if (not debt['single_operand']", "        if (not debt['single_operand']",1)
  # The fully parsed answer itself proves a single upper relation; do not make
  # its wording depend on the old generic represented-clause vocabulary.
  needle="            try:strict=bound_strictness(statement,value,unit,self.table.contract)\n            except ValueError:return False\n            if strict is None or not money_readback(statement,operands[0][1],unit,strict):return False"
  repl="""            if interval and set(interval)=={'upper'} and number(interval['upper']['value'])==value:
                strict=interval['upper']['strict']
            else:
                try:strict=bound_strictness(statement,value,unit,self.table.contract)
                except ValueError:return False
                if strict is None or not money_readback(statement,operands[0][1],unit,strict):return False"""
  s=s.replace(needle,repl,1)
  s=s.replace("definite=refusal is not ABSENT and refusal not in (None,False,'',[])","definite=refusal is not ABSENT and refusal not in (None,False,'',[]) or declared_nonexecution(result,self.table.tools[spec['tool']].get('description',''),observation)",1)
  s=s.replace("_COMPILE += \"Optional fallbacks.trigger", "_COMPILE += \"An optional result_contract.nonexecution={quote,path,codes} only binds actual interface-guaranteed invalid_arguments/unknown_tool/budget_exceeded codes which do not run. Arbitrary business errors remain effect-unknown. \"\n_COMPILE += \"Optional fallbacks.trigger",1)
 else:
  needle="            try:exclusive=money_operator(answer,amount,currency,self.state.plan)\n            except ValueError:return False\n            if exclusive is None or not spending_readback(answer,numbers[0][1],currency,exclusive):return False"
  repl="""            if interval and set(interval)=={'upper'} and dec(interval['upper']['value'])==amount:
                exclusive=interval['upper']['strict']
            else:
                try:exclusive=money_operator(answer,amount,currency,self.state.plan)
                except ValueError:return False
                if exclusive is None or not spending_readback(answer,numbers[0][1],currency,exclusive):return False"""
  s=s.replace(needle,repl,1)
  s=s.replace("rejected=refusal is not MISSING and refusal not in (None,False,'',[]) or error", "rejected=refusal is not MISSING and refusal not in (None,False,'',[]) or nonexecution_result(contract,self.state.tools[action['tool']].get('description',''),accepted['observation']) or error",1)
  s=s.replace('COMPILE += "A fallback trigger', 'COMPILE += "result_contract.nonexecution may bind {quote,path,codes} only for named invalid_arguments, unknown_tool or budget_exceeded observations with an actual affirmative no-execution declaration; other errors do not prove no order. "\nCOMPILE += "A fallback trigger',1)
 p.write_text(s)
