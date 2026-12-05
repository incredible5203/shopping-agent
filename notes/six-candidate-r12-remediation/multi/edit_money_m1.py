from pathlib import Path
for name in ['alternate']:
 p=Path('implementations/multi_optimizer')/(name+'.py');s=p.read_text();m=name=='agent';num='number' if m else 'dec';norm='monetary_source_form' if m else 'monetary_spelling';fn='verified_money_relation' if m else 'declared_money_interval'
 helper=r'''
def FN(text,unit):
    """Finite source grammar for a complete price interval, not a decoded label.

    Return None on unexplained residual text. Units are literal; every operand
    must belong to this relation. No tolerance is inferred for an approximation.
    """
    if not isinstance(text,str) or not isinstance(unit,str) or not unit:return None
    surface=NORM(text.replace('’',"'"),unit,True).strip(' .!;')
    surface=re.sub(r"^(?:please\s+)?(?:(?:my|the|its|it|this)\s+)?(?:total|budget|price|cost|amount|spending)(?:\s+(?:limit|cap|ceiling|floor|target))?\s*(?:is|must be|should be|of|:|=)?\s*",'',surface,flags=re.I)
    surface=re.sub(r"^I\s+(?:want|need)\s+to\s+(?:spend|pay)\s+",'',surface,flags=re.I)
    surface=re.sub(r"^(?:it\s+)?(?:must|should)\s+be\s+",'',surface,flags=re.I)
    n=r'([0-9]+(?:\.[0-9]+)?)';u=re.escape(unit);operand=n+r'\s+'+u+r'(?!\w)'
    pair=re.fullmatch(r'(?:between\s+'+n+r'(?:\s+'+u+r')?\s+and\s+|from\s+'+n+r'(?:\s+'+u+r')?\s+to\s+)'+operand,surface,re.I)
    if pair:
        a=NUM(pair[1] or pair[2]);b=NUM(pair[3])
        return {'lower':{'value':str(a),'strict':False},'upper':{'value':str(b),'strict':False}} if a<=b else None
    # Own the outer denial before inspecting its embedded comparison.
    negative=r"(?:nothing\s+|(?:I\s+)?(?:do not|don't|will not|won't|cannot|can't)\s+(?:buy|get|purchase|take|spend|pay)(?:\s+(?:me\s+)?anything)?\s+|(?:it\s+)?(?:must|should)\s+not\s+(?:be|cost)\s+|no\s+)"
    patterns=[
      ('lower',False,negative+r'(?:under|below|less than|cheaper than)\s+'),
      ('upper',False,negative+r'(?:over|above|more than|dearer than)\s+'),
      ('lower',False,r'(?:at least|minimum(?: of)?|lower limit(?: of)?|floor(?: of)?|no less than|not less than|>=|≥)\s*'),
      ('lower',True,r'(?:over|above|more than|greater than|>)\s*'),
      ('upper',False,r'(?:at most|maximum(?: of)?|upper limit(?: of)?|no more than|not more than|up to|<=|≤)\s*'),
      ('upper',True,r'(?:under|below|less than|cheaper than|<)\s*'),
      ('equal',False,r'(?:exactly|equal to|equals|=)\s*')]
    for direction,strict,operator in patterns:
        match=re.fullmatch(operator+operand,surface,re.I)
        if match:
            bound={'value':str(NUM(match[1])),'strict':strict}
            return {'lower':bound.copy(),'upper':bound.copy()} if direction=='equal' else {direction:bound}
    return None


def INTERVAL_ROWS(rows,source,items):
    if rows is None:return []
    if not isinstance(rows,list):raise ValueError('money_bounds must be a list')
    result=[]
    for row in rows:
        if not isinstance(row,dict) or not QUOTED(row.get('quote'),source) or not isinstance(row.get('unit'),str):raise ValueError('money bound source is absent')
        parsed=FN(row['quote'],row['unit'])
        specified={k:row[k] for k in ('lower','upper') if k in row}
        if not parsed or not specified:raise ValueError('money interval is not a complete supported relation')
        for k,bound in specified.items():
            if not isinstance(bound,dict) or type(bound.get('strict')) is not bool or NUM(bound.get('value')) is None:raise ValueError('money interval needs typed bounds')
            specified[k]={'value':str(NUM(bound['value'])),'strict':bound['strict']}
        if specified!=parsed:raise ValueError('decoded money interval contradicts its complete source')
        scope=row.get('scope');item=str(row.get('item',''))
        if scope=='item':
            if item not in items or not (row['quote'] in items[item]['quote'] or re.search(r'(?<!\w)'+re.escape(items[item]['kind'])+r'(?!\w)',row['quote'],re.I)):raise ValueError('item price interval lacks exact item scope')
        elif scope!='basket' or len(items)>1 and not re.search(r'\b(?:total|together|combined|basket|spend|pay)\b',row['quote'],re.I):raise ValueError('total money interval lacks basket scope')
        result.append({**row,**specified})
    return result


def INTERVAL_TEST(row,amount,unit):
    if amount is None or unit!=row['unit']:return None
    for side in ('lower','upper'):
        bound=row.get(side)
        if bound:
            limit=NUM(bound['value'])
            if (amount<limit if side=='lower' else amount>limit) or amount==limit and bound['strict']:return False
    return True

'''.replace('FN',fn).replace('NORM',norm).replace('NUM',num).replace('QUOTED','quoted' if m else 'in_source').replace('INTERVAL_ROWS','verified_money_bounds' if m else 'native_price_intervals').replace('INTERVAL_TEST','money_interval_result' if m else 'interval_vote')
 insert=s.index('def bound_strictness(' if m else 'def money_operator(');s=s[:insert]+helper+s[insert:]
 # Guard full outer lower negation adjoining the literal operand, even when the
 # legacy source scan operates over the complete multi-clause query.
 marker="    comparisons=[];unresolved=False" if m else None
 start=s.index('def bound_strictness(' if m else 'def money_operator(')
 pos=s.index("    operand=",start) if m else s.index("    tokens=",start)
 # inspect next stage if M1 differs
 guard=r'''    lower_denial=r"(?:nothing\s+|(?:I\s+)?(?:do not|don't|will not|won't|cannot|can't)\s+(?:buy|get|purchase|take)(?:\s+(?:me\s+)?anything)?\s+|(?:it\s+)?(?:must|should)\s+not\s+(?:be|cost)\s+|no\s+)(?:under|below|less than|cheaper than)\s+[0-9]+(?:\.[0-9]+)?\s+"+re.escape(unit)+r'(?!\w)'
    if re.search(lower_denial,text.replace('’',"'"),re.I):raise ValueError('negative lower comparison is not an upper spending limit')
'''
 s=s[:pos]+(guard if m else guard.replace("unit","currency").replace("text.replace","statement.replace"))+s[pos:]
 if m:
  s=s.replace("        self.budget = deepcopy(c.get('budget'))", "        self.money_bounds=verified_money_bounds(c.get('money_bounds',[]),self.query,self.items)\n        self.budget = deepcopy(c.get('budget'))",1)
  needle="        amount,unit=self.payable(lines)\n        if amount is None:"
  extra="""        for bound in self.money_bounds:
            scoped=lines if bound['scope']=='basket' else [line for line in lines if str(line['item'])==str(bound['item'])]
            if not scoped:continue
            money,denomination=self.payable(scoped)
            vote=money_interval_result(bound,money,denomination)
            if vote is not True:(failed if vote is False else unknown).append('money interval')
"""
  s=s.replace(needle,extra+needle,1)
  s=s.replace("'question_limit'}\n            for clause", "'question_limit','money_bounds'}\n            for clause",1)
 else:
  s=s.replace("        self.budget=deepcopy(c.get('budget'));", "        self.money_bounds=native_price_intervals(c.get('money_bounds',[]),self.request,self.items)\n        self.budget=deepcopy(c.get('budget'));",1)
  needle="        if not partial:\n            amount,unit=self.price(lines,step)"
  extra="""        if not partial:
            for interval in self.money_bounds:
                group=lines if interval['scope']=='basket' else [l for l in lines if str(l['item'])==str(interval['item'])]
                if not group:continue
                payable,currency=self.price(group,step)
                verdict=interval_vote(interval,payable,currency)
                votes.append(0 if verdict is None else 1 if verdict else -1)
                if verdict is not True:reasons.append('money interval')
"""
  s=s.replace(needle,extra+needle,1)
 p.write_text(s)
