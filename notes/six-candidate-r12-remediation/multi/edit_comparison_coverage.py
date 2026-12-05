"""Finite source-operand ownership repair; never a currency vocabulary."""
from pathlib import Path
root=Path(__file__).resolve().parents[3]
for filename,coverage,spelling,quote_check,numeric,relation,helper in [
 ('agent.py','verify_money_coverage','monetary_source_form','quoted','number','verified_money_relation','source_comparison_units'),
 ('alternate.py','price_interval_coverage','monetary_spelling','in_source','dec','declared_money_interval','comparison_literal_scales')]:
 p=root/'implementations/multi_optimizer'/filename;text=p.read_text()
 marker='def '+coverage+'(rows,source,plan):'
 insert='''def HELPER(source):
    """Find literal operands of supported comparisons without guessing a unit.

    This is source coverage, not a financial classification: an independently
    named dimension may own the same syntax through its native predicate.
    """
    numeric=r'[0-9]+(?:,[0-9]{3})*(?:\\.[0-9]+)?'
    literal=r'[^\\s\\d,;.!?<>:=]+'
    operator=r'(?<!\\w)(?:at least|at most|no less than|not less than|no more than|not more than|less than|more than|greater than|cheaper than|dearer than|equal to|equals|exactly|minimum(?: of)?|maximum(?: of)?|lower limit(?: of)?|upper limit(?: of)?|floor(?: of)?|up to|under|below|over|above|between|from)(?!\\w)\\s*|(?<![\\w<>=!])(?:>=|<=|[<>≥≤=])\\s*'
    for match in re.finditer(operator,source,re.I):
        suffix=source[match.end():]
        # The first endpoint of a range may inherit the second endpoint's unit.
        inherited=re.match(numeric+r'\\s+(?:and|to)\\s+',suffix,re.I)
        if inherited:suffix=suffix[inherited.end():]
        operand=re.match(r'(?:'+numeric+r')\\s*('+literal+r')(?=$|\\s|[.,;!?])',suffix)
        if operand is None:
            operand=re.match('('+literal+r')\\s*(?:'+numeric+r')(?=$|\\s|[.,;!?])',suffix)
        if operand:yield operand[1]


'''.replace('HELPER',helper)
 assert marker in text and 'def '+helper not in text
 text=text.replace(marker,insert+marker)
 # Keep all old native-unit coverage. Add a check for other comparison scales
 # with genuinely sourced field ownership, not a money-head guess.
 start=text.index(marker);end=text.index('\n\ndef ',start+1)
 part=text[start:end]
 part+='''
    represented={row['unit'] for row in rows}
    for unit in set(HELPER(source))-represented:
        normalized=SPELLING(source,unit,True)
        currency_owners=[row['quote'] for row in rows if row['unit']==unit]
        for key in ('budget','money_uncertainty','voucher'):
            row=plan.get(key)
            if isinstance(row,dict) and row.get('unit')==unit and QUOTED(row.get('quote'),source):currency_owners.append(row['quote'])
        for operand in re.finditer(r'(?<![\\w.])([0-9]+(?:\\.[0-9]+)?)\\s+'+re.escape(unit)+r'(?!\\w)',normalized):
            value=NUMBER(operand[1]);owned=False
            def encloses(quote):
                quote=SPELLING(quote,unit,True)
                return normalized.count(quote)==1 and normalized.index(quote)<=operand.start() and operand.end()<=normalized.index(quote)+len(quote)
            if any(encloses(quote) for quote in currency_owners):continue
            for rule in plan.get('predicates',[]):
                field=str(rule.get('field','')).replace('_',' ');quote=rule.get('quote')
                if rule.get('unit')!=unit or NUMBER(rule.get('value'))!=value or not field or field.startswith('@') or not QUOTED(quote,source) or not encloses(quote):continue
                if field.casefold() in {'budget','price','total','cost'}:continue
                name=re.search(r'(?<!\\w)'+re.escape(field)+r'(?!\\w)',quote,re.I)
                if not name:continue
                actual=RELATION(quote[name.end():],unit)
                bound={'value':str(value),'strict':rule.get('op') in {'lt','gt'}}
                expected={'lower':bound.copy(),'upper':bound.copy()} if rule.get('op')=='eq' else {'lower' if rule.get('op') in {'gt','ge'} else 'upper':bound} if rule.get('op') in {'lt','le','gt','ge'} else None
                if actual==expected:owned=True;break
            count=plan.get('question_limit') or {}
            if unit.casefold() in {'question','questions','message','messages'} and NUMBER(count.get('value'))==value and QUOTED(count.get('quote'),source) and encloses(count['quote']):owned=True
            if not owned:raise ValueError('an independent comparison has an unrepresented literal unit')
'''.replace('HELPER',helper).replace('SPELLING',spelling).replace('QUOTED',quote_check).replace('NUMBER',numeric).replace('RELATION',relation)
 text=text[:start]+part+text[end:];p.write_text(text)
