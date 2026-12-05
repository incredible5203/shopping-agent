"""Preserve literal compact unit spelling and native count ownership."""
from pathlib import Path
root=Path(__file__).resolve().parents[3]
for file,spelling,quotecheck,num,relation,result in [
 ('agent.py','monetary_source_form','quoted','number','verified_money_relation','money_interval_result'),
 ('alternate.py','monetary_spelling','in_source','dec','declared_money_interval','interval_vote')]:
 p=root/'implementations/multi_optimizer'/file;s=p.read_text()
 if file=='agent.py':
  old="    if grouping:\n        text=re.sub"
  new="    text=re.sub(r'(?<![\\w.])'+digits+r'(?='+re.escape(unit)+r'(?!\\w))',lambda m:m[1]+' ',text)\n    if grouping:\n        text=re.sub"
 else:
  old="    if not grouping:return moved\n"
  new="    moved=re.sub(r'(?<![\\w.])'+number+r'(?='+re.escape(currency)+r'(?!\\w))',lambda match:match[1]+' ',moved)\n    if not grouping:return moved\n"
 assert old in s;s=s.replace(old,new,1)
 s=s.replace("    represented={row['unit'] for row in rows}\n    for unit in set(","    represented={row['unit'].casefold() for row in rows}\n    for unit in set(",1)
 helper='source_comparison_units' if file=='agent.py' else 'comparison_literal_scales'
 s=s.replace(helper+"(source))-represented:",helper+"(source)):\n        if unit.casefold() in represented:continue",1)
 old="""            count=plan.get('question_limit') or {}
            if unit.casefold() in {'question','questions','message','messages'} and NUMBER(count.get('value'))==value and QUOTED(count.get('quote'),source) and encloses(count['quote']):owned=True
""".replace('NUMBER',num).replace('QUOTED',quotecheck)
 new="""            for item in plan.get('items',[]):
                quote=item.get('quote');quantity=NUMBER(item.get('quantity'))
                if str(item.get('kind','')).casefold()!=unit.casefold() or quantity is None or not QUOTED(quote,source) or not encloses(quote):continue
                actual=RELATION(quote,unit)
                if actual and RESULT({'unit':unit,**actual},quantity,unit) is True:owned=True
            count=plan.get('question_limit') or {};quote=count.get('quote')
            if unit.casefold() in {'question','questions','message','messages'} and QUOTED(quote,source) and encloses(quote):
                actual=RELATION(quote,unit);maximum=NUMBER(count.get('value'))
                if actual and maximum is not None and RESULT({'unit':unit,**actual},maximum,unit) is True:owned=True
""".replace('NUMBER',num).replace('QUOTED',quotecheck).replace('RELATION',relation).replace('RESULT',result)
 assert old in s;s=s.replace(old,new,1);p.write_text(s)
