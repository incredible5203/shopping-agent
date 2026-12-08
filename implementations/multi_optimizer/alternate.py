"""Independent best-first basket frontier for observed ORO shopping worlds.

This implementation has its own ledger, propagation rules and controller. The
JSON boundary is intentionally compatible with the external shopping fixtures;
no optimizer implementation or private runtime is imported.
"""
from __future__ import annotations

from copy import deepcopy
from decimal import Decimal, InvalidOperation
from heapq import heappop, heappush
from os import getenv
import hashlib
import json
import difflib
import re
import sys
import time

from src.agent.proxy_client import ProxyClient

BUILD_FAMILY = 'multi_optimizer'
IMPLEMENTATION_ID = 'multi_optimizer.basket_frontier.v25'
STOP_STAGES=('extraction','compile','coverage','selection','dispatch','post_observation')
MISSING = object()


def stable(obj):
    return json.dumps(obj,ensure_ascii=False,sort_keys=True,default=str,separators=(',',':'))


def path_read(obj,route,otherwise=MISSING):
    if not isinstance(route,list):return otherwise
    cursor=obj
    for token in route:
        if type(token) not in (str,int):return otherwise
        try:cursor=cursor[int(token)] if isinstance(cursor,list) else cursor[token]
        except (KeyError,IndexError,TypeError,ValueError):return otherwise
    return cursor


def path_write(obj,route,value):
    if not isinstance(route,list) or not route:raise ValueError('missing writable argument route')
    current=obj
    for token in route[:-1]:
        if isinstance(current,list):current=current[int(token)]
        else:current=current.setdefault(token,{})
    current[int(route[-1]) if isinstance(current,list) else route[-1]]=deepcopy(value)


def dec(value):
    if type(value) not in (str,int,float,Decimal):return None
    if isinstance(value,str) and not re.fullmatch(r'[-+]?(?:\d+(?:\.\d*)?|\.\d+)',value.strip()):return None
    try:
        result=Decimal(str(value));return result if result.is_finite() else None
    except (InvalidOperation,ValueError):return None


def words(value):
    return ' '.join(value.casefold().split()) if isinstance(value,str) else value


def in_source(fragment,source):
    return isinstance(fragment,str) and bool(fragment.strip()) and fragment in (source if isinstance(source,str) else stable(source))


class CellDebt(ValueError):
    """A frontier validation failure that names one exact contract cell.

    ``path`` addresses the cell in the model's own answer, ``value`` is what the
    answer held there and ``source`` the request span the cell must come from.
    A same-model repair is asked to change only the named cells.
    """
    def __init__(self,message,path,value=MISSING,source=None):
        super().__init__(message);self.path=[step for step in path];self.value=value;self.source=source


# A bare template token is a slot the model left unfilled, never a value.
UNFILLED_TOKEN=re.compile(r'^\s*(?:<[^<>]{1,80}>|\{\{[^{}]*\}\}|\$[A-Za-z_]\w*)\s*$')


def unfilled(value):
    return value is None or value==[] or isinstance(value,str) and bool(UNFILLED_TOKEN.match(value))


def unit_spelling(unit):
    """A unit's spelling without case, separators or a plural ending: scale and currency words remain."""
    spoken=re.sub(r'[\s_\-]+',' ',str(unit or '')).casefold().strip()
    return ' '.join(re.sub(r'(?<=[a-z]{2})s$','',word) for word in spoken.split(' ') if word)


def count_quantity(value,kind=None):
    """{value,unit} is a quantity only for a count unit; any other unit stays unaccepted.

    A unit that is the item's own head noun ("set" of the kind "sets") counts
    the items themselves; a packaging unit of another noun stays unaccepted.
    """
    if type(value) is int:return value
    # A note beside the count ("source": "default") is not a quantity term.
    if isinstance(value,dict) and type(value.get('value')) is int and set(value)<={'value','unit','quote','source','note'} and all(isinstance(value.get(key),str) for key in ('source','note') if key in value):
        unit=unit_spelling(value.get('unit'))
        head=unit_spelling(kind.split()[-1]) if isinstance(kind,str) and kind.split() else None
        if unit in ('','unit','item','piece','pc','each','ea','count','qty') or unit==head:return value['value']
    return value


def price_unit_literals(request,interfaces):
    """Unit phrases that follow a number in the request and that the store itself names for its prices."""
    descriptions=' '.join(str(row.get('description','')) for row in interfaces).casefold()
    found=[]
    for match in re.finditer(r'(?<![\w.])[0-9][0-9,]*(?:\.[0-9]+)?\s+((?:[A-Za-z][\w.]*\s+){0,2}[A-Za-z][\w.]*)',str(request or '')):
        tokens=match.group(1).split()
        for size in range(len(tokens),0,-1):
            phrase=' '.join(tokens[:size]).rstrip('.')
            if len(phrase)>1 and re.search(r'(?<!\w)'+re.escape(phrase.casefold())+r'(?!\w)',descriptions):
                if phrase not in found:found.append(phrase)
                break
    return found


COUNT_WORDS={'two':2,'three':3,'four':4,'five':5,'six':6,'seven':7,'eight':8,'nine':9,'ten':10,'eleven':11,'twelve':12,'dozen':12}


def stated_count(text,count):
    """The request text itself states this count for an item."""
    spoken=str(text or '').casefold()
    if re.search(r'(?<![\w.])'+str(count)+r'(?![\w.])',spoken):return True
    return any(number==count and re.search(r'(?<!\w)'+word+r'(?!\w)',spoken) for word,number in COUNT_WORDS.items())


def spoken_literal(value):
    return ' '.join(re.sub(r'[_\-]+',' ',str(value)).casefold().split())


def source_excludes(quote,value):
    """The quote excludes this value with an exclusion verb before it or a rejection predicate after it."""
    spoken=spoken_literal(quote);target=spoken_literal(value)
    for match in re.finditer(r'(?<![\w])'+re.escape(target)+r'(?![\w])',spoken):
        clause=re.split(r'[.;!?]|\bbut\b',spoken[:match.start()])[-1]
        if re.search(r"\b(?:cross(?:es|ing)? off|rul(?:e|es|ed|ing) out|exclud(?:e|es|ing)|leav(?:e|es|ing) out|steer clear of|skip(?:s|ping)?|avoid(?:s|ing)?|pass(?:es|ing)? on|drop(?:s|ping)?|refuse|reject|ban)\b",clause):return True
        after=spoken[match.end():]
        if re.match(r"\s*(?:\w+\s+){0,3}(?:is|are)\s+(?:a\s+)?(?:no go|off the table|not an option|out of the question|a deal ?breaker|unacceptable|out)\b|\s*(?:\w+\s+){0,3}(?:can|may|should|must)\s+stay\s+on\s+the\s+shelf\b|\s*(?:\w+\s+){0,3}(?:won't|will not)\s+do\b|\s*(?:is|are)?\s*not for me\b",after):return True
    return False


def source_literal_domain(rule,index):
    """A hard requirement's domain comes from the literal its own quote states.

    The value (rejoined with its unit when the model split them) must be words
    of the quote, every one_of member too; a unit must be the quote's own unit;
    and the operator keeps the quote's polarity: a positive operator never
    names a value the quote negates, and an exclusion names a negated value.
    Internal coordinates (@stock, @price, ...) and Boolean flags are checked
    by their own owners.
    """
    field=str(rule.get('field',''));quote=str(rule.get('quote',''));spoken=spoken_literal(quote)
    if field.startswith('@'):return
    # A comparison against a listing the quote itself names takes its value
    # from that opened listing, never from the compiled placeholder.
    if isinstance(rule.get('reference'),dict) and str(rule['reference'].get('id') or '').strip() in re.findall(r'[\w-]+',quote):return
    values=rule.get('value') if isinstance(rule.get('value'),list) else [rule.get('value')]
    values=[value for value in values if type(value) is not bool and value is not None]
    if not values:return
    unit=rule.get('unit') if isinstance(rule.get('unit'),str) else ''
    for value in values:
        text=spoken_literal(value)
        forms=[text]
        if unit.strip():forms=[spoken_literal(str(value)+unit),spoken_literal(str(value)+' '+unit)] if dec(value) is not None else [text,spoken_literal(str(value)+' '+unit),spoken_literal(str(value)+unit)]
        if dec(value) is not None and not unit.strip():
            number=str(dec(value).normalize()) if dec(value)!=dec(value).to_integral() else str(int(dec(value)))
            forms+=[number]+[word for word,count in COUNT_WORDS.items() if count==dec(value)]
        # A flag value (yes/no) is stated by its field's own words in the quote.
        if not unit.strip() and isinstance(value,str) and value.strip().casefold() in ('yes','no','true','false') and field.strip() and set(re.findall(r'[\w]+',spoken_literal(field)))<=set(re.findall(r'[\w]+',spoken)):continue
        # A unitless word value may restate the quote's own words in another order.
        if not unit.strip() and isinstance(value,str) and re.findall(r'[\w%+/.-]+',text) and set(re.findall(r'[\w%+/.-]+',text))<=set(re.findall(r'[\w%+/.-]+',spoken)):continue
        if not any(form and re.search(r'(?<![\w.])'+re.escape(form)+r'(?![\w])',spoken) for form in forms):
            if unit.strip() and any(form and re.search(r'(?<![\w.])'+re.escape(form)+r'(?![\w])',spoken) for form in [text]):raise CellDebt('the requirement unit is not the unit its quote states',['predicates',index,'unit'],rule.get('unit'),quote)
            raise CellDebt('the requirement value is not stated in its own quote',['predicates',index,'value'],rule.get('value'),quote)
    if isinstance(rule.get('value'),list) and rule.get('op')!='one_of' and len(values)>1:return
    stated=[str(value) for value in values]
    negated=negated_literals(quote,stated)
    if rule.get('op') in ('eq','one_of') and negated:raise CellDebt('a positive requirement names a value its quote excludes',['predicates',index,'op'],rule.get('op'),quote)
    if rule.get('op')=='ne' and not all(value in negated or source_excludes(quote,value) for value in stated):raise CellDebt('an exclusion names a value its quote does not exclude',['predicates',index,'op'],rule.get('op'),quote)


def frontier_contract_shape(raw,request,interfaces):
    """Normalise only the protocol shape of a compiled frontier contract.

    Empty or null slots and paths are unbound, unfilled template arguments are
    unbound, null optional collections are empty, a count quantity object is
    its count, a unit spelling folds onto the request's own literal and model
    paraphrase notes leave ``unresolved``. Meaning is never changed here: a
    source-quoted unresolved clause, an unknown unit or a non-count quantity
    stays as written and is judged by validation.
    """
    if not isinstance(raw,dict):return raw
    c=deepcopy(raw)
    for field in ('choice_groups','fallbacks','relations','opening_claims','duties','clarifications','money_bounds','predicates','items','actions'):
        if field in c and c[field] is None:c[field]=[]
    for field in ('eligibility_by_item','eligibility'):
        if field in c and c[field] is None:c[field]={}
    notes=list(c['notes']) if isinstance(c.get('notes'),list) else []
    if isinstance(c.get('unresolved'),list):
        kept=[]
        for row in c['unresolved']:
            text=row.strip().rstrip('.;!?').strip() if isinstance(row,str) else None
            if text is not None and not in_source(text,request):notes.append(row)
            else:kept.append(row)
        c['unresolved']=kept
    if notes:c['notes']=notes
    for item in c.get('items') or []:
        if isinstance(item,dict) and 'quantity' in item:item['quantity']=count_quantity(item['quantity'],item.get('kind'))
    def prune(mapping,keep=()):
        if not isinstance(mapping,dict):return mapping
        out={}
        for key,value in mapping.items():
            if key in keep:out[key]=value;continue
            if isinstance(value,dict):value=prune(value,keep)
            if value is None or value==[]:continue
            out[key]=value
        return out
    for action in c.get('actions') or []:
        if not isinstance(action,dict):continue
        for key in [key for key,value in action.items() if value is None and key not in ('role','tool','item')]:action.pop(key)
        if isinstance(action.get('slots'),dict):action['slots']={key:route for key,route in action['slots'].items() if not unfilled(route)}
        for key in ('records','cart'):
            if isinstance(action.get(key),dict):action[key]=prune(action[key],keep=('rows',))
        # A quantity-less cart claim without a quote from its own tool's
        # description can never be granted, so it is the same as no claim.
        if isinstance(action.get('cart'),dict) and action['cart'].get('mode')=='variant_membership' and (unfilled(action['cart'].get('quote')) or not in_source(action['cart'].get('quote'),next((str(row.get('description','')) for row in interfaces if isinstance(row,dict) and row.get('name')==action.get('tool')),''))):action['cart'].pop('mode')
        # A unit path that is the price's own cell names the amount, not a unit.
        if isinstance(action.get('records'),dict) and action['records'].get('price') and action['records'].get('unit')==action['records']['price']:action['records'].pop('unit')
        if isinstance(action.get('scope'),dict):action['scope']=prune(action['scope'])
        if isinstance(action.get('payable'),dict):action['payable']=prune(action['payable'])
        if isinstance(action.get('args'),dict):action['args']={key:value for key,value in action['args'].items() if not unfilled(value)}
    # A decline scope whose quote states no search count is the terminal
    # decline rule restated, not a bounded stopping rule (model-chosen
    # searches cannot supply the missing count).
    scope=c.get('decline_scope')
    if isinstance(scope,dict) and not re.search(r'\bafter\s+(?:exactly\s+|at most\s+)?(\d+)\s+(?:searches|queries)\b',str(scope.get('quote') or ''),re.I):c.pop('decline_scope')
    # An integer rank on each objective criterion orders the criteria; it is
    # not a value order, so the criteria are sorted by it and it is dropped.
    objective=c.get('objective')
    if isinstance(objective,dict) and isinstance(objective.get('criteria'),list) and objective['criteria'] and all(isinstance(row,dict) and type(row.get('order')) is int for row in objective['criteria']):
        ranks=[row['order'] for row in objective['criteria']]
        if len(set(ranks))==len(ranks):objective['criteria']=[{key:value for key,value in row.items() if key!='order'} for _,row in sorted(zip(ranks,objective['criteria']),key=lambda pair:pair[0])]
    literals=price_unit_literals(request,interfaces)
    # A price path without a unit binding takes the literal unit its own tool
    # description states for that price, when the request uses the same literal.
    described={row.get('name'):' '.join(str(row.get('description','')).split()) for row in interfaces if isinstance(row,dict)}
    for action in c.get('actions') or []:
        records=action.get('records') if isinstance(action,dict) else None
        if not isinstance(records,dict) or not isinstance(records.get('price'),list) or not records['price'] or records.get('unit') or records.get('unit_literal'):continue
        text=described.get(action.get('tool'),'');field=str(records['price'][-1])
        for literal in literals:
            sentence=next((piece.strip() for piece in re.findall(r'[^.]+\.?',text) if re.search(r'(?<!\w)'+re.escape(field)+r'(?!\w)',piece) and re.search(r'(?<!\w)'+re.escape(literal)+r'(?!\w)',piece)),None)
            if sentence:records['unit_literal']=literal;records['unit_quote']=sentence;break
    budget=c.get('budget')
    if isinstance(budget,dict) and isinstance(budget.get('unit'),str):
        same=[literal for literal in literals if unit_spelling(literal)==unit_spelling(budget['unit'])]
        if len(same)==1:budget['unit']=same[0]
    # A reference with no listing or field, or naming only its own predicate
    # or an interface, is unbound; a predicate that restates the budget itself (same amount and
    # unit on a price coordinate, quoting the budget's clause or a span of it)
    # is the budget, not a second requirement.
    duplicates=set();kept=[];tool_names={row.get('name') for row in interfaces if isinstance(row,dict) and row.get('name')}
    for rule in c.get('predicates') or []:
        if isinstance(rule,dict) and 'reference' in rule and (rule['reference'] is None or isinstance(rule['reference'],dict) and all(unfilled(value) or value=='' for value in rule['reference'].values()) or isinstance(rule['reference'],dict) and (not rule['reference'].get('id') or rule['reference'].get('id')==rule.get('key') or rule['reference'].get('id') in tool_names) and not rule['reference'].get('sku')):rule.pop('reference')
        if isinstance(rule,dict) and isinstance(budget,dict) and rule.get('field') in ('@payable_total','@price') and rule.get('op') in ('le','lt') and dec(rule.get('value')) is not None and dec(rule.get('value'))==dec(budget.get('value')) and unit_spelling(rule.get('unit'))==unit_spelling(budget.get('unit')) and budget_restatement(rule.get('quote'),budget.get('quote',''),request):
            duplicates.add(str(rule.get('key','')));continue
        kept.append(rule)
    if duplicates:
        c['predicates']=kept
        for clause in c.get('clauses') or []:
            if isinstance(clause,dict) and isinstance(clause.get('targets'),list) and set(map(str,clause['targets']))&duplicates:
                clause['targets']=list(dict.fromkeys(['budget' if str(t) in duplicates else t for t in clause['targets']]))
    for row in c.get('money_bounds') or []:
        if isinstance(row,dict) and isinstance(row.get('unit'),str):
            same=[literal for literal in literals if unit_spelling(literal)==unit_spelling(row['unit'])]
            if len(same)==1:row['unit']=same[0]
    # A ceiling-only money bound on the budget's own clause, amount and unit
    # is the budget read again, not a second interval.
    if isinstance(budget,dict) and isinstance(c.get('money_bounds'),list):
        c['money_bounds']=[row for row in c['money_bounds'] if not (isinstance(row,dict) and row.get('lower') is None and isinstance(row.get('upper'),dict) and dec(row['upper'].get('value')) is not None and dec(row['upper'].get('value'))==dec(budget.get('value')) and unit_spelling(row.get('unit'))==unit_spelling(budget.get('unit')) and budget_restatement(row.get('quote'),budget.get('quote',''),request))]
    # An objective clause targeting the objective's own criterion fields
    # targets the objective.
    if isinstance(objective,dict) and objective.get('mode') not in (None,'none') and isinstance(objective.get('criteria'),list):
        fields={row.get('field') for row in objective['criteria'] if isinstance(row,dict)}
        for clause in c.get('clauses') or []:
            if isinstance(clause,dict) and clause.get('kind')=='objective' and isinstance(clause.get('targets'),list) and clause['targets'] and set(clause['targets'])<=fields and str(clause.get('quote','')).strip().rstrip('.;!?')==str(objective.get('quote','')).strip().rstrip('.;!?'):clause['targets']=['objective']
    # A predicate's money unit spelling folds onto the request's own literal.
    for rule in c.get('predicates') or []:
        if isinstance(rule,dict) and isinstance(rule.get('unit'),str):
            same=[literal for literal in literals if unit_spelling(literal)==unit_spelling(rule['unit'])]
            if len(same)==1:rule['unit']=same[0]
    # A bare money-uncertainty flag (a quote, no operand) beside no budget
    # leaves the budget to the code's own source recovery.
    if not c.get('budget') and isinstance(c.get('money_uncertainty'),dict) and set(c['money_uncertainty'])<={'quote'}:c.pop('money_uncertainty')
    # A JSON truth value spelled as a string is that truth value.
    for rule in c.get('predicates') or []:
        if isinstance(rule,dict) and rule.get('op') in ('eq','ne') and isinstance(rule.get('value'),str) and rule['value'].strip().casefold() in ('true','false'):rule['value']=rule['value'].strip().casefold()=='true'
    return c


def budget_restatement(quote,budget_quote,request):
    """One money clause read twice: the same quote, or verbatim spans one inside the other."""
    if not isinstance(quote,str):return False
    if quote.strip().rstrip('.;!?')==str(budget_quote).strip().rstrip('.;!?'):return True
    spans=[text.strip().rstrip('.;!?').strip() for text in (quote,budget_quote) if in_source(text,request)]
    return len(spans)==2 and all(spans) and (spans[0] in spans[1] or spans[1] in spans[0])


# Cells a validator-guided repair may not change unless they were cited.
REPAIR_DIFF_FIELDS=('items','predicates','budget','objective','same_seller','question_limit','duties','money_bounds','relations','choice_groups','fallbacks','eligibility_by_item','eligibility','decline_scope','voucher','money_uncertainty','clarifications','opening_claims','clauses','unresolved')


def repair_projection(raw,request,interfaces,cited):
    shaped=frontier_contract_shape(raw,request,interfaces)
    if not isinstance(shaped,dict):return stable(shaped)
    view={field:deepcopy(shaped.get(field)) for field in REPAIR_DIFF_FIELDS}
    for path in cited:
        cursor=view
        for step in path[:-1]:
            cursor=path_read(cursor,[step],None) if not isinstance(cursor,dict) else cursor.get(step)
            if cursor is None:break
        if isinstance(cursor,dict) and path[-1] in cursor:cursor[path[-1]]='<cited>'
        elif isinstance(cursor,list) and type(path[-1]) is int and 0<=path[-1]<len(cursor):cursor[path[-1]]='<cited>'
    # Row order and an absent, null or empty optional collection are shape:
    # rows compare as a multiset once the cited cell is marked.
    for field,value in view.items():
        if value in (None,[],{}):view[field]=None
        elif isinstance(value,list):view[field]=sorted(value,key=stable)
    return stable(view)


def message_value(observation):
    if not isinstance(observation,dict) or len(observation)<2:return observation
    leaves=[key for key in ('reply','message','answer','response','text','value') if key in observation]
    if len(leaves)!=1 or type(observation[leaves[0]]) not in (str,bool):return observation
    transport=set(observation)-set(leaves)
    if not transport.issubset({'sent','questions_remaining','from','error'}):return observation
    checks={'error':lambda x:x is None,'sent':lambda x:x is True,'questions_remaining':lambda x:type(x) is int and x>=0,'from':lambda x:x=='shopper'}
    if any(not checks[key](observation[key]) for key in transport):return observation
    return observation[leaves[0]]


def explanation_requested(source):
    """Strip closed request preliminaries, then classify the clause's own act.

    Modal/politeness/additive preliminaries cannot carry the act; the first
    remaining verb must request an explanation or a reason. A negated request
    and incidental reason nouns create no duty.
    """
    preliminary=re.compile(r"please|kindly|also|additionally|just|then|too|so|could|can|would|will|you|[a-z]+ly",re.I)
    for clause in re.split(r'[.!?;\n]|\b(?:and|but|then)\b',source.replace('’',"'"),flags=re.I):
        tokens=re.findall(r"[a-z']+",clause.casefold())
        if not tokens:continue
        if tokens[0] in ('no','never',"don't") or tokens[:2]==['do','not']:continue
        index=0
        while index<len(tokens)-1 and preliminary.fullmatch(tokens[index]) and tokens[index] not in ('explain','justify'):index+=1
        act=tokens[index:]
        if act[0] in ('explain','justify'):return True
        rest=' '.join(act)
        if re.match(r"(?:tell|give|provide|include|add) (?:me )?(?:(?:a|the|your|some) )?(?:[a-z']+ ){0,3}(?:reason|rationale|explanation|justification|reasoning)\b",rest):return True
        if re.match(r'(?:tell me|say|let me know) why\b',rest):return True
        if re.match(r"(?:i|i'd|i would) (?:want|need|like) (?:(?:a|an|the|your) )?(?:reason|rationale|explanation|justification|reasoning)\b",' '.join(tokens)):return True
    return False


def grounded_reason(shape,facts,require_claims=False):
    """Fit actual grounded facts to an actual supported reason schema."""
    if require_claims and (shape.get('type') not in (None,'object') or not isinstance(shape.get('properties',{}).get('claims'),dict)):return None
    summary='; '.join(field+'='+value for field,value,evidence in facts)
    if shape.get('type')=='string':return summary if summary and argument_ok(summary,shape) else None
    if shape.get('type') not in (None,'object'):return None
    properties=shape.get('properties',{});result={}
    if 'summary' in properties:result['summary']=summary
    if 'claims' in properties:
        item=properties['claims'].get('items',{});members=item.get('properties',{});field_schema=members.get('field',{})
        allowed=field_schema.get('enum');description=field_schema.get('description','')
        if allowed is None:
            declared=re.search(r'\bOne of\s+([^.]*)',description,re.I)
            if declared:allowed=[v.strip() for v in declared[1].split(',')]
        rows=[]
        for field,value,evidence in facts:
            if allowed is not None and field not in allowed:continue
            row={key:field if key=='field' else value if key=='value' else evidence for key in members if key in {'field','value','evidence','quote'}}
            if argument_ok(row,item):rows.append(row)
        result['claims']=rows
        if require_claims and not rows:return None
    return result if result and (result.get('summary') or result.get('claims')) and argument_ok(result,shape) else None


def complete_object_content(envelope):
    """Preserve the actual billed envelope; the content must already be one bare JSON object.

    A fenced, prose-framed, multi-object or truncated reply is not unwrapped
    or closed here: the strict object parser rejects it and the bounded
    same-model repair asks again.
    """
    if not isinstance(envelope,dict):return envelope
    choices=envelope.get('choices')
    if not isinstance(choices,list) or not choices or not isinstance(choices[0],dict):
        result=deepcopy(envelope);result['choices']=[{'message':{'content':''}}]
        return result
    msg=choices[0].get('message',{})
    if not isinstance(msg,dict):
        result=deepcopy(envelope);result['choices'][0]['message']={'content':''}
        return result
    return envelope


def spending_readback(statement,numeric,currency,exclusive):
    statement=monetary_spelling(statement,currency)
    surface=re.sub(r"^\s*(?:it is|it's) (?:an? )?(?:hard )?upper limit:\s*(?:the total (?:must be|is) )?",'',statement,flags=re.I)
    explanation=re.search(r',?\s+and exactly ([0-9]+(?:\.[0-9]+)?)(?: +('+re.escape(currency)+r'))? is (fine|too much)[.!]*$',surface,re.I)
    if explanation:
        if dec(explanation[1])!=dec(numeric) or (explanation[3].lower()=='too much')!=exclusive:return False
        surface=surface[:explanation.start()]
    return instruction_shape(surface,[str(numeric),currency],['total'])


def scalar_reply(value):
    value=message_value(value)
    while isinstance(value,dict) and len(value)==1:
        key=next(iter(value))
        if key not in ('reply','message','answer','response','text','value'):return None
        value=value[key]
    return value if isinstance(value,str) else None


def plain_boolean(value):
    if type(value) is bool:return value
    text=scalar_reply(value)
    if text is None:return None
    text=words(text).strip(' .!')
    if text in ('yes','approved','go ahead','yes, go ahead','yes, go ahead and buy it','not a problem, go ahead'):return True
    if text in ('no','no, do not buy it',"no, don't buy it"):return False
    return None


def affirmative_literal(statement,fragment,wanted,semantic=False):
    if not in_source(fragment,statement) or not (in_source(str(wanted),fragment) or semantic and re.search(r'(?<!\w)'+re.escape(str(wanted))+r'(?!\w)',fragment,re.I)):return False
    occurrence=re.compile(r'(?<!\w)'+re.escape(str(wanted))+r'(?!\w)',re.I)
    mentions=[piece for piece in re.findall(r'[^.!?;,\n]+[.!?;,\n]*',statement) if occurrence.search(piece)]
    for piece in mentions:
        piece=re.sub(r'^\s*(?:(?:actually|hmm)\s+)?(?:no|not that one)(?:\s*[-:.,]\s*|\s+(?=(?:it|I|we|the)\b))','',piece,flags=re.I)
        prefix=piece[:occurrence.search(piece).start()]
        excluded=re.search(r'\b(?:unless|if|perhaps|maybe)\b',piece,re.I) or re.search(r"\b(?:no|not|without|never)\s+(?:(?:be|a|an|any)\s+)?$",prefix,re.I) or re.search(r"\b(?:don.t|do not|never|cannot|can.t)\s+(?:want|need|require|use|set|add|choose|change)\b",prefix,re.I)
        if excluded or '?' in piece:return False
    return bool(mentions)



def monetary_spelling(source,currency,grouping=False):
    number=r'([0-9]+(?:,[0-9]{3})*(?:\.[0-9]+)?)'
    moved=re.sub(r'(?<!\w)'+re.escape(currency)+r'[ \t]*'+number+r'(?!\w|\.[0-9])',lambda match:match[1]+' '+currency,source)
    moved=re.sub(r'(?<![\w.])'+number+r'(?='+re.escape(currency)+r'(?!\w))',lambda match:match[1]+' ',moved)
    if not grouping:return moved
    pattern=r'(?<![\w.])([0-9]{1,3}(?:,[0-9]{3})+(?:\.[0-9]+)?)\s*'+re.escape(currency)+r'(?!\w)'
    return re.sub(pattern,lambda match:match[1].replace(',','')+' '+currency,moved)


def financial_literal_coverage(statement,currency,contract):
    """A declared financial predicate cannot hide a different literal unit."""
    statement=monetary_spelling(statement,currency,True)
    model=contract if isinstance(contract,dict) else {};limits=source_count_limits(statement)
    for head in re.finditer(r'\b(?:total|budget|pay|spend|price|costs?)\b',statement,re.I):
        segment=re.split(r'[.!?;\n,]',statement[head.end():],1)[0];numeric=re.search(r'(?<![\w.])([0-9]+(?:\.[0-9]+)?)\s+',segment)
        if numeric is None:continue
        unit_text=segment[numeric.end():]
        if re.match(re.escape(currency)+r'(?!\w)',unit_text,re.I):continue
        allowance=model.get('question_limit') or {}
        if dec(allowance.get('value'))==dec(numeric[1]) and in_source(allowance.get('quote'),statement) and re.match(r'(?:questions?|messages?)(?!\w)',unit_text,re.I):continue
        # A source step/message ceiling owns its own count, with or without a compiled target.
        if any(dec(row['count'])==dec(numeric[1]) and words(numeric[0]+unit_text).startswith(words(row['operand'])) and words(row['operand']) in words(segment) for row in limits):continue
        witnessed=False
        for rule in model.get('predicates',[]):
            name=str(rule.get('field','')).replace('_',' ');scale=rule.get('unit')
            if name and not name.startswith('@') and name.casefold() not in ('budget','total','cost','price') and isinstance(scale,str) and scale and dec(rule.get('value'))==dec(numeric[1]) and in_source(rule.get('quote'),statement) and re.search(r'(?<!\w)'+re.escape(name)+r'(?!\w)',segment[:numeric.start()],re.I) and re.match(re.escape(scale)+r'(?!\w)',unit_text,re.I):witnessed=True
        if not witnessed:raise ValueError('a financial operand has an unknown literal scale')


def coupon_coordinate(prefix,suffix,quotation):
    if re.match(r'\s*(?:coupon|voucher|discount|off)(?!\w)',suffix,re.I):return 'discount'
    if re.search(r'\b(?:coupon|voucher|discount)(?:\s+(?:amount|value|worth|of|for))?\s*[:=]?\s*$',prefix,re.I):return 'discount'
    references=list(re.finditer(r'\b(?:coupon|voucher|discount)\b',prefix,re.I))
    comparison=r'(?:above|over|at least|greater than|>=|≥)'
    conditional=r'(?:(?:when|if|for|on)\s+(?:the\s+)?(?:subtotal|cart total|basket total|order total)\s+|applies to orders of\s+)?'
    if references and re.fullmatch(r'\s*'+conditional+comparison+r'\s*',prefix[references[-1].end():],re.I):return 'threshold'
    if re.search(r'\b(?:coupon|voucher|discount)\b',quotation,re.I) and re.fullmatch(r'\s*(?:when|if|for|on)\s+(?:the\s+)?(?:subtotal|cart total|basket total|order total)\s+'+comparison+r'\s*',prefix,re.I):return 'threshold'
    return None



def singular_cart_object(add_text,buy_text):
    """Token certificate: one singular object per add, one cart object per order.

    The noun may be variant, product, item or SKU. A numeral or any token of
    multiplicity/batch scope in the add declaration, or in the order's main
    sentence, withholds the exact-one certificate.
    """
    objects={'variant','product','item','sku','listing','offer'}
    containers={'cart','trolley','basket','bag'}
    plural={'two','three','four','five','several','multiple','many','unit','units','copies','pieces','each','per','every','all','both','batch','quantity','quantities'}
    add=re.findall(r"[a-z0-9]+",add_text.casefold());buy=re.findall(r"[a-z0-9]+",re.split(r'[.;]',buy_text)[0].casefold())
    # Whole-cart checkout scope ("every variant currently in the cart") is
    # the order's cart scope, not an insertion multiplicity: consume it.
    for i in range(len(buy)):
        if buy[i] in ('every','all','each'):
            j=i+1+(buy[i+1:i+3]==['of','the'])*2
            box=next((x for x in buy[j:] if x in containers),None)
            if j<len(buy) and buy[j].rstrip('s') in objects|{'line'} and box and any(x in ('in','from') for x in buy[j:buy.index(box,j)]):
                buy[i]='';buy[j]=buy[j].rstrip('s')
    buy=[x for x in buy if x]
    if {'except','excluding','some','first','only','partial'}&set(buy) or ('other' in buy and 'than' in buy):return False
    if plural&set(add) or any(x.isdigit() for x in add) or plural&set(buy) or any(x.isdigit() for x in buy):return False
    verbs=[i for i,x in enumerate(add) if x in ('add','put','place','insert')]
    if not verbs:return False
    rest=add[verbs[0]+1:]
    if not rest or rest[0] not in ('a','an','one','the','this','that'):return False
    head=rest[1:]
    while head and head[0] in ('specific','single','chosen','selected','product') and len(head)>1 and head[1] in objects|{'specific','single','chosen','selected','product'}:head=head[1:]
    if not head or head[0] not in objects:return False
    nouns=[i for i,x in enumerate(buy) if x in objects]
    return bool(nouns) and bool(containers&set(buy[nouns[0]:]))


def spoken_requirement(target,value,items=None):
    """Plain shopper wording for one requirement; no JSON, provenance or rule IDs."""
    if value is None:return 'nothing'
    if target=='budget' and isinstance(value,dict):
        return 'a budget '+{True:'below',False:'of at most'}.get(value.get('strict'),'of')+' '+str(value.get('value'))+', unit '+str(value.get('unit',''))
    if isinstance(value,dict) and value.get('field'):
        relation={'eq':'must be','ne':'must not be','lt':'must be below','le':'must be at most','gt':'must be above','ge':'must be at least','one_of':'must be one of'}.get(value.get('op'),'should match')
        shown=' or '.join(map(str,value['value'])) if isinstance(value.get('value'),list) else str(value.get('value'))
        owner=(items or {}).get(str(value.get('item')),{}).get('kind','item')
        return f"the {owner}'s {str(value['field']).replace('_',' ')} {relation} {shown}"+(' '+str(value['unit']) if value.get('unit') else '')
    if isinstance(value,dict):return value.get('quote') or 'the stated requirement'
    if isinstance(value,list):return 'the stated requirement'
    return str(value)


def disjunction_tokens(part,members):
    """Tokens owning an OR over exactly these members, or None.

    Member positions may be separated only by commas/`or`; the prefix and
    suffix may hold only exclusivity words. Any AND/negation token fails.
    """
    if not isinstance(members,list) or len(members)<2 or not all(isinstance(m,str) and m for m in members):return None
    tokens=re.findall(r"[a-z0-9']+|,",words(part.replace('’',"'")))
    if {'and','both','neither','nor','not','no','except','but','without'}&set(tokens):return None
    spans=[]
    for member in members:
        target=words(member).split();found=[i for i in range(len(tokens)) if tokens[i:i+len(target)]==target]
        if len(found)!=1:return None
        spans.append((found[0],found[0]+len(target)))
    spans.sort()
    for (_,end),(start,_) in zip(spans,spans[1:]):
        if not tokens[end:start] or set(tokens[end:start])-{',','or'} or 'or' not in tokens[spans[-2][1]:spans[-1][0]]:return None
    if set(tokens[:spans[0][0]])-{'either','only','just','one','of'} or set(tokens[spans[-1][1]:])-{',','only','nothing','else','no','others','other'}:return None
    return members+[x for x in ('either','only','just','one of','nothing else','no others','or') if re.search(r'\b'+x+r'\b',part,re.I)]


def exclusion_marker(part,literal):
    """The exclusion head in the few tokens before this literal, if any."""
    tokens=re.findall(r"[a-z']+",words(part.replace('’',"'")))
    target=words(literal).split()
    for i in range(len(tokens)):
        if tokens[i:i+len(target)]!=target:continue
        window=tokens[max(0,i-3):i]
        if window[-1:]==['be']:window=tokens[max(0,i-4):i-1]
        if len(window)>=2 and window[-1] in ('but','except') and window[-2] in ('anything','everything','any'):
            return re.search(window[-2]+r'\s+'+window[-1],part,re.I)[0]
        if window[-2:] in (['other','than'],['apart','from'],['different','from'],['except','for']):return ' '.join(window[-2:])
        if window[-1:] and window[-1] in ('not','no','without','except','excluding','avoid','never'):return re.search(r'\b'+window[-1]+r'\b',part,re.I)[0]
    return None


def natural_ceiling(answer,currency):
    """Subtract one ceiling comparator, its boundary consequence and role words.

    Nothing but punctuation and courtesy filler may remain. A second operand,
    a boundary on another amount or inconsistent strictness rejects it.
    """
    if not isinstance(answer,str) or not currency:return None
    # Relation words fold case; the literal currency spelling does not.
    unit=r'(?-i:'+re.escape(currency)+r')'
    text=' '+monetary_spelling(answer,currency,grouping=True)+' '
    found=list(re.finditer(r'(strictly\s+)?(under|below|less than|lower than|beneath|at most|no more than|not more than|up to|maximum|max)\s+(\d+(?:\.\d+)?)\s+'+unit+r'(?!\w)',text,re.I))
    if len(found)!=1:return None
    head=found[0];value=dec(head[3]);exclusive=bool(head[1]) or head[2].casefold() in ('under','below','less than','lower than','beneath')
    text=text[:head.start()]+' '+text[head.end():]
    # The exact boundary may be marked before ("exactly 30") or after ("30 itself").
    boundary=r'(?:(?:exactly|precisely)\s+(\d+(?:\.\d+)?)(?:\s+'+unit+r')?|(\d+(?:\.\d+)?)(?:\s+'+unit+r')?\s+(?:itself|exactly|on the dot))\s+is\s+(too much|too high|not (?:ok|okay|allowed|acceptable|fine)|excluded|ok|okay|allowed|acceptable|fine)'
    for match in re.finditer(boundary,text,re.I):
        if dec(match[1] or match[2])!=value or (match[3].casefold() in ('ok','okay','allowed','acceptable','fine'))==exclusive:return None
    text=re.sub(boundary,' ',text,flags=re.I)
    text=re.sub(r"\b(?:it is|it's|that is|this is)?\s*(?:an?|the|my)?\s*(?:upper (?:limit|bound)|cap|ceiling|maximum|spending limit)\b",' ',text,flags=re.I)
    if re.search(r'\d',text) or re.sub(r"\b(?:please|so|thanks|thank you|and)\b|[\s.,;:!]",'',text,flags=re.I):return None
    return {'upper':{'value':str(value),'strict':exclusive}}


def declared_money_interval(text,unit):
    """Finite source grammar for a complete price interval, not a decoded label.

    Return None on unexplained residual text. Units are literal; every operand
    must belong to this relation. No tolerance is inferred for an approximation.
    """
    if not isinstance(text,str) or not isinstance(unit,str) or not unit:return None
    surface=monetary_spelling(text.replace('’',"'"),unit,True).strip(' .!;')
    for contraction,expanded in {"can't":'cannot',"won't":'will not',"don't":'do not',"mustn't":'must not',"shouldn't":'should not',"couldn't":'could not',"wouldn't":'would not',"isn't":'is not',"that's":'that is'}.items():
        surface=re.sub(r'(?<!\w)'+re.escape(contraction)+r'(?!\w)',expanded,surface,flags=re.I)
    readback=re.fullmatch(r"(?:it is|it's) (?:an? )?(?:hard )?upper limit:\s*(.+?),?\s+and exactly ([0-9]+(?:\.[0-9]+)?)(?:\s+"+re.escape(unit)+r")? is (fine|too much)[.!]*",surface,re.I)
    if readback:
        relation=declared_money_interval(readback[1],unit)
        if relation and set(relation)=={'upper'} and dec(readback[2])==dec(relation['upper']['value']) and (readback[3].casefold()=='too much')==relation['upper']['strict']:return relation
        return None
    surface=re.sub(r"^(?:please\s+)?(?:(?:my|the|its|it|this)\s+)?(?:total|budget|price|cost|amount|spending)(?:\s+(?:limit|cap|ceiling|floor|target))?\s*(?:is|must be|should be|of|:|=)?\s*",'',surface,flags=re.I)
    surface=re.sub(r"^I\s+(?:want|need)\s+to\s+(?:spend|pay)\s+",'',surface,flags=re.I)
    surface=re.sub(r"^(?:it\s+)?(?:must|should)\s+be\s+",'',surface,flags=re.I)
    surface=re.sub(r'^each\s+[^.!?;]+?\s+(?:must|should)\s+cost\s+', '', surface, flags=re.I)
    surface=re.sub(r'^line total\s+(?:must be\s+)?', '', surface, flags=re.I)
    n=r'([0-9]+(?:\.[0-9]+)?)';u=re.escape(unit);operand=n+r'\s+'+u+r'(?!\w)'
    pair=re.fullmatch(r'(?:between\s+'+n+r'(?:\s+'+u+r')?\s+and\s+|from\s+'+n+r'(?:\s+'+u+r')?\s+to\s+)'+operand,surface,re.I)
    if pair:
        a=dec(pair[1] or pair[2]);b=dec(pair[3])
        return {'lower':{'value':str(a),'strict':False},'upper':{'value':str(b),'strict':False}} if a<=b else None
    # Own the outer denial before inspecting its embedded comparison.
    surface=re.sub(r'^(up to(?: and including)?|at most|no more than)(\s+.+?)\s+inclusive$',r'\1\2',surface,flags=re.I)
    negative=r"(?:nothing\s+|(?:I\s+)?(?:do not|don't|will not|won't|cannot|can't)\s+(?:buy|get|purchase|take|spend|pay)(?:\s+(?:me\s+)?anything)?\s+|(?:it\s+)?(?:must|should)\s+not\s+(?:be|cost)\s+|no\s+)"
    patterns=[
      ('lower',False,negative+r'(?:under|below|less than|cheaper than)\s+'),
      ('upper',False,negative+r'(?:over|above|more than|dearer than)\s+'),
      ('lower',False,r'(?:at least|minimum(?: of)?|lower limit(?: of)?|floor(?: of)?|no less than|not less than|>=|≥)\s*'),
      ('lower',True,r'(?:over|above|(?:more|greater|higher|pricier|dearer) than|>)\s*'),
      ('upper',False,r'(?:at most|maximum(?: of)?|upper limit(?: of)?|no more than|not more than|up to|<=|≤)\s*'),
      ('upper',True,r'(?:under|below|(?:less|lower|cheaper) than|<)\s*'),
      ('equal',False,r'(?:exactly|equal to|equals|=)\s*')]
    for direction,strict,operator in patterns:
        match=re.fullmatch(operator+operand,surface,re.I)
        if match:
            bound={'value':str(dec(match[1])),'strict':strict}
            return {'lower':bound.copy(),'upper':bound.copy()} if direction=='equal' else {direction:bound}
    # Product rejection and allowed-price assertions have opposite polarity.
    # Account for the entire governor and tail; an unknown word cannot be
    # skipped merely because an inner comparator is recognizable.
    for pattern,replacement in [(r'^at minimum\s+', 'minimum '),(r'^starting from\s+', 'at least ')]:
        reduced=re.sub(pattern,replacement,surface,flags=re.I)
        if reduced!=surface:return declared_money_interval(reduced,unit)
    postfix=re.fullmatch(operand+r'\s+(minimum|min|or more|or above|maximum|max|tops|or less|or below)',surface,re.I)
    if postfix:
        side='lower' if postfix[2].casefold() in {'minimum','min','or more','or above'} else 'upper'
        return {side:{'value':str(dec(postfix[1])),'strict':False}}
    q=r'(?:anything|(?:any|an?|the) (?:offer|item|product|variant|sku))'
    property_prefix=r'(?:(?:priced|costing|costs|that costs|that is priced|that is|is priced|for)\s+)?'
    denied=[]
    m=re.fullmatch(r'(?:not|never(?: anything)?)\s+(.+)',surface,re.I)
    if m:denied.append(m[1])
    m=re.fullmatch(r'(?:(?:I|we)\s+)?(?:(?:do|will|would|can|could|must|should) not|cannot|never)\s+(?:buy|get|purchase|take|accept|choose|order|pay|spend)(?:\s+(?:me\s+)?'+q+r')?\s+'+property_prefix+r'(.+)',surface,re.I)
    if m:denied.append(m[1])
    m=re.fullmatch(r'(?:(?:I|we)\s+)?(?:(?:will|would|must|shall)\s+)?(?:reject|refuse|exclude)\s+(?:'+q+r'\s+)?'+property_prefix+r'(.+)',surface,re.I)
    if m:denied.append(m[1])
    m=re.fullmatch(r'(?:nothing|no (?:offer|item|product|variant|sku))\s+'+property_prefix+r'(.+?)(?:\s+is (?:acceptable|allowed|suitable))?',surface,re.I)
    if m:denied.append(m[1])
    m=re.fullmatch(q+r'\s+'+property_prefix+r'(.+?)\s+is (?:a no-go|forbidden|unacceptable|not acceptable|not allowed|rejected)',surface,re.I)
    if m:denied.append(m[1])
    m=re.fullmatch(r'(?:not|never)\s+(?:a|one|any)\s+[^\W\d_]+\s+(.+)',surface,re.I)
    if m:denied.append(m[1])
    m=re.fullmatch(r'(?:(?:it|(?:the|its|my) (?:price|cost|total))\s+)?(?:(?:must|should|can|could|will|would)\s+(?:not|never)|cannot)\s+(?:be|cost|fall|go|rise)\s+(.+)',surface,re.I)
    if m:denied.append(m[1])
    m=re.fullmatch(r'(?:(?:I|we|it)\s+)?(?:(?:must|should|can|could|will|would|do)\s+not|cannot)\s+(?:exceed|go beyond)\s+(.+)',surface,re.I)
    if m:denied.append('above '+m[1])
    m=re.fullmatch(r'(?:(?:the|its|my) (?:price|cost|total)|it)\s+(?:must|should)\s+never\s+(?:cost|be|fall|rise|go)\s+(.+)',surface,re.I)
    if m:denied.append(m[1])
    for body in denied:
        atom=declared_money_interval(body,unit)
        if atom and len(atom)==1:
            side=next(iter(atom));bound=atom[side]
            return {'lower' if side=='upper' else 'upper':{'value':bound['value'],'strict':not bound['strict']}}
    return None


def native_price_intervals(rows,source,items):
    if rows is None:return []
    if not isinstance(rows,list):raise ValueError('money_bounds must be a list')
    result=[]
    for row in rows:
        if not isinstance(row,dict) or not in_source(row.get('quote'),source) or not isinstance(row.get('unit'),str):raise ValueError('money bound source is absent')
        # The frontier reads a bound's own cost frame ("it has to cost at least
        # N") as the comparison it states; the grammar then owns the operand.
        relation=re.sub(r"^\s*(?:it\s+|this\s+|each\s+one\s+)?(?:has\s+to|have\s+to|must|should|needs?\s+to)\s+cost\s+",'',row['quote'],flags=re.I)
        parsed=declared_money_interval(relation,row['unit'])
        specified={k:row[k] for k in ('lower','upper') if k in row}
        if not parsed or not specified:raise ValueError('money interval is not a complete supported relation')
        for k,bound in specified.items():
            if not isinstance(bound,dict) or type(bound.get('strict')) is not bool or dec(bound.get('value')) is None:raise ValueError('money interval needs typed bounds')
            specified[k]={'value':str(dec(bound['value'])),'strict':bound['strict']}
        if specified!=parsed:raise ValueError('decoded money interval contradicts its complete source')
        scope=row.get('scope');item=str(row.get('item',''))
        basis=row.get('basis','unit_price' if scope=='item' else 'basket_payable')
        start=source.index(row['quote']);prefix=re.split(r'[.!?;\n]|\b(?:and|but)\b',source[:start],flags=re.I)[-1]
        if re.search(r"\b(?:nothing|not|no|never|anything)\s*$",prefix,re.I):raise ValueError('money quote omitted enclosing comparison scope')
        if scope=='item':
            same=[key for key,other in items.items() if other['kind'].casefold()==items.get(item,{}).get('kind','').casefold()]
            # A single requested item is the unique referent of an item interval.
            if item not in items or (len(items)>1 and row['quote'] not in items[item]['quote']) or len(same)>1 and (source.count(items[item]['quote'])!=1 or any(row['quote'] in items[k]['quote'] for k in same if k!=item)):raise ValueError('item interval lacks unique sourced referent')
            if basis not in {'unit_price','line_payable'} or basis=='line_payable' and not re.search(r'\bline total\b',row['quote'],re.I):raise ValueError('line payable differs from each unit price')
        elif scope!='basket' or basis!='basket_payable' or (len(items)>1 or any(i['quantity']>1 for i in items.values())) and not re.search(r'\b(?:total|together|combined|basket|spend|pay)\b',row['quote'],re.I):raise ValueError('total money interval lacks basket scope')
        result.append({**row,**specified,'basis':basis})
    return result


def comparison_literal_scales(source):
    """Find literal operands of supported comparisons without guessing a unit.

    This is source coverage, not a financial classification: an independently
    named dimension may own the same syntax through its native predicate.
    """
    numeric=r'[0-9]+(?:,[0-9]{3})*(?:\.[0-9]+)?'
    literal=r'[^\s\d,;.!?<>:=]+'
    operator=r'(?<!\w)(?:at least|at most|no less than|not less than|no more than|not more than|less than|more than|greater than|cheaper than|dearer than|equal to|equals|exactly|minimum(?: of)?|maximum(?: of)?|lower limit(?: of)?|upper limit(?: of)?|floor(?: of)?|up to|under|below|over|above|between|from)(?!\w)\s*|(?<![\w<>=!])(?:>=|<=|[<>≥≤=])\s*'
    for match in re.finditer(operator,source,re.I):
        suffix=re.sub(r'^(?:the|an?|my|our)\s+','',source[match.end():],flags=re.I)
        if match[0].strip().casefold() in {'from','between'} and not re.match(r'[^.!?;\n]*'+numeric+r'[^.!?;\n]*\b(?:and|to)\b[^.!?;\n]*'+numeric,suffix,re.I):continue
        # The first endpoint of a range may inherit the second endpoint's unit.
        inherited=re.match(numeric+r'\s+(?:and|to)\s+',suffix,re.I)
        if inherited:suffix=suffix[inherited.end():]
        operand=re.match(r'(?:'+numeric+r')\s*('+literal+r')(?=$|\s|[.,;!?])',suffix)
        if operand is None:
            operand=re.match('('+literal+r')\s*(?:'+numeric+r')(?=$|\s|[.,;!?])',suffix)
        if operand:yield operand[1]


COUNT_STEP_NOUN=r'(?:world\s+)?(?:steps?|actions?|moves?|turns?|(?:tool\s+)?calls?)'


def source_count_limits(source):
    """Own step and message ceilings from the actual request sentence.

    The comparator, its polarity and the counted noun are read from the source
    itself, so a dropped target or a context label can neither remove nor widen
    the limit. Each row carries the allowed count: n - 1 for a strict form.
    A count without a recognised ceiling comparator is not a row here.
    """
    rows=[];text=str(source or '').replace('’',"'")
    for sentence in re.finditer(r'[^.!?;\n]+[.!?;]?',text):
        part=sentence.group(0)
        for match in re.finditer(r'(?<![\w.,])(\d+)(\s+|-)('+COUNT_STEP_NOUN+r'|messages?|questions?|times)(?!\w)',part,re.I):
            noun=match.group(3).casefold();before=part[:match.start()];after=part[match.end():]
            # A hyphenated count ("a 38-step limit") is a ceiling only as the
            # modifier of a limit noun; its own comparator is that noun.
            if match.group(2)=='-':
                if noun=='times' or not re.match(r'\s*(?:limit|cap|ceiling|max(?:imum)?|allowance)\b',after,re.I) or re.search(r"\b(?:no|not|never|without)\b[^,]*$",before,re.I):continue
                count=int(match.group(1));kind='messages' if re.match(r'messages?$|questions?$',noun) else 'steps'
                rows.append({'kind':kind,'count':count,'strict':False,'allowed':count,'quote':part.strip(),'operand':match.group(0)})
                continue
            if noun=='times':
                if not re.search(r'\b(?:message|contact|ask|ping|text|email|write to)\s+(?:me|us)\b',part,re.I):continue
                kind='messages'
            else:kind='messages' if re.match(r'messages?$|questions?$',noun) else 'steps'
            if re.search(r'\b(?:no|not|never)\s+(?:fewer|less)\s+than\s*$|\bat least\s*$|\bminimum(?:\s+of)?\s*$',before,re.I):continue
            negation=r"\b(?:not|never|don't|do not|won't|will not|shouldn't|should not|mustn't|must not|cannot|can't|no)\b"
            comparator=re.search(r'\b(?:fewer|less)\s+than\s*$|\b(?:under|below)\s*$',before,re.I)
            if comparator:strict=True
            else:
                comparator=re.search(r'\b(?:at most|no more than|not more than|up to|within|inside|max(?:imum)?(?:\s+of)?|(?:a\s+)?total of)\s*$',before,re.I)
                strict=False
            if comparator:
                # A ceiling under its own negation ("do not use at most 3") is no ceiling.
                if re.search(negation,before[:comparator.start()],re.I):continue
            elif re.search(r"\b(?:don't|do not|never|won't|will not|shouldn't|should not|mustn't|must not|cannot|can't)\b[^,]*\bmore than\s*$",before,re.I):strict=False
            elif re.match(r'\s*(?:in total\s*)?,?\s*(?:at most|max(?:imum)?|tops|or (?:fewer|less)|no more)\b',after,re.I) and not re.search(negation,before,re.I):strict=False
            else:continue
            count=int(match.group(1))
            rows.append({'kind':kind,'count':count,'strict':strict,'allowed':max(0,count-1 if strict else count),'quote':part.strip(),'operand':match.group(0)})
    return rows


def property_source_interval(rule,source,with_source=False):
    """Verify a locally named property's complete relation in either order."""
    field=str(rule.get('field','')).replace('_',' ');quote=rule.get('quote');unit=rule.get('unit')
    if not field or field.startswith('@') or not isinstance(unit,str) or not unit or not in_source(quote,source) or source.count(quote)!=1:return None
    pattern=r'(?<!\w)'+re.escape(field)+r'(?!\w)'
    start=source.index(quote);prefix=re.split(r'[.!?;\n,]',source[:start])[-1]
    if re.search(r"\b(?:no|not|never|reject|refuse|exclude|don.t|cannot|can.t|unless|without|if)\b",prefix.replace('’',"'"),re.I):return None
    fragment=quote
    if not re.search(pattern,fragment,re.I):
        after=source[start+len(quote):]
        trailing=re.match(r'\s*(?:of\s+)?'+pattern,after,re.I)
        earlier=list(re.finditer(pattern,prefix,re.I))
        if trailing:fragment+=after[:trailing.end()]
        elif earlier and re.fullmatch(r'\s*(?:of|is|must be|should be)?\s*',prefix[earlier[-1].end():],re.I):fragment=prefix[earlier[-1].start():]+fragment
        else:return None
    if len(re.findall(pattern,fragment,re.I))!=1:return None
    owned_fragment=fragment
    fragment=re.sub(pattern,' ',fragment,flags=re.I)
    fragment=re.sub(r'^\s*(?:(?:with|having|has|whose|that has)\s+)?(?:(?:a|an|the)\s+)?(?:of\s+)?','',fragment,flags=re.I)
    fragment=re.sub(r'^\s*(?:is|must be|should be)\s+','',fragment,flags=re.I)
    fragment=re.sub(r'\s+of\s*$','',fragment,flags=re.I)
    interval=declared_money_interval(fragment.strip(),unit)
    return (interval,owned_fragment) if interval and with_source else interval


def price_interval_coverage(rows,source,plan):
    deferred={}
    owners=[r['quote'] for r in rows]
    for key in ('budget','money_uncertainty','voucher'):
        row=plan.get(key)
        if isinstance(row,dict) and in_source(row.get('quote'),source):owners.append(row['quote'])
    owners.extend(row['quote'] for row in plan.get('predicates',[]) if in_source(row.get('quote'),source))
    for unit in {r['unit'] for r in rows}:
        financial_literal_coverage(source,unit,plan)
        normalized_source=monetary_spelling(source,unit,True)
        normalized_owners=[monetary_spelling(quote,unit,True) for quote in owners]
        for operand in re.finditer(r'(?<![\w.])([0-9]+(?:\.[0-9]+)?)\s+'+re.escape(unit)+r'(?!\w)',normalized_source):
            if not any(normalized_source.count(quote)==1 and normalized_source.index(quote)<=operand.start() and operand.end()<=normalized_source.index(quote)+len(quote) for quote in normalized_owners):raise ValueError('an independent monetary operand is unrepresented')

    # A scanned first word of a multi-word literal unit ("US" of "US cents") is
    # that declared unit when a money bound or the budget declares it.
    declared=[row['unit'] for row in rows]+[plan['budget']['unit'] for _ in [0] if isinstance(plan.get('budget'),dict) and isinstance(plan['budget'].get('unit'),str)]
    scales=set()
    for unit in set(comparison_literal_scales(source)):
        longer=[name for name in declared if isinstance(name,str) and ' ' in name.strip() and name.split()[0]==unit and re.search(r'(?<![\w.])[0-9][0-9,]*(?:\.[0-9]+)?\s+'+re.escape(name)+r'(?!\w)',source)]
        scales.add(longer[0] if longer else unit)
    for unit in scales:
        normalized=monetary_spelling(source,unit,True)
        currency_owners=[row['quote'] for row in rows if row['unit']==unit]
        for key in ('budget','money_uncertainty','voucher'):
            row=plan.get(key)
            if isinstance(row,dict) and (row.get('unit')==unit or key=='money_uncertainty' and isinstance(plan.get('budget'),dict) and plan['budget'].get('unit')==unit) and in_source(row.get('quote'),source):currency_owners.append(row['quote'])
        for operand in re.finditer(r'(?<![\w.])([0-9]+(?:\.[0-9]+)?)\s+'+re.escape(unit)+r'(?!\w)',normalized):
            value=dec(operand[1]);owned=False
            def encloses(quote):
                quote=monetary_spelling(quote,unit,True)
                return normalized.count(quote)==1 and normalized.index(quote)<=operand.start() and operand.end()<=normalized.index(quote)+len(quote)
            if any(encloses(quote) for quote in currency_owners):continue
            before=re.split(r'[.!?;\n,]',normalized[:operand.start()])[-1]
            after=re.split(r'[.!?;\n,]',normalized[operand.end():],maxsplit=1)[0]
            if coupon_coordinate(before,after,''):continue
            for rule in plan.get('predicates',[]):
                field=str(rule.get('field','')).replace('_',' ');quote=rule.get('quote')
                if rule.get('unit')!=unit or dec(rule.get('value'))!=value or not field or field.startswith('@') or not in_source(quote,source) or not encloses(quote):continue
                if field.casefold() in {'budget','price','total','cost'}:continue
                name=re.search(r'(?<!\w)'+re.escape(field)+r'(?!\w)',quote,re.I)
                named=property_source_interval(rule,source)
                actual=named or declared_money_interval(quote,unit)
                bound={'value':str(value),'strict':rule.get('op') in {'lt','gt'}}
                expected={'lower':bound.copy(),'upper':bound.copy()} if rule.get('op')=='eq' else {'lower' if rule.get('op') in {'gt','ge'} else 'upper':bound} if rule.get('op') in {'lt','le','gt','ge'} else None
                if actual!=expected:continue
                if named:owned=True;break
                # A bare complete comparison has a represented source debt,
                # not a proven physical dimension. Only fresh observed-field
                # evidence and the actual registered source-role question clear it.
                start=source.index(quote);prefix=re.split(r'[.!?;\n]',source[:start])[-1]
                suffix=re.split(r'[.!?;\n]',source[start+len(quote):],maxsplit=1)[0]
                # Certify the complete positive proposition, rather than a
                # comparison embedded under an omitted refusal/condition/tail.
                if rule.get('hard',True) is False or rule.get('reference') or suffix.strip():continue
                positive=re.fullmatch(r'\s*(?:(?:please\s+)?(?:(?:I|we)\s+)?(?:require|need|want)\s+)?',prefix,re.I)
                if not positive and len(plan.get('items',[]))==1:
                    kind=plan['items'][0].get('kind','')
                    positive=isinstance(kind,str) and re.fullmatch(r'\s*(?:I|we)\s+(?:want|need|require)\s+(?:an?|one)\s+'+re.escape(kind)+r'\s+(?:with|having)\s+',prefix,re.I)
                if not positive:continue
                if re.search(r'\b(?:budget|total|spend|pay|costs?|price)\b',quote,re.I):continue
                if len(list(re.finditer(r'(?<![\w.])[0-9]+(?:\.[0-9]+)?\s+'+re.escape(unit)+r'(?!\w)',monetary_spelling(quote,unit,True))))!=1:continue
                deferred[str(rule.get('key',''))]={'rule':stable(rule),'proposition':(prefix+quote+suffix).strip()}
                owned=True;break
            for item in plan.get('items',[]):
                quote=item.get('quote');quantity=dec(item.get('quantity'))
                if str(item.get('kind','')).casefold()!=unit.casefold() or quantity is None or not in_source(quote,source) or not encloses(quote):continue
                actual=declared_money_interval(quote,unit)
                if actual and interval_vote({'unit':unit,**actual},quantity,unit) is True:owned=True
            # A source step or message ceiling owns its count operand itself.
            if any(row['count']==value and words(operand[0]) in words(row['quote']) and words(row['operand'])==words(operand[0]) for row in source_count_limits(source)):continue
            count=plan.get('question_limit') or {};quote=count.get('quote')
            if unit.casefold() in {'question','questions','message','messages'} and in_source(quote,source) and encloses(quote):
                maximum=dec(count.get('value'));scope=before+operand[0]
                residual=re.sub(r'\b(?:(?:no|not) (?:more|higher|pricier|dearer) than|not exceeding)\b','',before,flags=re.I)
                count_scope=re.sub(r'^\s*(?:please\s+)?(?:use|ask(?: me)?|send(?: me)?)\s+','',scope,flags=re.I)
                complete_count=declared_money_interval(count_scope,unit)
                try:strict=complete_count['upper']['strict'] if complete_count and set(complete_count)=={'upper'} else money_operator(scope,value,unit,atomic=True)
                except ValueError:strict=None
                if not re.search(r"\b(?:no|not|never|unless|without|cannot|can.t|don.t)\b",residual,re.I) and strict is not None and maximum is not None and (maximum<value or maximum==value and not strict):owned=True
            stop=plan.get('decline_scope') or {};quote=stop.get('quote')
            if unit.casefold() in {'searches','queries'} and in_source(quote,source) and encloses(quote):
                count=re.search(r'\bafter\s+(?:exactly\s+|at most\s+)?(\d+)\s+(?:searches|queries)\b',quote,re.I);actions=stop.get('searches')
                if count and value==dec(count[1]) and stop.get('stop')=='all_observed_fail' and isinstance(actions,list) and len(actions)==int(count[1]) and len({stable(action) for action in actions})==len(actions) and all(any(a.get('role')=='search' and a.get('tool')==action.get('tool') and stable(a.get('args',{}))==stable(action.get('args',{})) for a in plan.get('actions',[])) for action in actions):owned=True
            if not owned:
                # A hard categorical label of a named property owns its own literal
                # operand when its exact value repeats that number and literal
                # (a catalogue label such as "+/- 6.00"), never a money unit.
                budget_unit=str((plan.get('budget') or {}).get('unit','')).casefold()
                for rule in plan.get('predicates',[]):
                    labels=rule.get('value') if isinstance(rule.get('value'),list) else [rule.get('value')]
                    name=str(rule.get('field','')).replace('_',' ');quote=rule.get('quote')
                    if rule.get('op') in ('eq','one_of') and name and not name.startswith('@') and unit.casefold()!=budget_unit and in_source(quote,source) and encloses(quote) and re.search(r'(?<!\w)'+re.escape(name)+r'(?!\w)',quote,re.I) and any(isinstance(label,str) and unit in label and re.search(r'(?<![\w.])'+re.escape(operand[1])+r'(?![\w.])',label) for label in labels):
                        owned=True;break
            if not owned:raise ValueError('an independent comparison has an unrepresented literal unit')
    return deferred


def interval_vote(row,amount,unit):
    if amount is None or unit!=row['unit']:return None
    for side in ('lower','upper'):
        bound=row.get(side)
        if bound:
            limit=dec(bound['value'])
            if (amount<limit if side=='lower' else amount>limit) or amount==limit and bound['strict']:return False
    return True

def cap_context_proved(before,after,plan):
    """Compose represented nonmoney owners and a complete positive cap frame."""
    contract=plan if isinstance(plan,dict) else {};owners=[];plurals=[]
    for item in contract.get('items',[]):
        owners.extend([item.get('quote'),item.get('kind')])
        if type(item.get('quantity')) is int and item['quantity']>1 and isinstance(item.get('kind'),str):plurals.extend([item['kind']+'s',item['kind']+'es'])
    for row in contract.get('predicates',[]):
        if not str(row.get('field','')).startswith('@'):
            owners.append(row.get('quote'))
            named=property_source_interval(row,before+after,with_source=True)
            if named:owners.append(named[1])
    def negative_atoms(node,negative=False):
        if not isinstance(node,dict) or len(node)!=1:return set()
        tag=next(iter(node));part=node[tag]
        if tag=='atom':return {str(part)} if negative else set()
        if tag=='not':return negative_atoms(part,not negative)
        return set().union(*(negative_atoms(child,negative) for child in part)) if tag in {'all','any'} and isinstance(part,list) else set()
    negative=set().union(*(negative_atoms(tree) for tree in (contract.get('eligibility_by_item') or contract.get('eligibility') or {}).values()))
    owners.extend('not '+str(row['quote']) for row in contract.get('predicates',[]) if str(row.get('key')) in negative and isinstance(row.get('quote'),str))
    owners.extend(row.get('quote') for row in contract.get('duties',[]))
    owners.extend(row.get('quote') for row in contract.get('choice_groups',[]) or [])
    for key in ('question_limit','same_seller','objective'):
        row=contract.get(key)
        if isinstance(row,dict):owners.append(row.get('quote'))
    def residual(text):
        for item in contract.get('items',[]):
            kind=item.get('kind')
            if not isinstance(kind,str) or not kind:continue
            nominal=r'(?<!\w)(?:one|two|three|four|five|six|seven|eight|[0-9]+|an?|the)\s+((?:[^\W\d_]+(?:[-/][^\W\d_]+)*\s+){0,6})'+re.escape(kind)+r'(?:s|es)?(?!\w)'
            def own_nominal(match):
                # Functional negation/conditional words cannot become a noun
                # modifier and reverse the financial proposition's scope.
                return match[0] if re.search(r'\b(?:no|not|never|nothing|unless|if|without|only|neither|reject|refuse|prohibit|and|or|for|with|whose|that|which|a|an|the|one|two|three|four|five|six|seven|eight|each|both|either|of)\b',match[1],re.I) else 'one '
            text=re.sub(nominal,own_nominal,text,flags=re.I)
        for quote in sorted({q for q in owners+plurals if isinstance(q,str) and q},key=len,reverse=True):
            text=re.sub(r'(?<!\w)'+re.escape(quote)+r'(?!\w)',' ',text)
        text=' '.join(text.replace('’',"'").replace(',',' ').strip(' :').casefold().split())
        return re.sub(r'^(?:actually|currently|now)\s+','',text)
    lead=residual(re.split(r'[.!?;\n]',before)[-1]);tail=residual(re.split(r'[.!?;\n]',after,maxsplit=1)[0])
    explanation_tail=re.sub(r'^(?:and|also)\s+','',tail)
    owns_explanation=explanation_requested(explanation_tail) and not re.search(r'\b(?:and|but|then)\b',explanation_tail,re.I)
    attachments=r'(?:with|of|a|an|the|and|also|both|for (?:it|this|that)(?: one)?|(?:and )?in stock|(?:in )?(?:total|combined)|altogether|limit|mark|cap|ceiling)'
    if tail and not owns_explanation and not re.fullmatch(attachments+r'(?: '+attachments+r')*',tail):return False
    if not lead:return True
    for item in contract.get('items',[]):
        count=item.get('quantity')
        if type(count) is int:lead=re.sub(r'(?<!\w)'+re.escape(str(count))+r'(?!\w)','one',lead)
    # These are grammatical owners, not product/courtesy vocabulary. Their
    # actual item/formula/cardinality declarations still validate natively.
    lead=re.sub(r'\bfor (?:the )?(?:first|second|third|fourth|fifth|sixth|seventh|eighth) item\b',' ',lead)
    lead=re.sub(r'\b(?:that is|which is|whose|with|having|either|or|and|also|both|each|of|exactly)\b',' ',lead)
    lead=re.sub(r'\b(?:costing|priced|spending|a price)\s*$','',lead)
    lead=re.sub(r'\b(?:keeping|holding|maintaining)\s+(?:(?:the|its|my) )?(?:price|cost|total)\s*$','',lead)
    lead=re.sub(r'\s+(?:(?:a|the) )?(?:(?:combined|overall) )?total(?: (?:cost|price))?\s*$','',lead)
    lead=re.sub(r'\s+for\s*$','',lead)
    lead=' '.join(lead.split())
    if not lead:return True
    amount=r'(?:one|two|three|four|five|six|seven|eight|an?|the|some|both|each|anything)'
    purchase=r'(?:(?:please )?(?:buy|get|find|purchase|order|take)(?: me)?|i (?:need|want|would like))'
    if re.fullmatch(purchase+r'(?: '+amount+r')*',lead):return True
    # Strip only a subject and its copula/contraction; the next tokens must
    # be one request predicate and then only cardinal/article words.
    tokens=lead.replace("'d",' would').replace("'m",' am').replace("'re",' are').split()
    while tokens and tokens[0] in ('i','we','am','are'):tokens=tokens[1:]
    for request in (['need'],['want'],['would','like'],['looking','for'],['searching','for'],['shopping','for'],['after']):
        if tokens[:len(request)]==request and all(re.fullmatch(amount,x) for x in tokens[len(request):]):return True
    money_object=r'(?:it|this|that|(?:the|its|my) (?:price|cost|total))'
    # These are complete positive monetary propositions, including a condition
    # on the very price being enforced. They do not authorize a purchase or
    # remove an independent condition from the actual source ledger.
    if re.fullmatch(r'(?:yes(?: but)? )?(?:keep|hold|maintain) '+money_object,lead):return True
    if re.fullmatch(r'(?:yes )?(?:as long as|on condition that|only when|provided(?: that)?) '+money_object+r' (?:costs?|is|(?:must|should) be)',lead):return True
    return bool(re.fullmatch(r'(?:anything|spending|(?:please )?(?:spend|pay)|i (?:(?:can|may|will|would|could) )?(?:spend|pay)|(?:(?:the|its|my|our) )?(?:budget|cap|ceiling|limit)(?: is| of)?|(?:it|this|that|(?:the|its|my) (?:price|cost|total))(?: (?:must|should))? (?:be|costs?|stay|remain))',lead))


def money_operator(statement,amount,currency,plan=None,atomic=False):
    """Reduce a whole operand-scoped comparison to an upper-limit relation."""
    if not isinstance(statement,str) or not isinstance(currency,str) or not currency:return None
    statement=monetary_spelling(statement,currency)
    # A checked thousands-grouped literal of an indivisible minor unit
    # ("1,500 US cents") is one whole operand: no decimal-comma reading exists.
    # Other grouped literals keep their existing ambiguity (source debt).
    if re.search(r'\bcents?$',currency.strip(),re.I) and re.search(r'(?<![\w.,])[0-9]{1,3}(?:,[0-9]{3})+\s*'+re.escape(currency)+r'(?!\w)',statement):statement=monetary_spelling(statement,currency,True)
    if re.search(r'[0-9],[0-9]+\s*'+re.escape(currency)+r'(?!\w)',statement):return None
    if not atomic:financial_literal_coverage(statement,currency,plan)
    outcomes=set();unresolved=False
    lower_denial=r"(?:nothing\s+|(?:I\s+)?(?:do not|don't|will not|won't|cannot|can't)\s+(?:buy|get|purchase|take)(?:\s+(?:me\s+)?anything)?\s+|(?:it\s+)?(?:must|should)\s+not\s+(?:be|cost)\s+|no\s+)(?:under|below|less than|cheaper than)\s+[0-9]+(?:\.[0-9]+)?\s+"+re.escape(currency)+r'(?!\w)'
    if re.search(lower_denial,statement.replace('’',"'"),re.I):raise ValueError('negative lower comparison is not an upper spending limit')
    tokens=r'(?<![\w.])([0-9]+(?:\.[0-9]+)?)\s+'+re.escape(currency)+r'(?!\w)'
    for operand in re.finditer(tokens,statement,re.I):
        if dec(operand[1])!=dec(amount):
            if atomic:continue
            heading=re.split(r'[.!?;\n,]|\b(?:and|but)\b',statement[:operand.start()],flags=re.I)[-1]
            tail=re.split(r'[.!?;\n,]|\b(?:and|but)\b',statement[operand.end():],maxsplit=1,flags=re.I)[0]
            fragment=heading+operand[0]+tail;contract=plan if isinstance(plan,dict) else {};coupon=contract.get('voucher') or {}
            nearest=re.split(r'[0-9]+(?:\.[0-9]+)?\s+'+re.escape(currency)+r'(?!\w)',heading,flags=re.I)[-1]
            budget_role=re.search(r'\bbudget|\b(?:pay|spend|limit|ceiling|cap|total)\b',nearest,re.I)
            separate=bool(not budget_role and coupon_coordinate(heading,tail,coupon.get('quote','')))
            # An operand a native money bound encloses with its own value is
            # that bound's (a floor beside the ceiling), not a second budget.
            for row in contract.get('money_bounds') or []:
                quote=monetary_spelling(row.get('quote'),currency) if isinstance(row,dict) and isinstance(row.get('quote'),str) else ''
                if quote.strip() and statement.count(quote)==1 and statement.index(quote)<=operand.start() and operand.end()<=statement.index(quote)+len(quote) and any(dec((row.get(side) or {}).get('value'))==dec(operand[1]) for side in ('lower','upper') if isinstance(row.get(side),dict)):separate=True
            if not budget_role:
                for rule in contract.get('predicates',[])+contract.get('relations',[]):
                    ref=rule.get('reference');name=str(ref.get('id','')) if isinstance(ref,dict) else ''
                    pointer=r'(?:reference|benchmark)(?: item)?\s+'+re.escape(name)
                    assertion=re.search(r'\b'+pointer+r'\s+(?:costs?|is priced at|price is)\s*$',heading,re.I) or re.search(r'\b(?:cost|price) of (?:the )?'+pointer+r'\s+(?:is|:)\s*$',heading,re.I)
                    if name and ref.get('field')=='@price' and assertion:separate=True
            if separate:continue
            op=money_operator(fragment,operand[1],currency,plan,True)
            if op is None or dec(amount)>dec(operand[1]):raise ValueError('a different money operand has no compatible source owner')
            continue
        prefix=statement[:operand.start()];suffix=statement[operand.end():]
        proposition=re.split(r'[.!?;\n,]',prefix)[-1]+operand[0]+re.split(r'[.!?;\n,]',suffix,maxsplit=1)[0]
        complete=declared_money_interval(proposition,currency)
        if complete:
            if set(complete)!={'upper'}:raise ValueError('complete source relation is not solely an upper limit')
            bound=complete['upper']
            if dec(bound['value'])!=dec(amount):raise ValueError('source monetary amount changed')
            outcomes.add(bound['strict']);continue
        prefix=re.sub(r'\bnothing +(?=(?:over|above) *$)','not ',prefix,flags=re.I)
        # Match the entire nearest comparison before deciding its direction.
        operation=re.search(r"(?P<denial>(?:(?:not|never|do not|don't|cannot|can't|will not|won't|should not|shouldn't)\s+(?:(?:spend|pay|cost|going|go)\s+)?)?)"
            r"(?P<relation>(?:(?:<=|>=|[<>≤≥])|(?:no|not) (?:more|higher|less|lower|pricier|dearer) than|not exceeding|"
            r"(?:strictly )?(?:less|more|cheaper|higher|lower|greater|pricier|dearer) than(?: or equal to)?|"
            r"short of|(?:at or )?(?:strictly )?(?:under|below|beneath|over|above)(?: the)?|up to(?: and including)?|"
            r"at (?:most|least)|within|(?:a )?(?:maximum|minimum) of|exceeding|"
            r"(?:an? )?(?:upper|lower) limit of|(?:an? )?(?:ceiling|floor) of|(?:a )?hard limit of))\s*$",prefix,re.I)
        if operation:
            if re.search(r"\b(?:not|never|do not|don't)\s+(?:(?:pay|spend|go|going)\s+)?$",prefix[:operation.start()],re.I):raise ValueError('unbound outer money negation')
            op=words(operation['relation']);denied=bool(operation['denial'])
            relations={'short of':'lt','under':'lt','below':'lt','beneath':'lt','cheaper than':'lt','lower than':'lt','less than':'lt',
                'above':'gt','over':'gt','more than':'gt','higher than':'gt','greater than':'gt','pricier than':'gt','dearer than':'gt','exceeding':'gt','<':'lt','<=':'le','≤':'le','>':'gt','>=':'ge','≥':'ge'}
            base=op.removeprefix('strictly ').removesuffix(' the')
            if base.endswith(' or equal to'):relation='le' if base[:-12] in ('less than','cheaper than','lower than') else 'ge'
            elif base.startswith('at or '):relation='le' if base[6:] in ('under','below') else 'ge'
            elif re.fullmatch(r'(?:an? )?(?:upper limit|ceiling) of',base):relation='le'
            elif re.fullmatch(r'(?:an? )?(?:lower limit|floor) of',base):relation='ge'
            elif base in ('no pricier than','no dearer than','not pricier than','not dearer than','a hard limit of','hard limit of','no more than','not more than','no higher than','not higher than','not exceeding','up to','up to and including','at most','within','maximum of','a maximum of'):relation='le'
            elif base in ('at least','minimum of','a minimum of','no less than','not less than','no lower than','not lower than'):relation='ge'
            else:relation=relations[base]
            if denied:relation={'lt':'ge','le':'gt','gt':'le','ge':'lt'}[relation]
            if relation not in ('lt','le'):raise ValueError('a lower limit cannot be compiled as an upper budget')
            context_suffix=suffix;qualifier=re.match(r'\s+inclusive\b',suffix,re.I)
            if qualifier and relation=='le' and not denied:
                annotated=declared_money_interval(operation['relation']+' '+operand[0]+suffix[:qualifier.end()],currency)
                if annotated and set(annotated)=={'upper'} and annotated['upper']['strict'] is False and dec(annotated['upper']['value'])==dec(amount):context_suffix=suffix[qualifier.end():]
            if not cap_context_proved(prefix[:operation.start()],context_suffix,plan):return None
            outcomes.add(relation=='lt')
        else:
            trailing=re.match(r'\s*(or (less|under|below|cheaper|more|over|above|dearer)|at (?:the very )?(?:most|least)|max(?:imum)?\b|min(?:imum)?\b|tops\b)',suffix,re.I)
            if trailing:
                lower=bool((trailing[2] or '').casefold() in ('more','over','above','dearer') or trailing[1].casefold().startswith('min') or trailing[1].casefold().endswith('least'))
                denial=re.search(r"\b(?:not|never|do not|don't)\s+(?:(?:pay|spend)\s+)?$",prefix,re.I)
                if denial and re.search(r"\b(?:not|never|do not|don't)\s*$",prefix[:denial.start()],re.I):raise ValueError('unresolved double suffix denial')
                denied=bool(denial)
                if lower!=denied:raise ValueError('the suffix denotes a lower monetary limit')
                outcomes.add(denied)
            elif re.match(r'\s*cap\b',suffix,re.I) and re.search(r'\b(?:not|never|no)(?:\s+a)?\s*$',prefix,re.I):raise ValueError('a denied cap has no upper direction')
            elif re.search(r'(?:\bbudget(?:\s+(?:of|is|to))?(?:\s+now)?\s*[:=]?|\b(?:can|may)\s+(?:spend|pay))\s*$',prefix,re.I) or re.match(r"\s*(?:cap\b|being the most I(?:'|’)ll pay\b)",suffix,re.I):outcomes.add(False)
            # A labelled ceiling ("spending cap: N", "limit = N") is the same inclusive cap.
            elif re.search(r"(?:^|[(\[,;]\s*)(?:(?:spending|budget|price|total|hard)\s+)?(?:cap|limit|ceiling|maximum|max)\s*[:=]\s*$",prefix,re.I) and not re.search(r"\b(?:not|no|never|without)\b[^(\[,;]*$",prefix,re.I):outcomes.add(False)
            # An amount the shopper holds to spend ("I've got N to spend") is the same inclusive cap.
            elif re.search(r"\b(?:I|we)(?:'ve|’ve|\s+have)\s+got\s*$",prefix,re.I) and re.match(r'\s+(?:left\s+)?to\s+(?:spend|pay)\b',suffix,re.I):outcomes.add(False)
            else:unresolved=True
    if unresolved:return None
    if len(outcomes)>1:raise ValueError('inconsistent initial budget operator')
    return next(iter(outcomes)) if outcomes else None


def ordinary_spending_object(text,amount,currency):
    """A narrow nominal source may receive its same-operand relation readback."""
    phrase=words(monetary_spelling(text,currency,grouping=True)).strip(' .!;:')
    literal=r'(?<![\w.])'+re.escape(str(amount))+r' +'+re.escape(currency.lower())+r'(?!\w)'
    if len(re.findall(literal,phrase))!=1:return False
    phrase=re.sub(literal,'OPERAND',phrase)
    article=r'(?:(?:my|our|the|an?) )?'
    nominal=r'(?:(?:spending|hard|overall|total|absolute|upper) )?(?:budget|cap|ceiling|limit)'
    patterns=(article+nominal+r'(?: of| is|:)? OPERAND',r'(?:no more than|at most|up to) (?:an? )?OPERAND (?:outlay|spend|expenditure|budget)',r'OPERAND (?:being|as) '+article+nominal)
    return any(re.fullmatch(pattern,phrase) for pattern in patterns)



def registered_spending_slot(text,value,unit):
    """A closed monetary nominal can receive its missing comparison.

    This is syntax/operand ownership, not a financial-head synonym catalogue.
    Predicative/relational residuals outside the nominal remain unresolved.
    The runtime must still register the exact debt and validate the answer.
    """
    form=monetary_spelling(text.replace('’',"'"),unit,True).strip(' .!;:')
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

def has_upper_money_direction(statement,amount,currency,plan):
    """A fresh upper readback cannot erase an original non-upper relation."""
    try:exclusive=money_operator(statement,amount,currency,plan)
    except ValueError:return False
    if exclusive is not None:return True
    matches=list(re.finditer(r'(?<![\w.])(\d+(?:\.\d+)?)\s+'+re.escape(currency)+r'(?!\w)',statement))
    if len(matches)!=1 or dec(matches[0][1])!=dec(amount):return False
    term=matches[0];prefix=statement[:term.start()];suffix=statement[term.end():]
    relation=re.search(r'(?:not to exceed|capped at|at the very most|nothing beyond|(?:a )?budget topping out at)\s*$',prefix,re.I)
    if relation:return re.search(r"\b(?:not|never|no|do not|don't)\s*$",prefix[:relation.start()],re.I) is None
    inside=re.search(r'\bwithin (?:a )?$',prefix,re.I)
    if inside and re.match(r'\s+limit\b',suffix,re.I):return re.search(r'\b(?:not|never|no)\s*$',prefix[:inside.start()],re.I) is None
    if re.match(r'\s+as (?:my|the|an?) upper bound\b',suffix,re.I):return re.search(r'\b(?:not|never|no)\s*$',prefix,re.I) is None
    return False


def reply_object(value):
    if not isinstance(value,dict):raise ValueError('reply object is required')
    vote=value.get('reply',{})
    if not isinstance(vote,dict) or vote and (vote.get('answer') not in ('yes','no','unknown') or not isinstance(vote.get('quote'),str)):raise ValueError('typed reply vote is malformed')
    for key in ('revisions','unresolved','clauses'):
        rows=value.get(key,[])
        if not isinstance(rows,list) or any(not isinstance(row,dict) for row in rows):raise ValueError('reply '+key+' must be object rows')
    if 'clarification' in value and not isinstance(value['clarification'],dict):raise ValueError('clarification requires an object')
    return True


def relation_object(value):
    if not isinstance(value,dict):raise ValueError('listing interpretation needs an object')
    for key in ('meanings','values','bindings','availability','facts'):
        rows=value.get(key,[])
        if not isinstance(rows,list) or any(not isinstance(row,dict) for row in rows):raise ValueError('malformed listing interpretation '+key)
        # A null membership is an honest unknown (similar aisle wording proves
        # nothing either way); only a non-boolean claim is malformed.
        if key=='meanings' and any(row.get('member') is not None and type(row.get('member')) is not bool for row in rows):raise ValueError('membership is a boolean proposition')
    return True


def coverage_promise(text):
    """A tool declaration that its pages together hold every listing of its scope.

    Equivalent completeness wordings count; continuation-only, sampled, ranked
    or hedged wordings do not. This is coverage authority, not continuation.
    """
    t=' '.join(str(text or '').split())
    if not t or re.search(r"\b(?:not (?:exhaustive|complete|all)|incomplete|may (?:omit|miss|skip|leave out|not include)|(?:there )?may be more|bm25|only (?:the )?(?:top|first|best)|a few|a sample|some of|top[- ]?\d+|top (?:ten|five|three|results|matches|hits)|up to \d+ (?:results|matches|listings|items|products))\b",t,re.I):return False
    return bool(re.search(r"\b(?:exhaust\w*|entire catalog(?:ue)?|full[- ]catalog(?:ue)?|whole catalog(?:ue)?|all products|complete (?:results|set|list|enumeration)|full list)\b|\b(?:none|nothing)\b[^.;]{0,40}?\b(?:is |are )?(?:left out|omitted)\b|\b(?:lists|returns|contains?|contain)\s+every (?:matching )?(?:listing|product|item)\b|\bevery (?:matching )?(?:listing|product|item|match)\b[^.;]*\b(?:(?:is|are)\s+(?:returned|listed|included|shown)|appears)\b|\b(?:listings|products|items|matches)\b[^.;]*\b(?:are|is) all (?:returned|listed|included)\b",t,re.I))


def chain_end_declared(description,key):
    """The description says a null/absent continuation key ends the chain."""
    for sentence in re.split(r'(?<=[.;])\s+',str(description or '')):
        if re.search(r'(?<!\w)'+re.escape(str(key))+r'(?!\w)',sentence) and re.search(r'\b(?:null|none|empty|absent|omitted|missing)\b',sentence,re.I) and re.search(r'\b(?:last|final|no (?:further|more)|until|end|there are no)\b',sentence,re.I):return True
    return False


def measured(value,unit=''):
    """A comparable coordinate: a number with its literal unit.

    A string "<number> <literal>" states its own unit; it compares only with
    the identical literal (no conversion), and an unparsed value stays unknown.
    """
    number=dec(value) if not isinstance(value,bool) else None
    if number is not None:return number,str(unit or '')
    if isinstance(value,str) and not unit:
        stated=re.fullmatch(r'\s*([0-9]+(?:\.[0-9]+)?)\s*([^\W\d_][\w/%.-]*(?:\s+[^\W\d_][\w.-]*)?)\s*',value)
        if stated:return dec(stated[1]),stated[2]
    return None,str(unit or '')


def listed_money(value,unit,description='',number_format=None):
    """Read one store money value within its own field contract.

    The whole numeric literal is kept (a checked thousands grouping is one
    number, never a fragment). A literal suffix/prefix states its own unit; a
    bare minor-unit suffix ("cents") takes the currency its scope declares
    ("US currency"); a supplied basis ("1 USD equals 100 US cents") in the same
    tool's description converts. Anything else stays unbound or unknown.
    """
    unit=str(unit or '').strip();text=str(description or '')
    if isinstance(value,bool):return None,unit
    amount=dec(value) if not isinstance(value,str) or re.fullmatch(r'\s*[-+]?(?:\d+(?:\.\d*)?|\.\d+)\s*',value) else None
    literal=''
    if amount is None and isinstance(value,str):
        number=r'([0-9]{1,3}(?:,[0-9]{3})+(?:\.[0-9]+)?|[0-9]+(?:\.[0-9]+)?)'
        suffix=re.fullmatch(r'\s*'+number+r'\s*([^\W\d_][^\d,;]*?)?\s*',value);prefix=re.fullmatch(r'\s*([A-Z]{3}|[^\w\s\d]{1,3})\s*'+number+r'\s*',value)
        digits,literal=(suffix[1],(suffix[2] or '').strip()) if suffix else (prefix[2],prefix[1]) if prefix else (None,'')
        if digits is not None and ',' in digits:
            fmt=number_format if isinstance(number_format,dict) else {}
            grouped=fmt.get('group_separator',fmt.get('grouping_separator'))==',' and fmt.get('decimal_separator')=='.' or re.search(r'\b(?:grouping )?commas? (?:are|is|mark|separate)\b[^.]*\bthousands?\b|\bthousands? separators?\b[^.]*\bcommas?\b',text,re.I) or re.fullmatch(r'cents?',literal.split()[-1] if literal else '',re.I)
            digits=digits.replace(',','') if grouped else None
        amount=dec(digits) if digits is not None else None
        if amount is not None and literal:
            if not unit or words(unit)==words(literal):unit=literal
            elif re.fullmatch(r'cents?',literal,re.I) and re.fullmatch(r'(.+?)\s+(?:currency|money|dollars?)',unit,re.I):unit=re.fullmatch(r'(.+?)\s+(?:currency|money|dollars?)',unit,re.I)[1]+' cents'
            else:return None,unit
    if amount is None:return None,unit
    for basis in re.finditer(r'\b1\s+([^\W\d_][\w ]*?)\s+(?:equals|=|is worth|is equal to|converts to)\s+([0-9]+(?:\.[0-9]+)?)\s+([^\W\d_][\w ]*?)(?=[.;,)]|$)',text,re.I):
        if unit and words(basis[1])==words(unit) and dec(basis[2]):return amount*dec(basis[2]),basis[3].strip()
    return amount,unit


def nonbinding_frame(text):
    """An explicit waiver, option or permission frame does not bind."""
    return bool(re.search(r"\b(?:needn't|need not|don't have to|do not have to|no need to|not necessary|optional(?:ly)?)\b|\bif you (?:like|want|wish|prefer)\b|\bfeel free\b|\bif it helps\b",text,re.I))


def binding_shape(sentence):
    """A source sentence that imposes its own requirement or procedure.

    Grammatical shape only: a directive addressed to the agent, a verbless
    'No X' directive, a present deontic modal, or a rejection predicate.
    Past, reported, epistemic-perfect and discourse frames ('I had to',
    'X reckons these must have gone up', 'I have to say') do not bind.
    """
    t=' '.join(str(sentence or '').replace('’',"'").split()).strip(' .!;:')
    if not t or nonbinding_frame(t):return False
    lead=re.sub(r'^(?:(?:please|just|and|also|so|oh|but)\s*,?\s+)+','',t,flags=re.I)
    # Contact verbs ('ask me', 'tell me') invite dialogue; only an ordering
    # against search makes them a duty (pre_search_contact).
    if re.match(r"(?:make sure|ensure|only\b|get|find|pick|choose|buy|order|avoid|skip|exclude|leave out|cross off|rule out|steer clear|keep (?:it|them|to)|stick (?:to|with)|go for|look for|hold off|don't|do not|never)\b",lead,re.I):return True
    if re.fullmatch(r"no\s+(?:[\w-]+\s+){0,3}[\w-]+(?:\s+(?:for me|please|thanks|thank you))?",lead,re.I) and not re.search(r'\b(?:is|are|was|were|has|have|had|does|did|will|would)\b',lead,re.I):return True
    for modal in re.finditer(r"\b(?:must|should|has to|have to|needs? to|ought to|(?:'ve|have|has)\s+got to|gotta)\s+(?!have\s+(?:been\b|\w+(?:ed|en|wn|ne|ght|ld)\b))(?!say\b|admit\b|confess\b|tell you\b|agree\b|hand it\b)",t,re.I):
        # A modal inside an embedded question ('which part it should play') states no duty.
        if not re.search(r"\b(?:which|what|whether|how|where|when|who|why)\b[^,.;!?]*$",t[:modal.start()],re.I):return True
    return bool(re.search(r"\b(?:is|are)\s+(?:a\s+)?(?:no-go|no go|off the table|not an option|out of the question|a deal-?breaker|unacceptable)\b|\b(?:can|may|should|will)\s+stay\s+on\s+the\s+shelf\b|\b(?:won't|will not)\s+do\b|\bnot for me\b|\bnot interested in\b",t,re.I))


def pre_search_contact(sentence):
    """The shopper requires contact (or their own word) before any search."""
    t=' '.join(str(sentence or '').replace('’',"'").split())
    if nonbinding_frame(t):return False
    contact=re.search(r"\b(?:ask|ping|message|contact|text|email|call|check with|confirm with|consult|talk to|speak (?:to|with)|reach out to)\s+(?:me|us)\b|\b(?:till|until|before|once)\s+(?:I|we)(?:'ve|\s+have)?\s+(?:told|tell|named?|said|say|given|give|confirmed?|let you know)\b",t,re.I)
    if not contact:return False
    search=r"(?:search\w*|look(?:ing)?|brows\w*|shop\w*|hunt\w*)"
    return bool(re.search(r"\bbefore\b[^.;!?]*\b"+search+r"\b",t,re.I) or re.search(r"\bfirst\b[^.;!?]*\b(?:then|and then|after that)\b[^.;!?]*\b"+search+r"\b",t,re.I) or re.search(r"\b(?:hold off|wait|don't|do not|never)\b[^.;!?]*\b"+search+r"\b[^.;!?]*\b(?:till|until|before)\b",t,re.I))


def terminal_decline_rule(text):
    """The request's instruction for when nothing fits: a terminal rule, never a pending procedure."""
    t=' '.join(str(text or '').replace('’',"'").split())
    absent=re.search(r"\b(?:nothing|none|no(?:thing)? (?:suitable|matching|good))\b[^.!?]*\b(?:found|fits?|match\w*|available|works?|turns up)\b|\bif (?:there(?:'s| is) )?nothing\b|\bcan't find\b|\bcannot find\b",t,re.I)
    return bool(absent and re.search(r"\b(?:say so|tell me|let me know|decline|report|(?:don't|do not|never) offer|no substitutes?|without (?:a )?substitute)\b",t,re.I))


def approval_instruction(sentence):
    """A request sentence that requires the shopper's approval before any purchase."""
    t=' '.join(str(sentence or '').replace('’',"'").split())
    if not t or nonbinding_frame(t):return False
    consent=re.search(r"\b(?:approval|permission|consent|go-ahead|go ahead|sign-off|ok|okay|say-so)\b",t,re.I) and re.search(r"\b(?:ask|get|seek|need|wait for|check|run it by|have)\b",t,re.I)
    consent=consent or re.search(r"\b(?:check|confirm) with me\b",t,re.I)
    ordered=re.search(r"\bbefore\b[^.!?]*\b(?:buy|order|purchas|check(?:ing)? ?out|pay|place)\w*",t,re.I) or re.search(r"\b(?:don't|do not|never)\s+(?:buy|order|purchase|check out)\b[^.!?]*\b(?:until|unless|without)\b",t,re.I)
    return bool(consent and ordered)


def selection_notice(sentence):
    """A request sentence asking to be told which listing was picked before checkout."""
    t=' '.join(str(sentence or '').replace('’',"'").split())
    if not t or nonbinding_frame(t):return False
    told=re.search(r"\b(?:tell|let me know|inform|notify|message|show)\b[^.!?]*\b(?:which|what)\b[^.!?]*\b(?:picked|chose|chosen|selected|pick|choose|select|going with)\b",t,re.I)
    return bool(told and re.search(r"\bbefore\b[^.!?]*\b(?:check(?:ing)? ?out|buy|order|purchas|pay)\w*",t,re.I))


def whole_reply_decision(response):
    """Only a whole-reply literal yes or no is parsed in code; anything longer goes to the interpreter."""
    text=scalar_reply(response)
    if not isinstance(text,str):return None
    match=re.fullmatch(r'\s*(yes|no)\s*[.!]?\s*',text,re.I)
    return None if not match else match[1].casefold()=='yes'


def affirmative_purchase(description):
    """The interface itself states a purchase effect that no negation or 'without' frame cancels."""
    text=' '.join(str(description or '').replace('’',"'").split())
    for verb in re.finditer(r"\b(?:buy\w*|purchas\w*|order(?:s|ing)?|check(?:s|ing)? ?out|settl\w*|pay(?:s|ing)?|place[sd]? (?:an?|the) order)\b",text,re.I):
        before=text[max(0,verb.start()-40):verb.start()]
        if re.search(r"\b(?:without|not|never|no|nothing|don't|doesn't|won't|cannot|can't)\b[\w\s]{0,25}$",before,re.I):continue
        return True
    return False


def selection_parameter(name,rule):
    """The selection coordinate an identity or quantity argument names, read from its schema."""
    text=str(name)+' '+str((rule or {}).get('description',''))
    kind=(rule or {}).get('type')
    if kind=='integer' and re.search(r'quantit|how_?many|how many|\bcount\b|\bqty\b|\bunits?\b',text,re.I):return 'quantity'
    if kind in ('string',None) and re.search(r'(?:^|_)(?:sku|variant)(?:_|$)|\bvariant\b|\bsku\b',str(name),re.I):return 'sku'
    if kind in ('string','integer',None) and re.search(r'(?:^|_)(?:id|identifier)$|(?:item|listing|product|offer)_?id\b',str(name),re.I):return 'id'
    return None


def optimality_required(source):
    """The request conditions the purchase on proven optimality ("only buy it if you're sure it's the cheapest")."""
    for sentence in re.findall(r'[^.!?]+',str(source or '').replace('’',"'")):
        if re.search(r"\b(?:sure|certain|confident|positive|guarantee\w*|prov(?:e|en|ed)|verif\w*|definitely)\b",sentence,re.I) and re.search(r"\b(?:cheapest|lowest(?: price)?|best price|least expensive)\b",sentence,re.I) and re.search(r"\b(?:only|unless|if|don't|do not|never)\b",sentence,re.I):return True
    return False


def unresolved_condition(statement,budget):
    marker=re.search(r'\b(?:as long as|so long as|on condition(?: that)?|only when|provided(?: that)?|only if|unless|if)\b',statement or '',re.I)
    if not marker:return None
    body=statement[marker.end():].strip(' .!;,')
    if re.fullmatch(r'(?:it|they|the items?|the order)\s+(?:is|are|remains?|stays?)\s+(?:still\s+)?(?:available|in stock)',body,re.I):return None
    money=re.fullmatch(r'(?:it costs?|the total is|the price is|keep it)?\s*(under|below|less than|at most|no more than)\s+(\d+(?:\.\d+)?)\s+(.+)',body,re.I)
    if money and budget and words(money[3])==words(budget['unit']):
        limit=dec(money[2]);actual=dec(budget['value'])
        if actual<limit or actual==limit and (money[1].casefold() not in ('under','below','less than') or budget.get('strict')):return None
    return body


def explanation_fragment(response,vote,observed,wanted,op,source_quote,question='',field=''):
    """Witness one declarative answer in the pending atomic comparison."""
    statement=scalar_reply(response)
    if not statement or source_quote!=statement or type(vote) is not bool or observed is MISSING or observed is None:return None
    # An adverbial "also" after a copula ("that's also plastic") joins no new proposition.
    fragment=re.split(r"[!?;\n]|\.(?=\s|$)|(?<!is )(?<!'s )(?<!’s )(?<!are )\balso\b|\b(?:and|but)\b",statement,maxsplit=1,flags=re.I)[0].strip(' ,')
    phrase=words(fragment.replace('’',"'"))
    phrase=re.sub(r"\b(is|'s|are) also\b",r'\1',phrase)
    phrase=re.sub(r"\bisn't\b",'is not',phrase)
    phrase=re.sub(r"\bdoes(?: not|n't) count as\b",'is not',phrase)
    phrase=re.sub(r"\b(it|that|this)'s\b",r'\1 is',phrase)
    phrase=re.sub(r'(?<!\w)'+re.escape(words(str(observed)))+r"'s\b",words(str(observed))+' is',phrase)
    lead=re.match(r'(yes|yeah|yep|no|nah|nope)\b[ ,:—–-]*',phrase)
    if not lead or (lead[1] in ('yes','yeah','yep'))!=vote:return None
    assertion=phrase[lead.end():]
    if assertion in ('it is','it is not'):return fragment if assertion.endswith(' not')==(not vote) else None
    ending=re.search(r'[,—–]\s*(?:therefore|so|hence) (yes|no)[ .!]*$',assertion)
    if ending:
        if (ending[1]=='yes')!=vote:return None
        assertion=assertion[:ending.start()].strip()
    local_label=words(str(wanted))
    # Equivalent natural shapes: class membership, a trailing deictic subject,
    # and a verbless "<observed>, so <category>" rationale.
    assertion=re.sub(r'\b(?:sits|is|falls|belongs|ranks) (?:among|amongst|with|under) (?:the )?'+re.escape(local_label)+r's?\b','is '+local_label,assertion)
    trailing=re.fullmatch(r'(.+?)\s*[,—–-]+\s*(that|this|it)( one)?',assertion)
    if trailing and not re.search(r'\b(?:is|are|equals|means|counts)\b',trailing[1]):assertion=trailing[2]+(trailing[3] or '')+' is '+trailing[1].strip()
    rationale=re.fullmatch(re.escape(words(str(observed)))+r'\s*[,—–-]+\s*(?:so|hence|therefore|thus)\s+(.+)',assertion)
    if rationale:assertion=words(str(observed))+' is '+rationale[1].strip()
    assertion=re.sub(r'\b(?:falls under|belongs to) (?:the )?'+re.escape(local_label)+r's?\b','is '+local_label,assertion)
    assertion=re.sub(r'\b(is not|is) one of (?:the )?'+re.escape(local_label)+r's\b',lambda m:m[1]+' '+local_label,assertion)
    triple=re.fullmatch(r'(.+?) (?:is|equals|means|counts as|is classified as) (.+)',assertion)
    if triple is None:return None
    name,claim=triple.groups();label=words(str(observed));named=label in words(question)
    claim=re.sub(r'^(?:actually|really|still|quite|indeed) +','',claim)
    # Pronouns and a shortened name exist only in this question's local scope.
    pieces=str(observed).split()
    shortened=bool(isinstance(observed,str) and len(pieces)==2 and re.fullmatch('[A-Z][a-z]+',pieces[0]) and re.fullmatch('[a-z]+',pieces[1]) and name==pieces[0].casefold() and len(re.findall(r'(?<!\w)'+re.escape(name)+r'(?!\w)',question,re.I))==1)
    if name!=label and not (named and (name in ('it','this','that','that one','this one') or shortened or field and name in ('that '+words(field.replace('_',' ')),'this '+words(field.replace('_',' '))) and words(field.replace('_',' ')) in words(question))):return None
    if '?' in statement[:len(fragment)+1] or re.search(r'\b(?:however|unless|if|except|violat\w*|i said|i meant|not what|doesn.t satisfy|do not satisfy|unacceptable|acceptable|maybe|perhaps|cannot tell|must|need|require|should|want|avoid|wrap|ship|send|buy|order|ensure|make sure|go ahead|deliver\w*|arriv\w*)\b',assertion):return None
    claims=[x.strip(' ,—–-') for x in re.split('[,—–]',claim) if x.strip(' ,—–-')]
    if len(claims)==2 and re.fullmatch(r'just (?:a |an )?[a-z]+er kind',claims[1]):claims=claims[:1]
    if len(claims)>2 or len(claims)==2 and not re.match(r'(?:so )?not ',claims[1]):return None
    polarities=[]
    for part in claims:
        part=re.sub(r'^so ','',part)
        if field:part=re.sub(r' '+re.escape(words(field.replace('_',' ')))+r'$','',part)
        direct=re.fullmatch(r'(not |no )?(?:(?:an?|the) )?(?:(?:type|kind|sort) of )?'+re.escape(words(str(wanted)))+r's?(?: at all| of any (?:sort|kind|type)| whatsoever| all the same)?',part)
        if re.fullmatch(r'(?:quite )?different from '+re.escape(words(str(wanted))),part):polarities.append(True)
        elif direct:polarities.append(bool(direct[1]))
        elif re.search(r'\b(?:not|never|no longer|doesn.t)\b',part):return None
        elif not re.fullmatch(r'(?:(?:an?|the) )?(?:[a-z][a-z-]* ){0,4}[a-z][a-z-]*',part):return None
    if polarities and op in ('eq','ne'):
        consistent=len(set(polarities))==1 and (polarities[0] if op=='ne' else not polarities[0])==vote
        if not consistent:return None
    return fragment


def explained_vote(response,vote,observed,wanted,op,source_quote,question='',field=''):
    return vote if explanation_fragment(response,vote,observed,wanted,op,source_quote,question,field) is not None else None


def selection_sign(clause):
    """Recover the event direction from its actor/action, not an adapter vote."""
    clause=re.sub(r'\bnot a problem\b','',clause)
    negative=r"\b(?:leave|skip|no|not|pass|else|repel[a-z]*|disquiet[a-z]*|unsettle[a-z]*|deter[a-z]*|alarm[a-z]*|worr[a-z]*|uncomfortable|displeased|unhappy|uneasy|dissatisfied)\b|don't|rather (?:keep|continue)"
    if re.search(negative,clause):return False
    positive=r'\b(?:buy|order|purchase|acquire|take|get|do|pick|choose|select|proceed|happy|good|fine|satisfied|ready|content|comfortable|delighted|pleased|permission|consent|approval|blessing|authorization|confirmation|reassur[a-z]*|embolden[a-z]*|inspir[a-z]*|delight[a-z]*)\b'
    if re.search(positive,clause):return True
    return None


def selection_expression(part):
    """Recognize arguments of a selection event, independently of its label.

    Commands take deictic selection objects. Speaker reactions take the current
    proposal as their complement; arbitrary product predicates stay unowned.
    """
    phrase=words(part.replace('’',"'")).strip(' .,;!—–-')
    phrase=re.sub(r"\bi'm\b",'i am',phrase);phrase=re.sub(r"\bi'd\b",'i would',phrase)
    phrase=re.sub(r"\bi'll\b",'i will',phrase);phrase=re.sub(r"\b(that|this|it)'s\b",r'\1 is',phrase)
    phrase=re.sub(r"\b(that|this|it)'ll\b",r'\1 will',phrase)
    if '?' in phrase or re.search(r'\d|\b(?:unless|if|only|require\w*|need\w*|must|should|want|under|over|from|arriv\w*|deliver\w*|ship\w*|wrapp?\w*)\b',phrase):return None
    personal=re.fullmatch(r'(?:this|that|it) [a-z]+(?: (?:considerably|enormously|intensely|deeply|greatly))? me(?: (?:considerably|enormously|intensely|deeply|greatly))?|you have my [a-z]+ to (?:purchase|buy|order|acquire|obtain|pick|select|choose|get|take) (?:this|that) (?:one|selection|order)',phrase)
    if personal:
        orientation=selection_sign(phrase)
        return {'construction':'speaker_effect','argument':'selection','parts':[phrase],'orientation':orientation} if orientation is not None else None
    constructions=[]
    pieces=re.split(r'[,—–]|\b(?:and|then)\b',phrase)
    for piece in pieces:
        part=piece.strip()
        if not part:constructions.append({'construction':'answer_particle','argument':'selection','orientation':selection_sign(piece)});continue
        while True:
            remaining=re.sub(r'^(?:actually|hmm|yes|no|yeah|yep|yup|nah|nope|ok|okay|alright|sure|certainly|absolutely|please)\b\s*','',part).strip()
            if remaining==part:break
            part=remaining
        part=re.sub(r'\s+(?:too|for me|please)$','',part)
        if not part:constructions.append({'construction':'answer_particle','argument':'selection','orientation':selection_sign(piece)});continue
        accepted=False
        for rule in (
            r'thanks?(?: a lot)?|thank you|of course|not a problem',
            r'(?:(?:quite|very|perfectly|absolutely) )?(?:fine|perfect|great|lovely|brilliant)(?: (?:with|by|for) me)?|great choice',
            r'(?:sounds|seems|feels|looks) (?:good|fine|great|like a (?:deal|plan))',
            r'(?:it|this|that)(?: one)? (?:works(?: for me)?|(?:will )?do(?: (?:well|nicely))?|is (?:fine|great|perfect|lovely|brilliant)(?: (?:for|with) me)?)',
            r'i am [a-z]+(?: (?:considerably|enormously|intensely|deeply|greatly))? (?:about|with) (?:it|this|that)|(?:i am )?(?:ready|happy|content) to (?:buy|order|continue|proceed|purchase)',
            r'(?:buy|purchase|order)|(?:i will )?(?:do|get|take|acquire|order|buy|purchase|leave|skip) (?:(?:that|this|it|them)(?: one| order| selection)?|(?:this|the|that) (?:purchase|selection|order))|place (?:this|the|that) order|go (?:on|ahead|for it)(?: with (?:that|this|it)(?: one)?)?',
            r"(?:let's|let us) (?:do it|not buy (?:that|this) one)|(?:i(?: will)? )?pass on (?:that|this) one|i (?:don't|do not) think so|not (?:that|this) one|show me something else",
            r'i (?:would rather )?(?:continue|keep) (?:searching|looking)|(?:that|it|this) is not what i am (?:seeking|after)|i (?:will )?say no to (?:that|this)(?: one)?',
            r'(?:it|that|this) is the one i would (?:choose|pick|select)(?: too)?',
        ):
            if re.fullmatch(rule,part):
                orientation=selection_sign(part)
                if 'i am ' in part and orientation is None:return None
                constructions.append({'construction':'selection_or_speaker_clause','argument':'selection','text':part,'orientation':orientation});accepted=True;break
        if not accepted:return None
    return {'construction':'coordinated_response','parts':constructions} if constructions else None


def selection_cell(source,decision):
    """Resolve one journal cell using its own subject and closed arguments.

    This is a typed argument reducer, not the former negative-word admission
    test. A selection role cannot take a material complement or a new duty.
    Legacy positive evidence remains available without gating new constructions.
    """
    phrase=words(source.replace('’',"'")).strip(' .!;:—–-')
    expansions={"i'm":"i am","i'll":"i will","i'd":"i would","it's":"it is","that's":"that is","that one's":"that one is","that'll":"that will","let's":"let us"}
    for original,expanded in expansions.items():phrase=re.sub(r'(?<!\w)'+re.escape(original)+r'(?!\w)',expanded,phrase)
    if not phrase or re.search(r"[^a-z '-]",phrase):return None
    sections=[part.strip() for part in re.split(r'\b(?:and|but|also)\b',phrase) if part.strip()]
    if len(sections)>1:
        children=[selection_cell(section,decision) for section in sections]
        return {'frame':'coordination','cells':children} if all(children) else None
    phrase=re.sub(r'^(?:and|but|also)\s+','',phrase)
    phrase=phrase.replace("isn't",'is not')
    sign=response_polarity(phrase)
    if sign is not None and sign is not decision:return None
    known=selection_expression(phrase)
    if known is not None:
        directions=[known.get('orientation')]+[p.get('orientation') for p in known.get('parts',[]) if isinstance(p,dict)]
        if any(value is not None and value is not decision for value in directions):return None
        return {'frame':'existing_positive_act','subject':'selection','local':known}
    tokens=phrase.split()
    particles={'actually','hmm','oh','right','then','yes','yeah','yep','yup','no','nah','nope','okay','ok','alright','sure','certainly','absolutely','please'}
    while tokens and tokens[0] in particles:tokens.pop(0)
    if not tokens:return {'frame':'response_particle','subject':'selection'}
    while tokens and tokens[-1] in {'please','now','then','too'}:tokens.pop()
    if tokens[-2:]==['for','me'] and tokens[-3:]!=['not','for','me']:tokens=tokens[:-2]
    body=' '.join(tokens)
    objects={'it','them','this','that','this one','that one','the order','this order','that order','the selection','this selection','that selection','the purchase','this purchase','that purchase','the proposal','this proposal','that proposal'}
    commands={'buy','order','purchase','get','take','acquire','obtain','choose','select','pick','grab'}
    if body in objects:return {'frame':'selection_reference','subject':'selection'}
    prefixes=('you can ','you may ','i will ','let us ')
    operation=body
    for prefix in prefixes:
        if operation.startswith(prefix):operation=operation[len(prefix):];break
    head,separator,argument=operation.partition(' ')
    if operation.startswith('do ') and operation[3:] in objects and body.startswith('let us '):
        return {'frame':'joint_selection','subject':'selection'} if decision else None
    contextual=re.fullmatch(r'let us (?:calmly )?(?:go with|proceed with) (.+)|let us (?:calmly )?proceed|i give (?:my )?(?:approval|authorization|consent|permission) (?:for|to) (.+)',body)
    if contextual and (contextual[1] or contextual[2] or '') in objects|{''}:
        return {'frame':'speaker_authority','subject':'selection'} if decision else None
    # A first-person plain approval act has no argument slot for a value.
    if decision is True and body.startswith('i am ') and approval_act(body):return {'frame':'speaker_stance','subject':'shopper'}
    participant=re.fullmatch(r'count (?:me|us) in on (.+)|(?:it|this|that) will do (?:just )?fine|(?:i am )?(?:glad|happy|ready|content) to proceed',body)
    if participant and (participant[1] or '') in objects|{''}:
        return {'frame':'participation_with_selection','subject':'shopper'} if decision else None
    stance=re.fullmatch(r'(?:i am )?(not )?([a-z]+) (?:about|with|for|by|at) (.+)',body)
    if stance and stance[3] in objects|{'the choice','this choice','that choice'}:
        orientation=selection_sign(stance[2])
        if orientation is None and conversational(stance[2],'approval'):orientation=True
        if orientation is not None and (not orientation if stance[1] else orientation) is decision:
            return {'frame':'speaker_stance','subject':'shopper'}
    refusal=re.fullmatch(r'not (this|that)|(?:that|this|it)(?: one)? is not for me|not for me|i would prefer not to ([a-z]+) (.+)|i would rather look elsewhere|i will give (.+) a miss',body)
    if refusal and (not refusal[2] or refusal[2] in commands) and (refusal[3] or refusal[4] or '') in objects|{''}:
        return {'frame':'decline_selection','subject':'selection'} if not decision else None
    if re.fullmatch(r'(?:sounds|looks|seems|feels) like a (?:good )?(?:plan|deal)|(?:this|that|it)(?: one)? works (?:perfectly|nicely|well)|(?:this|that|it) will work',body):
        return {'frame':'subjective_appraisal','subject':'selection'} if decision else None
    addressee=re.fullmatch(r"you(?: are|'re) ([a-z]+) to (?:go|proceed)",body)
    if addressee and selection_sign(addressee[1]) is True:return {'frame':'addressee_authority','subject':'selection'} if decision else None
    if re.fullmatch(r'i (?:will|would) go with (?:your|the|this|that) (?:pick|choice|selection|proposal)',body):return {'frame':'adopt_recommendation','subject':'selection'} if decision else None
    if head in {'decline','reject'} and argument in objects:return {'frame':'reject_closed_selection','subject':'selection'} if not decision else None
    if head in commands and (not argument or argument in objects or argument=='away') or operation in {'place the order','place this order','place that order','order away'}:
        return {'frame':'purchase_permission','subject':'selection'} if decision else None
    movement=re.fullmatch(r'(?:go (?:ahead|on)(?: then)?|proceed)(?: (?:with )?(.+))?|go for (.+)',operation)
    if movement and (movement[1] or movement[2] or '') in objects|{''}:
        return {'frame':'proceed_permission','subject':'selection'} if decision else None
    if re.fullmatch(r'(?:it|this|that)(?: one)? is (?:the )?one i (?:would )?(?:pick|choose|select|want)',body):
        return {'frame':'selection_relative','subject':'selection'} if decision else None
    if re.fullmatch(r'count (?:me|us) (?:in|out)|i am (?:sold|convinced)',body):
        return {'frame':'participation','subject':'shopper'} if decision is not body.endswith(' out') else None
    grant=re.fullmatch(r'i (?:am|would be) (?:happy|ready|content|pleased|delighted) (?:for you )?to ([a-z]+) (.+)',body)
    if grant and grant[1] in commands and grant[2] in objects:
        return {'frame':'permission_infinitive','subject':'shopper'} if decision else None
    negative=re.fullmatch(r'(?:i think )?i (?:will |would )?(?:rather )?(?:not )?(?:buy|pass|keep looking)(?: (?:on )?(.+))?|(?:this|that|it)(?: one)? (?:is )?(?:not (?:quite )?what i am looking for|is not for me)|(?:this|that) is a no from me|let us not|not quite what i am looking for|so no|so not (?:this|that) one',body)
    if negative and (not negative[1] or negative[1] in objects):
        return {'frame':'refusal','subject':'selection'} if not decision else None
    # Evaluation owns only the current proposal and a subjective complement.
    # Possession, physical copulas and arbitrary dependent arguments do not fit.
    appraisal=re.fullmatch(r'(?:(?:it|this|that)(?: one)? )?(?:looks|seems|sounds|feels|works|is) (.+)',body)
    if appraisal:
        value=re.sub(r' (?:for what i need|for me|to me|with me|by me)$','',appraisal[1])
        value=re.sub(r'^(?:quite|very|absolutely|perfectly) | (?:nicely|perfectly|well)$','',value)
        if re.fullmatch('[a-z]+',value) and (selection_sign(value) is True or conversational(value,'approval') or value=='grand'):
            return {'frame':'proposal_appraisal','subject':'selection'} if decision else None
    gratitude=re.fullmatch(r'(?:thanks|thank you)(?: a lot)?(?: for (finding|selecting|choosing|locating|picking|checking|looking|verifying|comparing)(?: (.+))?)?',body)
    if gratitude and (not gratitude[2] or gratitude[2] in objects):return {'frame':'courtesy','subject':'past_selection'}
    if re.fullmatch(r'(?:fine|great|perfect|lovely|brilliant|grand)(?: (?:by|with|for) me)?|sounds lovely',body):
        return {'frame':'subjective_stance','subject':'selection'} if decision else None
    return None


def scoped_selection_record(literal,decision,entry,records,attributes):
    """Subtract open instruction cells before recording any selection coverage."""
    if not isinstance(literal,str) or type(decision) is not bool:return None
    certificates=[r['semantic_event'] for r in records if isinstance(r,dict) and r.get('quote')==literal and 'semantic_event' in r]
    for certificate in certificates:
        if not isinstance(certificate,dict) or certificate.get('context')!=entry.get('selection_context') or certificate.get('speaker')!='shopper' or certificate.get('subject')!='selection' or certificate.get('direction')!=('accept' if decision else 'reject') or certificate.get('depends_on')!=[] or certificate.get('unaccounted')!=[]:return None
        start=entry['text'].find(literal)
        if certificate.get('range')!=[start,start+len(literal)]:return None
    cells=[];open_cells=[]
    for match in re.finditer(r'[^.!?;\n,:…—–]+(?:[!?])?',literal):
        raw=match[0].strip()
        if not raw:continue
        left=literal.find(raw,match.start());frame=selection_cell(raw,decision)
        if any(value and re.search(r'(?<!\w)'+re.escape(value)+r'(?!\w)',raw,re.I) for value in attributes):frame=None
        cell={'text':raw,'range':[left,left+len(raw)]}
        if frame is None:open_cells.append(cell)
        else:cells.append({**cell,**frame})
    return {'role':'local_selection_cells','orientation':decision,'context':deepcopy(entry.get('selection_context')),'cells':cells,'open_cells':open_cells,'certificates':deepcopy(certificates)}



def selection_role_open(part,event,claims):
    """Unknown source roles may be questioned without a phrase catalogue.

    Material obligations have an independent cell below; asking cannot delete
    them, and a meaning answer never establishes order consent.
    """
    return type(event.get('vote')) is bool and in_source(part,event.get('text','')) and bool(event.get('selection_event'))


def material_instruction(part,event,claims,offers=()):
    for row in claims or []:
        quote=row.get('quote') if isinstance(row,dict) else None
        if row.get('kind')=='unresolved' and in_source(quote,event.get('text','')) and (part in quote or quote in part):return True
    form=words(part.replace('’',"'"))
    if event.get('vote') is False and re.fullmatch(r"I (?:do not|don't) want (?:it|this|that)(?: one)?|I(?: am|'m) going to say no (?:on|to) (?:it|this|that)(?: one)?",part.strip(' .!'),re.I):return False
    # Separate local cells before an enclosing vote or final command can
    # consume a property assertion, open manner or dependent complement.
    cells=[match[0].strip() for match in re.finditer(r'[^.!?;\n,:…—–]+(?:[!?])?',part) if match[0].strip()]
    frames=[selection_cell(cell,event.get('vote')) for cell in cells]
    command_present=any(frame and re.fullmatch(r'(?:please )?(?:buy|order|purchase|acquire|obtain|get|take|pick|choose|select) (?:it|this|that)(?: one| selection| order| proposal)?',words(cell).strip(' .!')) for cell,frame in zip(cells,frames))
    for cell,frame in zip(cells,frames):
        if frame is not None:continue
        surface=words(cell.replace('’',"'"))
        surface=re.sub(r"\b(that|this|it)'s\b",r'\1 is',surface)
        # A copular identity modifier belongs to the closed deictic noun
        # phrase; it is not an unbound manner of carrying out a purchase.
        if re.fullmatch(r'(?:this|that|it)(?: one)? is (?:[a-z]+ly )?(?:not )?(?:the )?one(?: for (?:me|us))?',surface):continue
        # An identifying modifier is an independent selection cell; a vote
        # cannot establish its field or erase it when observations lack it.
        nominal=re.search(r'\b(?:the|my|our|this|that) +(?!(?:one|ones)\b)[^.!?;\n]+? +(?:one|ones)\b',surface)
        if nominal:return True
        if re.search(r'\b(?:the|this|that) +ones? +(?:that|which) +(?:is|are|has|have)\b',surface):return True
        if command_present and re.match(r'^(?:this|that|it)(?: one)? is [a-z]',surface):return True
        if re.search(r'\b[a-z]+ly\b',surface):return True
        if re.search(r'\b[a-z]+ing (?:this|that|it)(?: (?:one|selection|order|proposal))?\b',surface):return True
    if frames and all(frame is not None for frame in frames):
        seen=[literal for offer in offers for field,value in offer['fields'].items() if not field.startswith('@') for literal in (field.replace('_',' '),value if isinstance(value,str) else '')]
        if not any(literal and re.search(r'(?<!\w)'+re.escape(literal)+r'(?!\w)',part,re.I) for literal in seen):return False
    argument_frame=re.sub(r'\bto (?:buy|order|purchase|acquire|obtain|get|take|pick|choose|select) (?:this|that|it)(?: one| selection| order| proposal)?\b','',form)
    imperative=re.match(r'^please ([a-z]+)\b',form)
    if imperative and imperative[1] not in {'buy','order','purchase','acquire','obtain','get','take','pick','choose','select','go','proceed'}:return True
    if re.match(r'^(?!(?:I|we|you|it|this|that)\b)[a-z][\w-]*(?: [a-z][\w-]*)? with (?:it|this|that)\b',part,re.I):return True
    if re.search(r'\b(?:as long as|so long as|on condition|only when|only if|provided|unless|if)\b',form):return True
    if re.search(r"\b(?:assuming|want|has to|have to|rather than|can't|cannot|send|pack|too|enough|unacceptable|unsuitable)\b",form):return True
    if re.search(r'\b(?:in|at|to|with) (?!(?:it|this|that|me|us)\b)[a-z]',argument_frame) and not re.search(r'\bto be [a-z]+\b',argument_frame):return True
    if re.match(r'^(?:and )?(?:a|an)\b',form):return True
    for tail in re.split('[,—–]',part)[-1:] if re.search('[,—–]',part) else []:
        tail=tail.strip(' .!;:-')
        if tail and plain_boolean(tail) is None and selection_cell(tail,event.get('vote')) is None and not re.search(r'\b(?:i|we|you|me|us|it|this|that|one|choice|selection|proposal|buy|order|purchase)\b',tail,re.I) and not re.fullmatch(r'to be [a-z]+',tail,re.I):return True
    if re.search(r"[?\d]|\b(?:if|unless|provided|until|before|after|though|without|need\w*|require\w*|must|should|include|ensure|make|deliver\w*|ship\w*|arriv\w*|wrap\w*|courier|warranty|budget|price|total)\b",form):return True
    if re.search(r'\b(?:with|in|for|from|by) (?:a|an|the|my|our|your)\b',form) and not re.search(r'\bfor (?:me|us)\b',form):return True
    for offer in offers:
        for field,value in offer['fields'].items():
            if field.startswith('@'):continue
            for literal in [field.replace('_',' '),value if isinstance(value,str) else '']:
                if literal and re.search(r'(?<!\w)'+re.escape(literal)+r'(?!\w)',part,re.I):return True
    return not bool(re.search(r"\b(?:i|i'm|i'd|i'll|we|you|me|us|it|this|that|one|choice|selection|proposal|buy|order|purchase)\b",form))


def open_selection_cells(part,event):
    """Keep open selection arguments apart from native closed local acts."""
    if type(event.get('vote')) is not bool:return []
    cells=[m for m in re.finditer(r'[^.!?;\n,:…—–]+(?:[!?])?',part) if m[0].strip()]
    frames=[selection_cell(m[0].strip(),event['vote']) for m in cells]
    verbs=r'(?:buy|order|purchase|acquire|obtain|get|take|pick|choose|select)'
    anchored=any(frame is not None and frame.get('frame')!='response_particle' and (not frame.get('local') or frame['local'].get('construction')!='coordinated_response' or any(isinstance(part,dict) and part.get('construction')!='answer_particle' for part in frame['local'].get('parts',[]))) or re.fullmatch(r'\s*(?:this|that|it)(?: one| selection| proposal)?(?: please)?[ .!]*',m[0],re.I) for m,frame in zip(cells,frames))
    # Retain independent cells even when a phrasal act's verb is unknown.
    # A current-selection referent does not itself authorize anything.
    anchored=anchored or len(cells)>1 and any(re.search(r'\b(?:this|that)(?: one| selection| proposal)?\b|\bit\b',m[0],re.I) for m in cells) and any(frame is None and not re.search(r'\b(?:this|that|it)\b',m[0],re.I) for m,frame in zip(cells,frames))
    unbound=[]
    for match,frame in zip(cells,frames):
        if frame is not None:continue
        text=match[0].strip(' .!;,:—–-')
        if not text:continue
        form=words(text.replace('’',"'"))
        form=re.sub(r"\b(that|this|it)'s\b",r'\1 is',form)
        if re.fullmatch(r'(?:this|that|it)(?: one)? is (?:[a-z]+ly )?(?:not )?(?:the )?one(?: for (?:me|us))?',form):continue
        action=re.search(r'\b'+verbs+r' +(.+)$',form)
        open_object=action and not re.fullmatch(r'(?:this|that|it)(?: one| selection| order| proposal)?',action[1])
        modified=re.search(r'\b(?!(?:this|that|the|it)\b)[^\W_][^\s]* +ones?\b',form)
        referent=re.search(r'\b(?:this|that)\s+(?:one|selection|proposal|order)\b',form) and not re.match(r'^(?:I|we|you|this|that|it)\b',form,re.I)
        if anchored or open_object or modified or referent:
            start=part.find(text,match.start());unbound.append({'quote':text,'range':[start,start+len(text)]})
    return unbound


SELECTION_SHELL=re.compile(r"(?:it|its|it's|this|that|one|ones|my|our|for|by|to|me|us|would|will|be|shall|is|makes|pick|choice|selection|preference|favou?rite|the|a|an|best|perfect|ideal)",re.I)
SHELL_TAIL=re.compile(r"it(?:'s| is| will be| shall be)|(?:for|by) (?:me|us)|(?:would be|will be|is|makes) (?:my|our) (?:pick|choice|selection|preference|favou?rite)|(?:(?:would be|will be|is) )?(?:best|perfect|ideal) (?:for|by) (?:me|us)|(?:would be|will be|is) the (?:one|pick|choice)(?: (?:for|by) (?:me|us))?|(?P<object>me|us)(?: (?:best|fine|well|better|perfectly))?",re.I)
SPEAKER_WORD=re.compile(r"(?:i|we|you|he|she|they|them|everything|anything|something|nothing|all|both|either|neither|none|which|what|so|there|here|then|now|just|these|those)",re.I)


def value_run(text,decision):
    """A short residue that carries a value rather than a typed attitude."""
    form=re.sub(r'^(?:in|with|of) ','',words(text.replace('’',"'")).strip(' .!,;:'))
    tokens=form.split()
    if not 1<=len(tokens)<=4 or re.search(r"[^a-z' -]",form):return False
    if re.fullmatch(r'(?:with|in|of|for|by|to|at|on|about|from)',tokens[-1]) or any(SPEAKER_WORD.fullmatch(x) for x in tokens):return False
    if plain_boolean(form) is not None or selection_cell(form,decision) is not None:return False
    return not any(selection_sign(x) is not None or conversational(x,'approval') for x in tokens)


def appositive_values(part,decision):
    """Subtract a closed selection shell from each cell; a leading residue names a value.

    `X it is`, `X for me`, `X would be my pick`, `X suits me`, parenthetical
    apposition and a bare value cell beside a beneficiary cell all leave one
    value run. Its withdrawal also empties the cell's shell; a meaning-only Yes
    cannot. Typed attitudes and speaker/deictic subjects leave no run.
    """
    if type(decision) is not bool:return []
    cells=[m for m in re.finditer(r'[^.!?;\n,:…—–]+(?:[!?])?',part) if m[0].strip()]
    beneficiary=[m.start() for m in cells if re.fullmatch(r'(?:(?:just|only) )?(?:for|by|to) (?:me|us)',words(m[0]).strip(' .!'))]
    found=[]
    for m in cells:
        text=m[0].strip(' .!;,:—–-')
        if m.start() in beneficiary or not text or selection_cell(m[0].strip(),decision) is not None:continue
        paren=re.fullmatch(r'(.*?)\(\s*([^()]+?)\s*\)(.*)',text)
        if paren:
            around=(paren[1]+' '+paren[3]).strip(' ,')
            plain=all(SELECTION_SHELL.fullmatch(x) for x in re.findall(r"[A-Za-z][\w'-]*",around))
            if (not around or plain or selection_cell(around,decision) is not None) and value_run(paren[2],decision):
                found.append({'quote':paren[2],'range':[part.find(paren[2],m.start()),part.find(paren[2],m.start())+len(paren[2])],'emptied':text})
            continue
        tokens=list(re.finditer(r"[A-Za-z][\w'-]*",text))
        if not tokens or any(SPEAKER_WORD.fullmatch(x[0].split("'")[0]) for x in tokens):continue
        closed=[SELECTION_SHELL.fullmatch(x[0]) is not None and not re.fullmatch(r'(?:the|a|an)',x[0],re.I) for x in tokens]
        end=0
        while end<len(tokens) and not closed[end]:end+=1
        # A whole shell tail ("is the one for me") is closed even where its
        # article alone would not be.
        whole=end<len(tokens) and SHELL_TAIL.fullmatch(words(text[tokens[end].start():]).strip(' .!'))
        if end==0 or any(not flag for flag in closed[end:]) and not whole:continue
        if end<len(tokens):
            # The subtracted remainder must be a whole selection shell; a bare
            # `one` modifier keeps its existing nominal-detail route.
            tail=SHELL_TAIL.fullmatch(words(text[tokens[end].start():]).strip(' .!'))
            if not tail or tail.group('object') and (end<2 or not tokens[end-1][0].endswith('s')):continue
        elif not beneficiary:continue
        run=text[tokens[0].start():tokens[end-1].end()]
        if value_run(run,decision):
            start=part.find(run,m.start());found.append({'quote':run,'range':[start,start+len(run)],'emptied':text})
    if found and beneficiary:
        found[0]['emptied_with']=[m[0].strip(' .!;,:—–-') for m in cells if m.start() in beneficiary]
    return found


def unknown_selection_head(part):
    form=words(part.replace('’',"'")).strip(' .!;:-')
    effect=re.match(r'(?:this|that|it) ([a-z]+) me\b',form)
    attribute=re.fullmatch(r'(?:this|that|it)(?: is)? ([a-z]+)',form)
    state=re.fullmatch(r"I (?:am|'m) ([a-z]+) (?:with|by|about|at|for) (?:this|that|it)(?: one)?",form,re.I)
    return bool(effect and selection_sign(effect[1]) is None or attribute and attribute[1] not in {'one','choice','selection','proposal'} and selection_sign(attribute[1]) is None or state and selection_sign(state[1]) is None)


def explicit_scope_readback(text):
    if not isinstance(text,str):return False
    residue=re.sub(r'no (?:new |additional )?requirements?','',text,flags=re.I)
    if re.search(r'\b(?:but|unless|if|provided|require\w*|need\w*)\b',residue,re.I):return False
    owned=False
    for piece in re.split(r'[.!?;\n,—–]',text):
        phrase=piece.strip(' .!,:;—–-')
        if not phrase:continue
        if re.fullmatch(r"(?:there is |I have )?no (?:additional |new )?(?:requirement|condition)s?|nothing else|(?:that|it) (?:only|just) answers? your question(?::? yes)?|(?:yes[ ,]*)?only (?:permission|approval|acceptance|rejection) for (?:the|this|that) exact proposal(?: nothing else)?",phrase,re.I):owned=True
        elif selection_cell(phrase,True) is None and selection_cell(phrase,False) is None:return False
    return owned


def remark_only(statement):
    """Subtract one explicit remark marker; every remaining cell must be a closed act.

    The disposition covers only the quoted cell it answers. A connective that
    opens another proposition, or any open remainder, rejects it entirely.
    """
    if not isinstance(statement,str) or '?' in statement or re.search(r'\b(?:but|unless|if|provided|also|though|although)\b',statement,re.I):return False
    marker=re.search(r"\b(?:just|only|merely|simply) (?:a |my )?(?:comment|remark|compliment|reaction|aside)\b(?: (?:on|about) (?:your|the|this|that) (?:choice|pick|selection|proposal|find))?|\bnot (?:a|my) (?:requirement|condition)\b",statement,re.I)
    if not marker:return False
    rest=re.sub(r"\b(?:that|it|this)(?:\s+(?:was|is|were)|'s)\b",' ',statement[:marker.start()],flags=re.I)+' '+statement[marker.end():]
    for piece in re.split(r'[.!;\n,]|\band\b',rest):
        phrase=piece.strip(' .!,:;—–-')
        if phrase and (selection_cell(phrase,True) is None or response_polarity(phrase) is False):return False
    return True


def fresh_meaning_vote(record,statement,question,binding):
    if response_polarity(statement) is False:return False
    answer=record.get('meaning_answer') if isinstance(record,dict) else None
    if not isinstance(answer,dict) or answer.get('question')!=question or answer.get('source')!=binding.get('source') or answer.get('clause')!=binding.get('clause') or answer.get('decision')!=('accept' if binding.get('vote') is True else 'reject') or answer.get('answer')!='only_act' or answer.get('quote')!=statement or answer.get('residual')!=[]:return False
    tail=(statement or '').replace(stable(binding.get('clause')),'').replace(stable(question),'')
    tail=re.sub(r'no (?:new |additional )?(?:condition|requirement)s?','',tail,flags=re.I)
    if re.search(r'[?\d]|\b(?:but|also|unless|provided|include|must|should|need\w*|require\w*|want|looking for|has to|have to|send|pack|wrap\w*|deliver\w*|ship\w*|arriv\w*|budget|price|total)\b',tail,re.I):return False
    pieces=[piece.strip(' .!,:;—–-') for piece in re.split('[.!?;—–]',tail) if piece.strip(' .!,:;—–-')]
    if any(plain_boolean(piece) is None and not re.search(r'\b(?:I|we|you|me|us|it|this|that|one|choice|selection|proposal|answer|response|permission|approval|refusal|buy|order)\b',piece,re.I) for piece in pieces):return False
    return True


def response_attitude(part):
    """Only the legacy clarification route uses this Boolean shortcut."""
    return selection_expression(part) is not None


def response_polarity(statement):
    """An explicit answer sign cannot be inverted by the response adapter."""
    if not isinstance(statement,str):return None
    phrase=words(statement.replace('’',"'")).strip(' .!;,—–-')
    if re.fullmatch(r'count (?:me|us) out',phrase):return False
    contrary=re.fullmatch(r'i am not ([a-z]+) (?:with|about|for|by|at) (?:this|that|it)(?: one)?',phrase)
    if contrary and (selection_sign(contrary[1]) is True or conversational(contrary[1],'approval')):return False
    negative=re.match(r'(?:no|nope|nah)\b',phrase) or re.search(r"\b(?:not (?:that|this) one|pass on (?:that|this) one|let's not buy|i (?:do not|don't) think so)\b",phrase)
    if negative:return False
    positive=re.match(r'(?:yes|yeah|yep)\b|(?:please )?(?:go (?:for it|ahead)|(?:order|purchase|buy) (?:this|that|it))\b',phrase)
    if positive:return True
    return selection_sign(phrase) if selection_expression(phrase) is not None else None


def approval_act(phrase):
    """A plain purchase go-ahead or appraisal of the asked selection, with no object beyond that selection."""
    lead=r"(?:(?:please|just|so|then|now|ok(?:ay)?|alright|all right|fine|sure|yes|yeah|go on|you can|you may|feel free to|let's|let us|do)\s+)*"
    selection=r"(?:\s+(?:it|this|that|them|this one|that one|the order|this order|that order|one))?"
    tail=r"(?:\s+(?:for me|now|then|today|please|right away|straight away))*"
    if re.fullmatch(lead+r"(?:go ahead and |go on and )?(?:buy|order|purchase|get|grab)"+selection+tail,phrase):return True
    if re.fullmatch(lead+r"place (?:the|my|this|that|an?) order(?: for (?:it|this|that|me))?"+tail,phrase):return True
    if re.fullmatch(r"(?:please )?(?:go ahead|go for it|proceed|carry on)(?: with (?:it|that|this|the order|the purchase))?"+tail,phrase):return True
    if re.fullmatch(r"(?:ooh|oh|ah|wow)|(?:(?:ooh|oh|ah|wow)\s+)?(?:yes|yeah|yep|sure|ok(?:ay)?|alright|fine|right|great|nice|lovely|excellent|beautiful|smashing|brill(?:iant)?|perfect|wonderful|fantastic|superb|good|cool|marvellous|splendid|terrific)(?:\s+(?:pick|choice|one|find|then))?",phrase):return True
    if re.fullmatch(r"(?:that|it|this)(?: one)? is (?:lovely|great|nice|perfect|excellent|beautiful|wonderful|fantastic|ideal|spot on)|i(?: am|'m) happy(?: with (?:that|it|this)(?: one)?)?|happy with (?:that|it|this)(?: one)?",phrase):return True
    return False


def approval_speech(reply):
    """Every part of the reply is a plain go-ahead, appraisal or social act about the asked selection."""
    text=words(str(reply or '').replace('’',"'"))
    parts=[re.sub(r"\b(that|it|one)'s\b",r'\1 is',part).strip(' .!') for part in re.split(r'[,;.!—–]',text)]
    parts=[part for part in parts if part]
    if any(re.match(r"(?:no|nope|nah|not|never|don't|do not|cancel|stop|wait|hold)\b",part) for part in parts):return False
    return bool(parts) and all(approval_act(part) or conversational(part,'approval') for part in parts)


def conversational(part,phase,total=None,currency=''):
    """Classify non-material speech acts in the current question transaction."""
    phrase=words(part.replace('’',"'")).strip(' .!;:-—–')
    phrase=re.sub(r"\b(that|it|one)'s\b",r'\1 is',phrase)
    phrase=re.sub(r'\bi have to say\b','',phrase).strip()
    phrase=re.sub(r'\bif (?:that helps|you please|that is okay with you)\b','',phrase)
    if phase in ('approval','combined') and re.fullmatch(r'(?:what is (?:the )?total price|which (?:one|[a-z]+) is (?:that|it))\?',phrase):return True
    if '?' in phrase or re.search(r'\b(?:must|should|needs? to|require\w*|if|unless|assuming|provided|as long as|make sure|only when|receipt|warranty|deliver\w*|arriv\w*|ships?|returned|unacceptable|avoid|exclude|gift wrap)\b',phrase):return False
    bits=[s.strip() for s in re.split('[,—–]',phrase) if s.strip()]
    if len(bits)>1:return all(conversational(bit,phase,total,currency) for bit in bits)
    lead=re.match(r'^(yes|yeah|yep|yup|okay|ok|alright|certainly|absolutely|sure(?: thing)?|perfect|great|fine|ideal|excellent|lovely|brilliant|wonderful|oh|hmm)\b\s*',phrase)
    if lead:phrase=phrase[lead.end():].strip()
    if not phrase:return True
    if re.fullmatch(r'(?:that|this|it)(?: one)? (?:is )?(?:great|perfect|fine|lovely|brilliant|ideal|excellent|spot on|just right)(?: for (?:me|us))?',phrase):return phase in ('approval','combined')
    # The asked selection appraised as the intended one carries no new content.
    if re.fullmatch(r"(?:that|this|it)(?: one)? is (?:exactly |just )?(?:the one|what) (?:i|we) (?:had in mind|wanted|was after|were after|was looking for|were looking for|meant)",phrase):return phase in ('approval','combined')
    if re.fullmatch(r'thanks?(?: a lot)?|thank you',phrase):return True
    # An acknowledgement of a notice carries no material content.
    if re.fullmatch(r"(?:(?:thanks?|thank you)(?: so much| a lot)? for (?:letting me know|telling me|the (?:update|heads[- ]up|note)|keeping me (?:posted|updated|informed))|noted|got it|good to know|understood)",phrase):return True
    if phase in ('approval','combined') and re.fullmatch(r'(?:please )?show me something else',phrase):return True
    if phase=='information' and phrase=='that answers my question':return True
    if phase in ('approval','combined') and re.fullmatch(r"(?:that|it|this) is the one i(?: would|'d) (?:choose|select|pick)(?: too)?",phrase):return True
    if phrase=='that is exactly what i need':return phase in ('approval','combined')
    if phase in ('consent_scope','execution_scope','revision','response_scope') and re.fullmatch(r'(?:that|it) (?:was|is) (?:just|only) (?:a )?reminder',phrase):return True
    if re.fullmatch(r'(?:thanks|thank you|sorry|please|no(?: thanks)?|of course|not that one|not a problem|i(?: would|\'d)? rather not)',phrase):return True
    if phase is not None:
        if re.fullmatch(r'(?:please )?(?:go ahead|go for it|proceed(?: with (?:the )?purchase)?|(?:buy|order|purchase) (?:it|this|that|them|the order|this order))',phrase):return True
        if re.fullmatch(r'(?:i )?(?:approve|authorize|confirm) (?:the|this|that) (?:order|purchase|selection)',phrase):return True
    if re.fullmatch(r'(?:it|that|this) (?:works(?: for me)?|is the one|is fine(?: with me)?|looks (?:great|good))',phrase):return True
    if phase in ('approval','combined') and re.fullmatch(r'(?:(?:that|it|this) )?sounds? (?:good|great|fine|perfect|right)(?: to me)?',phrase):return True
    if re.fullmatch(r'(?:i )?trust your (?:choice|pick|judg(?:e)?ment)|(?:thank you|thanks) for (?:(?:choosing|finding|selecting|picking|locating|checking|looking|verifying|comparing)(?: (?:this|that|it)(?: one)?)?|your (?:assistance|help))',phrase):return True
    if re.fullmatch(r"it is (?:a )?(?:(?:christmas|anniversary|birthday) )?(?:gift|present) for my [a-z]+|i(?: have|'ve) been looking for (?:one|something)(?: of these)?(?: for (?:a while|so long|ages|days|weeks|months|years))?",phrase):return True
    matched=re.fullmatch(r'([0-9]+(?:\.[0-9]+)?) '+re.escape(words(currency))+r' is fine',phrase) if currency else None
    return bool(matched and total is not None and dec(matched[1])==total)


def negated_literals(text,values):
    """Values the raw reply places under its own negation or exclusion.

    "neither X nor Y" and "not X or Y" exclude both members; a negator or an
    exclusion head before a value in the same clause excludes it. A leading
    answer particle is the answer, not a scope, when it stands alone ("No, it
    has to be steel", "No. Steel.", "No - steel") or a clause starts right after
    it ("No it has to be steel", "No the steel one"); a bare "No plastic"
    excludes it.
    """
    plain=' '.join(str(text or '').replace('’',"'").casefold().split())
    plain=re.sub(r"^(?:no|nope|nah)(?:\s*(?:[,.:;!—–]+|-+(?=\s|$)|$)\s*|\s+(?=(?:it|i|i'd|i'm|it's|that's|we|you|they|he|she|this|that|these|those|there|the|a|an|my|our|just|only|actually|rather|instead|thanks|thank|sorry|not|never|please)(?!\w)))",'',plain)
    found=set()
    for value in values:
        literal=str(value).casefold().strip()
        if not literal:continue
        pattern=r'(?<!\w)'+re.escape(literal)+r'(?!\w)'
        for match in re.finditer(pattern,plain):
            clause=re.split(r'[.,;:!?—–]|\s-\s|\bbut\s+(?!not\b)',plain[:match.start()])[-1]
            if re.search(r"\b(?:neither|nor|not|no|never|without|non|nothing|none|except|excluding|avoid|isn't|aren't|don't|doesn't|won't)\b",clause) or exclusion_marker(plain[:match.end()],literal) is not None:found.add(str(value));break
    return found


def reply_label_conflict(text,op,value):
    """The raw reply contradicts the interpreted relation's polarity.

    A positive label (eq, one_of) on a value the reply negates, or an exclusion
    label (ne) on a value the reply plainly affirms, is contradicted.
    """
    values=[v for v in (value if isinstance(value,list) else [value]) if isinstance(v,(str,int,float)) and not isinstance(v,bool)]
    plain=' '.join(str(text or '').replace('’',"'").casefold().split())
    mentioned=[v for v in values if re.search(r'(?<!\w)'+re.escape(str(v).casefold())+r'(?!\w)',plain)]
    if not mentioned:return False
    negated=negated_literals(text,mentioned)
    if op in ('eq','one_of'):return bool(negated)
    if op=='ne':return len(negated)<len(mentioned)
    return False


def instruction_shape(part,coordinates,labels=()):
    """Validate the minimal surface of already committed coordinates only."""
    residue=re.sub(r'^\s*hmm\s*,\s*','',part.replace('’',"'"),flags=re.I)
    residue=re.sub(r"\bI['’]d\s+(like|prefer|want)\b",r'I would \1',residue,flags=re.I)
    residue=re.sub(r'^\s*(?:nope|nah)\b\s*[,—–:-]?\s*','',residue,flags=re.I)
    residue=re.sub(r"\b(it|that|there)'s\b",r'\1 is',residue,flags=re.I)
    residue=re.sub(r"\bdoesn't\b",'does not',residue,flags=re.I)
    residue=re.sub(r"\bI['’]m\b",'I am',residue,flags=re.I)
    found=False
    for coordinate in sorted(set(str(c) for c in coordinates if c not in (None,'')),key=len,reverse=True):
        residue,count=re.subn(r'(?<!\w)'+re.escape(coordinate)+r'(?!\w)',' COORD ',residue,flags=re.I);found|=count>0
    if not found:return False
    for label in labels:
        if label:residue=re.sub(r'(?<!\w)'+re.escape(str(label).replace('_',' '))+r'(?!\w)',' SUBJECT ',residue,flags=re.I)
    residue=re.sub(r'^\s*(?:(?:hmm|actually)\s+)?(?:no|not that one)\s*[,—–:-]\s*','',residue,flags=re.I)
    residue=re.sub(r'\bI have to say\b|\bnot a problem\b','',residue,flags=re.I)
    if re.fullmatch(r"COORD\s+is\s+what\s+I(?: am|'m)\s+after[ .!]*",residue.strip(),re.I):return True
    # "I am after COORD" and "COORD or nothing" restate the committed coordinate.
    if re.fullmatch(r"I\s+am\s+(?:after|set on)\s+(?:(?:the|a|an)\s+)?COORD(?:\s+(?:one|version|variant|option))?[ .!]*|(?:(?:the|a|an)\s+)?COORD\s+or\s+nothing[ .!]*",residue.strip(),re.I):return True
    if re.fullmatch(r'(?:the\s+)?COORD\s+(?:version|variant|option|one)\s+is\s+what\s+I\s+need[ .!]*|I\s+am\s+looking\s+for\s+COORD[ .!]*',residue.strip(),re.I):return True
    coordinate_choice=re.fullmatch(r"(?:go for|go with|I(?: would|'d) rather (?:have|pick|choose))\s+(?:the\s+)?COORD(?:\s+one)?(?:\s+instead)?[ .!]*",residue.strip(),re.I)
    if coordinate_choice:return True
    recipient_choice=re.fullmatch(r'(?:get|find|choose|select|bring) +(me|us) +(?:the +)?COORD(?: +(?:one|version|variant|option))?[ .!]*',residue.strip(),re.I)
    if recipient_choice:return True
    # These are grammatical arguments/operators around a witnessed coordinate,
    # not a permitted vocabulary for arbitrary unrepresented shopper clauses.
    residue=re.sub(r"\b(?:i|we|my|our|your|it|its|this|that|one|SUBJECT|yes|no|sure|okay|ok|oh|please|thanks|thank you|actually|exactly|really|still|only|though|instead|a|an|the|new|is|are|be|has|have|do|does|to|must|should|need|needs|want|wants|require|requires|required|would like|would prefer|would want|as long as|provided|assuming|make sure|unless|if|for|in|of|not|without|different from|rather than|from|at or|never|at least|at most|no less than|no more than|less than|more than|up to|short of|mark|under|below|within|and|but|also|remains?|stays?|keep|prefer|optional|essential|drop|withdraw|remove|anymore|no longer|matter|change|replace|set|make|buy|order|budget|total|price|now|made|cost|costs|requirement|requirements|say|buying|soft|hard|nonessential|alternative)\b",' ',residue,flags=re.I)
    return re.sub(r'COORD|[\s,.;!:\-—–]+','',residue)==''

def argument_ok(value,rule,root=None,depth=0):
    if not isinstance(rule,dict) or depth>40:return False
    if root is None:root=rule
    reference=rule.get('$ref')
    if reference:
        if not reference.startswith('#/'):return False
        resolved=path_read(root,[part.replace('~1','/').replace('~0','~') for part in reference[2:].split('/')])
        if resolved is MISSING:return False
        return argument_ok(value,{**resolved,**{k:v for k,v in rule.items() if k!='$ref'}},root,depth+1)
    if 'enum' in rule and value not in rule['enum'] or 'const' in rule and value!=rule['const']:return False
    for key in ('allOf','anyOf','oneOf'):
        if key in rule:
            votes=sum(argument_ok(value,sub,root,depth+1) for sub in rule[key])
            if key=='allOf' and votes!=len(rule[key]) or key=='anyOf' and not votes or key=='oneOf' and votes!=1:return False
    if 'not' in rule and argument_ok(value,rule['not'],root,depth+1):return False
    types=rule.get('type');types=[types] if isinstance(types,str) else types
    if types:
        signatures={'object':isinstance(value,dict),'array':isinstance(value,list),'string':isinstance(value,str),'boolean':type(value) is bool,'integer':type(value) is int,'number':type(value) in (int,float,Decimal) and dec(value) is not None,'null':value is None}
        if not any(signatures.get(kind,False) for kind in types):return False
    if isinstance(value,dict):
        if any(name not in value for name in rule.get('required',[])):return False
        properties=rule.get('properties',{})
        for name,child in value.items():
            sub=properties.get(name,rule.get('additionalProperties',{}))
            if sub is False or isinstance(sub,dict) and not argument_ok(child,sub,root,depth+1):return False
    elif isinstance(value,list):
        if len(value)<rule.get('minItems',0) or len(value)>rule.get('maxItems',100000):return False
        if rule.get('uniqueItems') and len({stable(x) for x in value})!=len(value):return False
        if any(not argument_ok(x,rule.get('items',{}),root,depth+1) for x in value):return False
    elif isinstance(value,str):
        if not rule.get('minLength',0)<=len(value)<=rule.get('maxLength',1000000):return False
        if rule.get('pattern'):
            try:
                if re.search(rule['pattern'],value) is None:return False
            except re.error:return False
    elif type(value) in (int,float,Decimal):
        n=dec(value)
        if n is None:return False
        for key in ('minimum','maximum','exclusiveMinimum','exclusiveMaximum'):
            if key in rule:
                bound=dec(rule[key])
                if key=='minimum' and n<bound or key=='maximum' and n>bound or key=='exclusiveMinimum' and n<=bound or key=='exclusiveMaximum' and n>=bound:return False
    return True


def tri_and(states):
    return -1 if -1 in states else 0 if 0 in states else 1


def atomic(actual,expected,operator,unit='',expected_unit='',exact=False):
    if actual is MISSING or actual is None:return 0
    if expected_unit and words(unit)!=words(expected_unit):return 0
    if operator=='one_of':
        if not isinstance(expected,list):return 0
        results=[atomic(actual,x,'eq',unit,expected_unit,exact) for x in expected]
        return 1 if 1 in results else 0 if 0 in results else -1
    if operator not in ('eq','ne','lt','le','gt','ge'):return 0
    if type(actual) is bool and type(expected) is bool:
        if operator not in ('eq','ne'):return 0
        return 1 if (actual==expected)==(operator=='eq') else -1
    a,b=dec(actual),dec(expected)
    if a is not None and b is not None:
        return 1 if {'eq':a==b,'ne':a!=b,'lt':a<b,'le':a<=b,'gt':a>b,'ge':a>=b}[operator] else -1
    if isinstance(actual,str) and isinstance(expected,str) and operator in ('eq','ne'):
        if exact:return 1 if (actual==expected)==(operator=='eq') else -1
        if words(actual)==words(expected):return 1 if operator=='eq' else -1
    return 0


def word_containment(actual,expected):
    """D.3: an observed property value that states the whole required value as its own words.

    The required phrase must stand in the observed value with word boundaries
    that a hyphen also closes, so "polyester-free" or "non-blue" never contain
    "polyester" or "blue". A privative frame around it ("no", "not", "without",
    "-free", "-less") refuses, unless the required value is itself privative
    ("nickel-free"). Numbers, signs and split value/unit pairs never bridge.
    """
    if not isinstance(actual,str) or not isinstance(expected,str):return False
    wanted=' '.join(expected.casefold().split());seen=' '.join(actual.casefold().split())
    if not wanted or wanted==seen or re.search(r'[0-9+/%]',wanted) or not re.fullmatch(r'[a-z][a-z \-]*[a-z]',wanted):return False
    privative=bool(re.search(r'(?:-|\b)(?:free|less)\b|\b(?:non|no|not|without|anti)\b',wanted))
    for match in re.finditer(r'(?<![\w-])'+re.escape(wanted)+r'(?![\w-])',seen):
        before=seen[:match.start()];after=seen[match.end():]
        if not privative and (re.search(r'\b(?:no|not|non|without|anti|free of|minus)\s*-?\s*$',before) or re.match(r'\s*-?\s*(?:free|less)\b',after)):continue
        return True
    return False


class InferenceModelPolicy:
    LIGHT = 'anthropic/claude-haiku-5.5'
    SPECIALIST = 'anthropic/claude-sonnet-5'
    FALLBACK = 'openai/gpt-6-luna'
    OPENROUTER_CONTROLS = {LIGHT:{'enabled':False},SPECIALIST:{'enabled':False},FALLBACK:{'effort':'none'}}

    def __init__(self):
        provider=(getenv('INFERENCE_PROVIDER') or 'openrouter').strip().lower()
        self.pin=(getenv('ORO_MINER_MODEL_PIN') or '').strip()
        if provider not in ('','openrouter') or self.pin and self.pin not in self.OPENROUTER_CONTROLS:raise ValueError('unsupported explicit inference configuration')
        self.specialized=0;self.unknown_billing=False;self.disabled=set();self.bad_shapes=set();self.total=Decimal(0);self.indeterminate=0;self.unpriced_rejections=0

    def candidates(self,purpose,shape,urgent):
        if self.pin:
            if self.pin==self.SPECIALIST and (self.unknown_billing or self.specialized>=2 or urgent):return []
            return [self.pin,self.pin] if self.pin not in self.disabled and (self.pin,shape) not in self.bad_shapes else []
        route=[self.LIGHT,self.FALLBACK]
        if purpose=='reply' and not urgent and not self.unknown_billing and self.specialized<2:route=[self.SPECIALIST,self.LIGHT]
        return [model for model in route if model not in self.disabled and (model,shape) not in self.bad_shapes]

    def pack(self,model,messages,budget):
        if model not in self.OPENROUTER_CONTROLS:raise ValueError('unapproved model')
        request={'model':model,'messages':messages,'response_format':{'type':'json_object'},'max_tokens':min(2500,budget) if model==self.SPECIALIST else budget,'reasoning':dict(self.OPENROUTER_CONTROLS[model])}
        if len(stable(request).encode())+request['max_tokens']+34816>1000000:raise ValueError('context reserve exhausted')
        return request

    def account(self,body,delivered,explicit_rejection=False):
        usage=body.get('usage',{}) if isinstance(body,dict) else {}
        if not isinstance(usage,dict):usage={}
        billed=dec(usage.get('cost'))
        if billed is not None and billed>=0:self.total+=billed
        else:
            self.unknown_billing=True
            if explicit_rejection:self.unpriced_rejections+=1
        if not delivered and not explicit_rejection:self.indeterminate+=1
        return {'cost_usd':str(billed) if billed is not None and billed>=0 else None,'reported_cost_usd':str(self.total),'cost_unknown':billed is None or billed<0,'delivered':delivered,'transport_cost_unknown':self.indeterminate,'rejected_cost_unknown':self.unpriced_rejections}

    def unpack(self,body,model):
        if not isinstance(body,dict) or body.get('error'):raise ValueError('inference failed')
        reported=body.get('model',model)
        if reported!=model and not re.fullmatch(re.escape(model)+r'-\d{8}',str(reported)):raise ValueError('returned model differs')
        choices=body.get('choices',[])
        if not choices:raise ValueError('missing inference choice')
        choice=choices[0];message=choice.get('message',{})
        if choice.get('finish_reason') in ('length','content_filter','error') or message.get('refusal'):raise ValueError('incomplete or refused inference')
        if any(message.get(key) for key in ('reasoning','reasoning_content','reasoning_details')):self.disabled.add(model);raise ValueError('thinking was observed')
        usage=body.get('usage',{})
        if any((dec(section.get('reasoning_tokens')) or 0)>0 for section in (usage,usage.get('completion_tokens_details',{}),usage.get('output_tokens_details',{})) if isinstance(section,dict)):self.disabled.add(model);raise ValueError('thinking tokens were observed')
        content=message.get('content')
        if not isinstance(content,str) or re.match(r'\s*<(?:think|analysis)>',content,re.I):raise ValueError('JSON content required')
        obj=json.loads(content)
        if not isinstance(obj,dict):raise ValueError('typed object required')
        return obj


COMPILE = """Extract a shopping constraint-table contract for a best-first basket frontier. Return JSON, without reasoning. Use only this request and supplied interfaces. Keep hard requirements distinct from preferences, objectives and duties. Unknown facts stay unknown. Schema: complete:boolean,unresolved:[],items:[{key,kind,quote,quantity,generic,qualifiers?}],predicates:[{key,item,field,op:eq|ne|lt|le|gt|ge|one_of,value,unit,hard,quote,reference?:{id,sku,field}}],budget:{value,unit,quote,strict:boolean}|null,same_seller:{value,quote}|null,question_limit:{value,quote}|null,objective:{mode:none|lexicographic|pareto|frontier,scope:item|basket,criteria:[{field,direction,order?}],quote},voucher?:{kind:fixed|fraction|percent,discount,threshold,unit,quote,cap?,eligible_keys?,same_seller?,must_apply?,strict_threshold?},duties:[{key,kind:approval|message|read,quote,action:{tool,args},when?,depends_on:[],exact_text?,expects_reply?,repeat_on_change?}],actions:[{role:search|detail|offer|message|purchase|decline|quote|cart_add|cart_remove|cart_view|procedure,tool,args,item?,slots:{id:[keys],sku:[keys],quantity:[keys],lines:[keys],message:[keys]},records:{rows:[keys],id:[keys],sku:[keys],title:[keys],category:[keys],attributes:[keys],fields:{field:[keys]},units:[keys],price:[keys],unit:[keys],stock:[keys],seller:[keys],variants?:object,parent?:[keys]},scope?:{description_quote,total:[keys],has_more:[keys],next:[keys],cursor_arg:[keys],page_arg:[keys],page:[keys],pages:[keys],echo:[keys],echo_quote},payable?:{description_quote,total:[keys],unit:[keys],lines:[keys],id:[keys],sku:[keys],quantity:[keys],charges:[keys],complete:[keys],valid_through:[keys]},cart?:{rows:[keys],id:[keys],sku:[keys],quantity:[keys],mode?,quote?}}]. Exact quotes refer to the real source. No fixed category/property rules or guessed currency/stock. Only a source guarantee establishes exhaustive scope. Exact purchase IDs, quantities and final costs must be representable. Optional eligibility_by_item:{item:tree} has {atom:predicate_key},{all:[tree]},{any:[tree]},{not:tree}; soft/retired atoms cannot release hard obligations. choice_groups:[{id,items:[keys],min,max,quote}] select a sourced cardinality. relations:[{id,left:{item,field},op,right?:{item,field},reference?:{id,sku,field},quote,hard,exact?}] retain exact components. fallbacks:[{item,quote,tiers:[{conditions:[predicate_keys]}]} require proof that earlier tiers are infeasible, not search absence. clauses:[{quote,span:[start,end],kind:condition|item|quantity|objective|procedure|context|preference,targets:[represented item/predicate/duty ID or budget|objective|same_seller|question_limit|stock|max_steps|decline_scope]}],coverage_complete:boolean preserve every binding clause; unique quotes are located locally, never relabel obligations context. current_records:{quote},reply_contract:{quote,path,metadata:[paths]},result_contract:{quote,refusal_path?,shopper_path?,shopper_quote?} on an action need affirmative real interface guarantees. A generic role/key is not authority or no-effect proof. Do not invent missing fields, reply paths, checkout arguments, units or reservation guarantees."""

RELATE = """Interpret an actually opened listing for the supplied intent scopes. Return JSON only. meanings:[{item,id,sku,member:boolean,source,quote,qualifiers?}] identifies the requested product and component, not an accessory. values:[{item,id,sku,field,actual,expected,relation:equal|different,source,quote}] is one observed label pair, never a global synonym. bindings:[{predicate,item,field,source,quote,request_quote}] only proposes an actual observed component. facts:[{predicate,id,sku,field,value,unit,source,quote,request_quote}] may interpret explicit title/description evidence for an unbound current predicate. availability:[{id,sku,value:boolean|integer,source,quote}] reads the ENTIRE actual stock label, retaining negatives, uncertainty and quantities. Every quote must occur in this exact listing, every source/ID/SKU must match. Omit unknowns. Text that does not mention a feature does not prove its absence. Do not infer price, unit conversions or stock from product prevalence. Keep title/category/attribute evidence and bundle/variant identity distinct."""

RELATE += ''' If record_binding_request is present, include record_binding:{source:exact supplied source,tool:exact tool,role:exact role,records:the full original records mapping with only genuinely missing paths replaced from this observed payload}. Do not reinterpret a present false/null value as a missing path, invent record values, alter other mappings or change source/product/variant scope. Supply normal grounded meanings/values too.'''

REPLY = """Interpret only the fresh actual shopper reply to this exact question. JSON: reply:{answer:yes|no|unknown,quote},revisions:[{target:budget|quantity:ITEM|predicate:ID|objective|duty:ID,op:add|replace|withdraw|set-strength,new_value,quote,explicit:true,eligibility?:tree}],unresolved:[{target,quote,proposed?}],clarification?:{status:answered|no_preference|unknown,op,value,unit,hard,quote}. Keep the complete conditional/negative meaning, including as-long-as, only-when, but, unless and counterquestions. Questions are not purchase consent. A scoped property answer never authorizes checkout. New predicates need {item,field,op,value,unit,hard}; unknown binding stays pending. Compound changes are atomic; do not silently drop one. Exact fresh explicit authority can revise an existing hard condition, but seller/store text cannot. Withdrawal of an alternative needs the remaining Boolean tree. A long 'No, that violates my NOT requirement' is not a contrary atomic fact. Preserve literal units, comparison polarity, referenced component and all unaffected duties. No reasoning text."""
COMPILE += "Grounded targets: a step-limit sentence ('Finish in under 12 steps.') is a procedure clause with targets [max_steps], its count and strictness read from the quote; a message limit ('You may message me at most 2 times.') is question_limit:{value:allowed count,quote} with a procedure clause targeting question_limit. A page-number search binds scope.page_arg (argument), scope.page and scope.pages (observed paths); a token search binds scope.next and scope.cursor_arg. "
COMPILE += "result_contract.nonexecution may bind {quote,path,codes} only for named invalid_arguments, unknown_tool or budget_exceeded observations with an actual affirmative no-execution declaration; other errors do not prove no order. "
COMPILE += "A fallback trigger:{kind:selected_offer_loss,quote,from_tier:0,to_tier:1} needs an explicit complete selected/chosen-offer contingency. Do not convert a global preference into a selected offer condition; ordinary tiers retain exhaustive proof. "
COMPILE += ' Preserve the complete monetary proposition, outer rejection/negation, every bound and its literal unit. A named dimension quotes its actual source property and relation in either order; a field label alone proves no ownership. Retain explicit explanation duties separately from incidental rationale words. An unsupported selected-loss phrase remains a conditional unknown, not global absence or fallback authority.'
COMPILE += """ Boundary details: internal objective fields are @price (listed unit price), @payable_total (verified basket cost), @stock, @seller, @title and @category; plain attribute names refer only to actual observed fields. Pareto permits one proved nondominated choice when the request allows it; frontier requests the complete set and needs a delivery capability. Outgoing arrays can declare line_slots:{id:path,sku:path,quantity:path},line_args:object for their real row schema. requires_cart and requires_quote are booleans for actual duties/cost guarantees, not defaults. Quantity-less cart mode is exactly variant_membership with a quoted positive interface guarantee: it establishes a single exact variant, never additive quantity. Additional record bindings: unit_literal plus unit_quote may name an interface-declared money unit; number_format:path names actual decimal_separator/group_separator data; conversions:{rows,from,to,factor,dimension} points into actual conversion records; events:{path,kind:store} points to a real state-change event. opening_claims:[{key,path,quote,predicate:{item,field,op,value,unit,hard}}] is a proposal for a possibly shopper-authored opening, requiring fresh shopper confirmation. decline_scope:{quote,stop:all_observed_fail,searches:[{tool,args}]} requires a real explicit numeric after-N-queries decline instruction. Duties can use before_search,after_selection,before_cart,after_cart,after_quote,after_approval,before_buy; dependencies and fresh replies must match exact actions. Optional collections may be absent or null; required evidence may not. Keep exact source quotes while a kind label may preserve their case-normalized spelling. Every substantive symbol, unit, connective and scoped obligation must remain represented."""
REPLY += """ For an explanatory factual answer include the entire reply as quote, preserving its actual comparison and any contradiction. 'Does not matter anymore' can explicitly withdraw the named old condition; 'not essential' can soften it. Negation of the new target does not authorize that target. A confirmed change must be followed by fresh order consent whenever required."""
REPLY += """ An explicit single-budget revision with unresolved monetary semantics also supplies money_uncertainty:{quote:the complete verbatim monetary clause}; this is pending debt, not a new cap. Preserve separate siblings and atomic multi-target changes."""
REPLY += """ When meaning_proposition is supplied, use meaning_answer:{question:the exact question,source:meaning_proposition.source,clause:meaning_proposition.clause,decision:accept|reject for the original vote,answer:only_act|contains_requirement|unknown,quote:the whole fresh answer,residual:[independent new instructions]}. A scoped role answer neither permits checkout nor withdraws a separate material condition. Keep all residuals; alignment and an empty model list are not independent semantic proof."""
COMPILE += """ For a sourced monetary amount/unit whose complete relation is unresolved, supply money_uncertainty:{quote:the complete verbatim monetary source clause}. This is a separate debt, never an inclusive upper-bound default. All other conditions, source coverage and procedures must remain complete:true and validated. Preserve lower, equality, range, approximate and additional operands; unrelated omissions cannot be placed in the monetary debt. A literal-unit change or relation correction needs fresh exact shopper authority."""


REPLY += ''' A registered response_scope question is only about the exact source interpretation and direction; a fresh Yes confirms that reading and never replaces purchase permission. Keep independent and unknown instruction cells. Partition the fresh message by semantic roots and keep each root's speaker, predicate, object, polarity, exact argument ranges, and dependencies. A response cell refers only to the live selection; physical complements and additional recipients, quantities, components, deadlines and subordinate conditions create instruction cells. Keep social acknowledgement and proposal appraisal separate from product facts. Never use an encompassing or complete response claim to delete an open instruction. Optional semantic_event on a response row is {context:the supplied selection_context verbatim,range:[exact start,end],speaker:shopper,subject:selection,direction:accept|reject,depends_on:[],unaccounted:[]}. Keep every real dependency or residual explicit; this is a fallible scope witness, not permission to hide conditions. Include clauses:[{quote,kind:neutral|answer|represented|unresolved,targets:[]}] for minimal source propositions. Separate restatements from new requirements and preserve every extra conjunct, including requirements disclosed during a property answer. The ledger validates each represented span against committed rules; a whole reply quote does not account for an unrelated tail.'''
REPLY += ''' A decision about the proposed selection can add response_to:{question:verbatim current question,subject:selection,items:[current item keys],act:accept|reject} to that minimal clause. This is an event scoped to the pending question, not a blanket neutral label. Keep personal reaction separate from an assertion about a material property or an imperative. New delivery, price, exclusion or procedure content requires its own live instruction even beside valid acceptance. Resolve a shortened name only inside its current whole-value comparison; do not extend it to components, another product or later revisions.'''



def offer_loss_source(trigger,source):
    if trigger is None:return True
    if not isinstance(trigger,dict) or trigger.get('kind')!='selected_offer_loss' or trigger.get('from_tier')!=0 or trigger.get('to_tier')!=1:return False
    phrase=trigger.get('quote')
    if not in_source(phrase,source):return False
    if source.count(phrase)!=1:return False
    offset=source.index(phrase);prior=re.split(r'[.!?\n]',source[:offset])[-1]
    if prior.strip():return False
    after=source[offset+len(phrase):]
    if not phrase.rstrip().endswith(('.', '!', '?')):
        boundary=re.match(r'\s*[.!?](.*)',after,re.S)
        if boundary is None:return False
        after=boundary[1]
    if re.match(r'\s*(?:otherwise|else|if not)\b',after,re.I):return False

    condition=r'if\s+(?:(?:the|my)\s+)?(?:selected|chosen|committed)\s+(?:offer|variant|SKU|item)\s+(?:(?:is|becomes)\s+(?:unavailable|out of stock|no longer available)|is no longer in stock|sells out|disappears)'
    consequence=r'(?:then\s+)?(?:buy|use|choose|take)\s+(?:(?:the|a)\s+)?(?:next|second|alternative|following)\s+(?:tier|option|variant|offer)\s+instead'
    return bool(re.fullmatch(condition+r'\s*,?\s*'+consequence+r'[.!]?',phrase,re.I))


LOSS_TAILS={tuple(x.split()) for x in (
    'disappears','disappear','vanishes','vanish','is gone','has gone','goes away','sells out','sell out','is sold out',
    'runs out','run out','runs out of stock','goes out of stock','go out of stock','is out of stock','becomes out of stock',
    'is unavailable','becomes unavailable','become unavailable','goes unavailable','is no longer available',
    'becomes no longer available','is no longer in stock','is no longer offered','is no longer sold','is no longer listed',
    'is discontinued',"can't be found",'cannot be found',"can't be bought",'cannot be bought','stops being available',
    'stop being available','stops being sold')}


def loss_antecedent(condition):
    """Token test: a conditional head, an exact/selected offer subject, then one loss tail."""
    tokens=condition.casefold().replace('’',"'").split()
    if tokens[:1] in (['if'],['should']):tokens=tokens[1:]
    elif tokens[:2]==['in','case']:tokens=tokens[2:]
    else:return False
    if not (tokens[:2] in (['that','exact'],['this','exact']) or tokens[:1] in (['selected'],['chosen'],['committed']) or tokens[:2] in (['the','selected'],['my','selected'],['the','chosen'],['my','chosen'],['the','committed'])):return False
    return any(len(tokens)>len(tail)+1 and tuple(tokens[-len(tail):])==tail for tail in LOSS_TAILS)


def tier_commands(body):
    """`;`-separated commands, also split where `and` introduces an alternative verb."""
    out=[]
    for command in body.split(';'):
        words_=command.strip().split(' ')
        start=0
        for i,word in enumerate(words_):
            if word.casefold()=='and' and i+1<len(words_) and words_[i+1].casefold().strip(',') in ('try','use','choose','take','buy','pick','select','switch','go','then'):
                out.append(' '.join(words_[start:i]).strip(' ,'));start=i+1
        out.append(' '.join(words_[start:]).strip(' ,'))
    return [c for c in out if c]


def conditional_tier_permission(trigger,fallback,source):
    """Prove preferred-work independence from a retained loss-only permission."""
    quote=trigger.get('quote','');scope=fallback.get('quote','')
    if not in_source(quote,scope) or not in_source(scope,source) or source.count(quote)!=1:return False
    start=source.index(quote);sentence=source[start:].split('.',1);instruction=sentence[0].strip()
    if re.split(r'[.!?\n]',source[:start])[-1].strip():return False
    if len(sentence)>1 and re.match(r'\s*(?:otherwise|else|if not)\b',sentence[1],re.I):return False
    if quote.rstrip(' .!')!=instruction and quote.rstrip(' .!')!=instruction.split(',',1)[0]:return False
    if ',' not in instruction:return False
    condition,body=instruction.split(',',1)
    if not loss_antecedent(condition):return False
    # The complete conditional above is a loss-only lower-tier permission.
    # Its preceding source need not use one particular preference verb; all
    # independent mandatory rules still validate in the normal controller.
    alternative_found=False
    for command in tier_commands(body):
        if re.fullmatch(r'keep (?:the |my )?(?:budget|stock)(?: and (?:the )?(?:budget|stock))?(?: requirements?)? (?:firm|unchanged)',command,re.I):continue
        alternative=re.fullmatch(r'(?:then )?(?:try|use|choose|take|buy|pick|select|switch to|go with|go for) (?:the |an? )?(?:another|different|next|alternative|second|following|other) ([\w /-]+?)(?:,\s*(?:the\s+)?same\s+[\w /-]+?,?)?(?: before (?:changing|switching) [\w /-]+)?',command,re.I)
        if not alternative or re.search(r'\b(?:and|or|but|not|never|unless|if|must|only|ask|include|deliver|after|before|pay|spend|price|cost|budget)\b',alternative[1],re.I):return False
        alternative_found=True
    return alternative_found


def natural_branch_shift(trigger,fallback,source,rules):
    """Typed trigger over a whole natural loss sentence; returns the moved rule.

    Tokens of the single alternative command must read `another|different|
    other <moved> of the same <kept> before changing|switching <kept>(s)`;
    tier 0 must hold both rules and tier 1 only the kept one.
    """
    if not isinstance(trigger,dict) or (trigger.get('kind'),trigger.get('from_tier'),trigger.get('to_tier'))!=('selected_offer_loss',0,1):return None
    sentence=str(trigger.get('quote',''))
    if not in_source(sentence,source) or source.count(sentence)!=1:return None
    tail=source[source.index(sentence)+len(sentence):]
    if not sentence.rstrip().endswith(('.','!')):
        # A quote without its own stop must end exactly at the sentence end.
        if not re.match(r'\s*[.!?]',tail):return None
        tail=re.sub(r'^\s*[.!?]','',tail)
    if re.match(r'\s*(?:otherwise|else|if not)\b',tail,re.I):return None
    if not conditional_tier_permission({**trigger,'quote':sentence.rstrip(' .!')},fallback,source):return None
    shifts=[]
    for command in tier_commands(sentence.rstrip(' .!').split(',',1)[1]):
        tokens=command.casefold().replace(',',' , ').split()
        if 'same' not in tokens or 'before' not in tokens:continue
        at=next((i for i,x in enumerate(tokens) if x in ('another','different','other')),None)
        if at is None or at+1>=len(tokens):return None
        moved=tokens[at+1];same=tokens.index('same');before=tokens.index('before')
        between=[x for x in tokens[at+2:same] if x!=',']
        if between not in (['of','the'],['the'],[]) or [x for x in tokens[same+2:before] if x!=',']!=[] or before+3!=len(tokens) or tokens[before+1] not in ('changing','switching'):return None
        kept=tokens[same+1]
        if tokens[before+2].rstrip('s')!=kept.rstrip('s'):return None
        shifts.append((moved,kept))
    if len(shifts)!=1 or len(fallback.get('tiers') or [])<2:return None
    moved,kept=shifts[0]
    def by_field(tier):return {str(rules[name].get('field','')).casefold():name for name in tier.get('conditions',[]) if name in rules}
    zero,one=by_field(fallback['tiers'][0]),by_field(fallback['tiers'][1])
    if moved not in zero or kept not in zero or moved in one or kept not in one:return None
    return zero[moved]


def loss_headed(head):
    """Any subject followed by one loss tail: the branch orders alternatives.

    A contracted copula ("the red one's sold out") is the same tail, a trailing
    "of <thing>" names what ran out, and "there is no <thing> left" is a loss.
    """
    text=re.sub(r"(\w)'s\b",r'\1 is',head.casefold().replace('’',"'"))
    tokens=text.split()
    if 'no' in tokens and tokens[-1:]==['left'] and re.search(r'\bthere\s+(?:is|are|be|was|were)\s+no\b',text):return True
    trimmed=tokens
    for cut in range(1,4):
        if len(tokens)>cut+2 and tokens[-cut-1]=='of':trimmed=tokens[:-cut-1];break
    return any(len(t)>len(tail)+1 and tuple(t[-len(tail):])==tail for t in (tokens,trimmed) for tail in LOSS_TAILS)


def inspection_branch(clause):
    """A loss head whose single command inspects alternatives before a coordinate changes."""
    head,comma,body=clause.partition(',')
    if not comma or not re.match(r'(?:if|should|in case|when)\b',head.strip(),re.I) or not loss_headed(head) or ';' in body:return False
    tokens=body.casefold().strip(' .!').split()
    if tokens[:1]==['then']:tokens=tokens[1:]
    # "first, then other <kept>s" orders the same inspection as "before changing <kept>s".
    order=re.fullmatch(r'(.+?)\s+first,?\s+then\s+(?:the\s+)?(?:other|another|different)\s+([\w-]+)',' '.join(tokens))
    if order:tokens=order[1].split()+['before','changing',order[2]]
    if not tokens or tokens[0] not in ('check','review','look','consider','see','try','inspect','compare') or 'before' not in tokens:return False
    at=tokens.index('before');rest=tokens[at+1:]
    if not rest or rest[0] not in ('changing','switching','swapping') or not 2<=len(rest)<=3:return False
    return not any(word.strip(',') in ('not','never','unless','only','must','ask','buy','pay','spend','budget','price','cost','and','or') for word in tokens[1:at])


def recheck_only(clause):
    """Every consequence command re-checks before a change; nothing is chosen or banned."""
    head,comma,body=clause.partition(',')
    if not comma or not re.match(r'(?:if|should)\b',head.strip(),re.I) or loss_headed(head):return False
    commands=[c.strip(' .!') for c in re.sub(r',?\s*please\s*[.!]?\s*$','',body,flags=re.I).split(';') if c.strip(' .!')]
    for command in commands:
        tokens=command.casefold().split()
        if tokens[:1]==['then']:tokens=tokens[1:]
        if tokens[:4]==['take','a','second','look']:tokens=['check']+tokens[4:]
        elif tokens[:3]==['take','another','look']:tokens=['check']+tokens[3:]
        if not tokens or tokens[0] not in ('check','verify','double-check','recheck','re-check','confirm','review'):return False
        if 'before' not in tokens:return False
        rest=tokens[tokens.index('before')+1:]
        if not rest or rest[0] not in ('changing','switching') or len(rest)>3:return False
        middle=tokens[1:tokens.index('before')]
        if any(word in ('and','or','not','buy','order','ask','tell','notify','stop','cancel') for word in middle) or any(word in ('and','or','not','then') for word in rest):return False
    return bool(commands)


def source_order_cells(source,plan,validated_fallbacks=None):
    """Retain an omitted ordered loss branch without inventing its tiers."""
    guards={}
    for match in re.finditer(r'(?:^|[.!?\n])\s*((?:if|should|in case|when)\b[^.!?\n]*)',source,re.I):
        clause=match[1].strip()
        if not re.search(r'\bbefore\s+(?:changing|switching|swapping)\b|\bfirst,?\s+then\s+(?:the\s+)?(?:other|another|different)\b',clause,re.I):continue
        if recheck_only(clause):continue
        if not conditional_tier_permission({'quote':clause},{'quote':source},source) and not inspection_branch(clause):raise ValueError('ordered conditional source is not independent of preferred work')
        if any(in_source(clause,row.get('quote','')) for row in plan.get('fallbacks',[]) or []):continue
        prior=source[:match.start(1)].rstrip().rstrip('.!?\n ')
        preference=re.fullmatch(r'I\s+(?:strongly\s+)?prefer\s+(?:the\s+)?(.+)',re.split(r'[.!?\n]',prior)[-1].strip(),re.I)
        if not preference or len(plan.get('items',[]))!=1 or plan.get('choice_groups') or plan.get('eligibility_by_item') or plan.get('eligibility'):raise ValueError('omitted ordered branch has no independently bound preferred scope')
        item=str(plan['items'][0]['key']);rest=preference[1];conditions={}
        fallback=(validated_fallbacks or {}).get(item)
        commands=[part.strip().rstrip(' .!') for part in clause.split(',',1)[1].split(';')]
        scope=fallback.get('quote','').strip().rstrip(' .!') if fallback else ''
        # A hard atom can belong to a validated preference tier. The exact
        # complete alternative command owns that role, never a generic label.
        owned=set(fallback['tiers'][0]['conditions']) if scope in commands and re.search(r'\bbefore\s+(?:changing|switching)\b',scope,re.I) else set()
        for rule in plan.get('predicates',[]):
            value=rule.get('value')
            # With no fallback at all, a hard equality on the preferred literal
            # already represents it; with a fallback only its owned tier-0 atoms.
            if str(rule.get('item'))!=item or rule.get('hard',True) is not False and str(rule.get('key')) not in owned and fallback is not None or rule.get('op')!='eq' or not isinstance(value,str) or not value:continue
            pattern=r'(?<!\w)'+re.escape(value)+r'(?!\w)'
            if re.search(pattern,rest,re.I):
                conditions[str(rule['key'])]=deepcopy(rule);rest=re.sub(pattern,' ',rest,flags=re.I)
        rest=re.sub(r'\b(?:the|and)\b',' ',rest,flags=re.I)
        if not conditions or rest.strip(' ,/&-'):raise ValueError('preferred source values remain unrepresented')
        guards[item]={'quote':clause,'conditions':conditions}
    return guards


def nonexecution_result(contract,description,observation):
    """Use only a declared, affirmative typed non-execution result contract."""
    row=contract.get('nonexecution')
    if not isinstance(row,dict):return False
    quote=row.get('quote');path=row.get('path');codes=row.get('codes')
    if not in_source(quote,description) or not isinstance(path,list) or not path or not isinstance(codes,list) or not codes:return False
    if any(not isinstance(part,str) or part not in quote for part in path):return False
    if re.search(r"\b(?:may|might|could|not necessarily|no guarantee)\b",quote,re.I) or not re.search(r'\b(?:does not run|did not run|not executed|no purchase was placed)\b',quote,re.I):return False
    if any(code not in {'invalid_arguments','unknown_tool','budget_exceeded'} or code not in quote for code in codes):return False
    actual=path_read(observation,path)
    return isinstance(actual,str) and actual in codes

def effect_window(description):
    """Classify each purchase lemma by its local token window.

    An auxiliary before a participle, an effect predicate after an order noun,
    an order object after a performative verb, an adjacent `automatically` or
    the phrasal `check out` each states an actual purchase effect. A negator in
    the preceding window, or a sorting complement after `ordered`, does not.
    """
    for clause in re.split(r'[.;]|,\s*(?:then|and then)\b',description):
        tokens=[x.casefold() for x in re.findall(r"[A-Za-z']+",clause)]
        for i,token in enumerate(tokens):
            left=tokens[max(0,i-4):i];right=tokens[i+1:i+4]
            if any(x in ('not','never','no','cannot',"can't","doesn't","don't","won't",'without') for x in left):continue
            # "before you place an order" refers to some other later operation.
            marks=[j for j,x in enumerate(left) if x in ('before','after','until','once','unless','if')]
            if marks and set(left[marks[-1]+1:])<={'you','we','they','i','the','agent','shopper','customer'}:continue
            # A payment/acquisition participle states the same effect ("is paid for").
            if token in ('paid','charged','billed','acquired') and (left and left[-1] in ('is','are','gets','get','got','be','becomes') or right[:1] and right[0] in ('automatically','immediately','instantly')):return True
            # Passive phrasal "is checked out" is a checkout effect.
            if token=='checked' and right[:1]==['out'] and left and left[-1] in ('is','are','gets','get','got','be','becomes'):return True
            # A finite payment/acquisition verb with an object ("charges you for",
            # "acquires the best match", "it orders the top result").
            if token in ('acquires','charges','bills','pays','orders','reserves') and right[:1] and right[0] in ('the','a','an','its','their','whatever','any','every','each','one','it','them','this','that','all','you','your'):
                if token=='orders' and left and left[-1] in ('your','my','our','the','recent','past','previous','all','lists','list','shows','show','view','views','returns','displays','of'):continue
                return True
            if token in ('bought','purchased','ordered') and (left and left[-1] in ('is','are','gets','get','got','be','becomes') or len(left)>1 and left[-2] in ('is','are','gets','get','be') or right[:1] and right[0] in ('automatically','immediately','instantly')):
                if token=='ordered' and right[:1] and re.fullmatch(r'by|from|in|according|alphabetical\w*|chronological\w*|ascending|descending|newest|oldest|randomly',right[0]):continue
                return True
            if token in ('purchase','purchasing','order','ordering','checkout','buying') and right[:1] and right[0] in ('is','are','happens','occurs','will','gets'):
                rest=' '.join(right)
                if re.match(r'(?:is|are|happens|occurs) (?:automatic|automatically|immediate|immediately|instant|instantly)|(?:is|are|gets|will be) (?:\w+ )?(?:placed|submitted|created|made|completed|executed)',rest+' '+' '.join(tokens[i+4:i+6])):return True
            if token in ('places','place','placing','submits','submitting','creates','creating','triggers','triggering','completes','executes') and len(right)>1 and right[0] in ('an','a','the','your','one') and right[1] in ('order','purchase','checkout'):return True
            if token=='automatically' and right[:1] and re.fullmatch(r'(?:buys?|purchases?|orders?|checks?)',right[0]):return True
            # A finite purchase verb taking an object ("each search buys the top result").
            if token in ('buys','purchases') and right[:1] and right[0] in ('the','a','an','its','their','whatever','any','every','each','one','it','them','this','that','all'):return True
            if token in ('check','checks','checking') and right[:1]==['out']:
                # Phrasal "check out the facts/specs" reads information.
                obj=[x for x in right[1:3] if x not in ('the','its','their','our','all')]
                if obj and re.fullmatch(r"facts?|specs?|specifications?|details?|info(?:rmation)?|reviews?|descriptions?|listings?|options?|photos?|images?|ratings?|features?|attributes?",obj[0]):continue
                return True
    return False


def result_side_operation(description):
    """A compound clause acting on a search result with an undeclared non-read verb."""
    reading={'show','shows','return','returns','list','lists','display','displays','highlight','highlights','rank','ranks','sort','sorts','mark','marks','view','views','open','opens','preview','previews','include','includes'}
    for clause in re.split(r',\s*(?:and\s+)?then\b|\band(?:\s+then)?\b|\bthen\b',description,flags=re.I)[1:]:
        tokens=[x.casefold() for x in re.findall(r"[A-Za-z']+",clause)]
        # Ordering/sorting a result collection "by <coordinate>" arranges data.
        if tokens[:1] and tokens[0] in ('order','sort','arrange','rank','group') and 'by' in tokens:continue
        if len(tokens)>=3 and tokens[1] in ('the','its','whatever','each','every','any') and any(x in ('result','results','match','matches','hit','hits','item','items','product','products','listing','listings') for x in tokens[2:4]) and tokens[0] not in reading:return True
    return False


def interface_terminal_effect(description):
    """Resolve terminal verbs separately from nominal order metadata."""
    if effect_window(description):return True
    for match in re.finditer(r'(?:^|[.;]\s*|\b(?:and|then)\s+)(?:(?:also|then)\s+|[^\W\d_]+ly[, ]+)*(buy|order|purchase|checkout|decline|place (?:an?|the) order)\b',description,re.I):
        verb=match[1].casefold();tail=re.split(r'[.;,]',description[match.end():],maxsplit=1)[0].strip()
        # A noun subject or noun modifier is not an imperative purchase once
        # the token windows above have found no stated purchase effect.
        if verb in {'buy','checkout'} and re.fullmatch(r'(?:[^\W\d_]+\s+){0,2}(?:is|are|was|were|can|may|will)\b.*',tail,re.I):continue
        # The act located in another step/tool is not this interface's effect.
        if re.fullmatch(r'(?:happens?|occurs?|takes\s+place)\s+(?:(?:in|at|via|through|with|on)\s+(?:a|an|the)?\s*(?:separate|another|different|later|other|dedicated)\b.*|elsewhere\b.*|separately\b.*|later\b.*)',tail,re.I):continue
        if verb=='purchase' and re.match(r'(?:approval|confirmation|consent|permission)s?\b',tail,re.I):continue
        if verb=='order' and re.fullmatch(r'(?:the\s+)?(?:search\s+)?results\s+by(?:\s+[^\W\d_][\w-]*){1,3}',tail,re.I):continue
        if verb in {'order','purchase'}:
            # A noun-of construction or subject with a finite predicate has
            # no imperative purchase object. Actual compound verbs remain.
            if re.match(r'^of\b',tail,re.I):continue
            # Ordering a result collection by one literal coordinate sorts
            # data. This owns only the complete local object; the scan still
            # checks any separately declared purchase operation.
            if verb=='order' and re.fullmatch(r'(?:the\s+)?(?:search\s+)?results\s+by\s+[^\W\d_][\w-]*',tail,re.I):continue
            nominal=re.fullmatch(r'((?:[^\W\d_]+\s+){0,3})(?:is|are|can|may|should|must|will)\b.*',tail,re.I)
            if nominal and not re.search(r'\b(?:that|which|who|and|or|if|unless)\b',nominal[1],re.I):continue
            if re.fullmatch(r'matters|follows?\s+.+',tail,re.I):continue
        return True
    return False


def interface_shopper_message(description):
    """Compose declared sender/act/recipient through agency and purpose frames."""
    verb=r'(?:sends?|asks?|delivers?|transmits?|forwards?|submits?|notifies|notify|texts?|repl(?:y|ies)|messages?|talks?|chats?|contacts?|posts?|writes?|communicates?|reaches? out)'
    recipient=r'\b(?:shopper|customer|buyer|user)\b'
    for clause in re.split(r'[.;]',description):
        text=clause.strip()
        # A heading does not hide a second actual operation: terminal effects
        # were already scanned across the entire original declaration.
        if ':' in text:text=text.split(':',1)[1].strip()
        for _ in range(4):
            previous=text
            text=re.sub(r'^\s*(?:(?:an?|this|the) (?:tool|interface|function|action)(?: that)? |(?:you|the agent) (?:can|may) |(?:lets|allows|enables) (?:you|the agent) (?:to )?|use (?:this(?: tool| interface)?|it) to )','',text,flags=re.I)
            if previous==text:break
        if re.match(verb+r'\b',text,re.I) and re.search(recipient,text,re.I):return True
        if re.match(r'(?:(?:the|a|an) )?(?:message|question|reply|note)\b.*\b(?:is|will be|can be) (?:sent|delivered|transmitted|forwarded)\b',text,re.I) and re.search(recipient,text,re.I):return True
        if re.match(r'(?:interface )?for (?:sending|asking|contacting|messaging|communicating)\b|to (?:ask|contact|message)\b',text,re.I) and re.search(recipient,text,re.I):return True
    return False


def superlative_active(source,start):
    """Token-window role of one superlative: True current, False inactive, None unknown."""
    sentence_start=max(source.rfind(mark,0,start) for mark in '.!?;\n')+1
    stop=min([i for i in (source.find(mark,start) for mark in '.!?;\n') if i>=0] or [len(source)])
    before=re.findall(r"[a-z']+",source[sentence_start:start].replace('’',"'").casefold())
    after=re.findall(r"[a-z']+",source[start:stop].replace('’',"'").casefold())[1:]
    # Negation reaches only its own clause: clause punctuation or a contrastive
    # restrictor ("not fussy about colour just the cheapest") closes it.
    local=re.findall(r"[a-z']+",re.split(r'[,:—–]',source[sentence_start:start].replace('’',"'").casefold())[-1])
    restrictors={'just','only','simply','merely','but','instead','rather'}
    cut=max([i for i,word in enumerate(local) if word in restrictors] or [-1])
    if cut>=0 and set(local[cut+1:])<={'the','a','an','one','get','buy','pick'}:return True
    local=local[cut+1:]
    negators={'not','never','no',"isn't","doesn't","don't","won't",'without'}
    if negators&set(local[-6:]):return False
    head=after[:6]
    # A descriptive claim about cheap things, or denied importance, requests nothing.
    if set(head[:3])&{'tend','tends','tended','usually','often','typically','break','breaks','broke','lasted','fail','fails','failed'} and not {'buy','get','find','choose','pick','select','order','want','need'}&set(before):return False
    if set(head[:4])&{'hardly','barely','scarcely'} and set(head[:5])&{'matter','matters','counts'}:return False
    for i,word in enumerate(head):
        if word in ("isn't","doesn't","needn't") or word=='is' and head[i+1:i+2]==['not'] or word in ('unimportant','irrelevant'):return False
        if word in ('is','are','was','would','should','must','will'):break
    requests={'buy','get','find','choose','pick','select','order','want','need','prefer','like','looking'}
    # A third party's own habit ('my neighbour only ever buys the cheapest')
    # reports someone else's choice; it is not the shopper's objective.
    third={'buys','bought','gets','picks','picked','chooses','chose','orders','ordered','prefers','preferred','likes','liked','wants','wanted','goes','went','swears','grabs','grabbed'}
    subject=[word for word in local if word not in {'only','ever','always','just','usually','often','never','still','also','really','honestly'}]
    if third&set(local) and subject and subject[0] not in {'i','we','you',"i'd","i'll","i'm","we'd","we'll"}:return False
    if requests&set(before):return True
    # A closed request tail ("the cheapest please / will do / is fine") asks for it.
    if head[:1]==['please'] or head[:2] in (['will','do'],['would','do'],['is','fine'],['works','fine']) or head[:1]==['works']:return True
    past={'was','were','got','bought','had','regretted','used','last','previously','old','previous','former'}
    if past&set(before+after):return False
    return True if not before else None


def total_basis(tail,plan):
    """Drop trailing whole-basket basis tokens when the plan really has several lines."""
    tokens=tail.split()
    lowered=[x.casefold() for x in tokens]
    forms=[['for','both'],['for','both','items'],['across','both'],['across','both','items'],['for','the','pair'],['for','the','two'],['for','all'],['for','all','items'],['for','them','both'],['for','the','whole','basket'],['for','the','whole','order'],['for','the','entire','order']]
    for form in sorted(forms,key=len,reverse=True):
        if lowered[-len(form):]==form:
            paired=any(x in ('both','pair','two') for x in form)
            if len(plan.get('items',[]))<2 or paired and len(plan.get('items',[]))!=2:return tail,False
            return ' '.join(tokens[:-len(form)]),True
    return tail,False


def source_frontier_objective(source,plan):
    """Keep the source aggregate's head and direction separate from money.

    A missing extraction is not an implicit first-fit objective. Named totals
    need a matching native coordinate; only an actually monetary total can
    acquire the payable coordinate. Unknown residual meaning stays unresolved.
    """
    objective=deepcopy(plan.get('objective') or {'mode':'none','scope':'item','criteria':[]})
    # The canonical minimum-price synonyms name exactly the minimum listed-price
    # coordinate; the cheapest check below still needs its source quote.
    if isinstance(objective,dict) and str(objective.get('mode','')).casefold() in ('minimize_price','cheapest_fitting') and not objective.get('criteria'):
        objective={'mode':'lexicographic','scope':objective.get('scope') if objective.get('scope') in ('item','basket') else 'item','criteria':[{'field':'@price','direction':'min'}],'quote':objective.get('quote','')}
    objective.pop('_source_debt',None)
    for row in objective.get('criteria',[]):
        if isinstance(row,dict):row.pop('_source_total',None)
    def subsequent(rest,criteria,index):
        if not rest:return index==len(criteria)-1
        parts=[p.strip(' ,') for p in re.split(r'\b(?:and\s+then|then|and)\s+',rest,flags=re.I) if p.strip(' ,')]
        if not parts:return False
        for phrase in parts:
            index+=1
            if index>=len(criteria):return False
            instruction=re.fullmatch(r'(minimi[sz]e|maximi[sz]e|(?:the )?lowest|(?:the )?highest)\s+(?:the\s+)?(.+)',phrase,re.I)
            if not instruction:return False
            direction='min' if re.search(r'min|low',instruction[1],re.I) else 'max'
            coordinate=criteria[index];field=str(coordinate.get('field','')).replace('_',' ')
            head=instruction[2].strip()
            owned=(field and not field.startswith('@') and head.casefold()==field.casefold()) or (coordinate.get('field')=='@payable_total' and bool(re.fullmatch(r'(?:final )?(?:price|cost|payable total)',head,re.I)))
            if not owned or coordinate.get('direction','min')!=direction:return False
        return index==len(criteria)-1
    for match in re.finditer(r'\b(?:the\s+)?(lowest|highest)\s+total\b([^.!?;]*)',source,re.I):
        tail=match[2].strip();direction='min' if match[1].casefold()=='lowest' else 'max'
        tail,basket_basis=total_basis(tail,plan)
        if basket_basis and objective.get('mode')!='none' and objective.get('scope')!='basket':raise ValueError('whole-basket basis needs basket aggregation')
        prefix=re.split(r'[.!?;\n]',source[:match.start()])[-1]
        if not cap_context_proved(prefix,'',plan) and not re.fullmatch(r'\s*(?:please )?(?:choose|select|pick|prefer)(?: (?:the|a|an))?\s*',prefix,re.I):raise ValueError('aggregate objective governor is unresolved')
        budget=plan.get('budget') or {};monetary=not tail
        monetary=monetary or bool(re.fullmatch(r'(?:price|cost|payable(?: amount)?)',tail,re.I))
        if not monetary and budget.get('unit'):
            try:monetary=money_operator(tail,budget.get('value'),budget['unit'],plan) is not None
            except ValueError:monetary=False
        criteria=objective.get('criteria',[])
        if objective.get('mode')=='none':
            if not monetary or not (budget or plan.get('money_bounds')):raise ValueError('explicit aggregate objective remains unrepresented')
            objective={'mode':'lexicographic','scope':'basket','criteria':[{'field':'@payable_total','direction':direction}],'quote':match[0][:len(match[0])-len(match[2])].rstrip()+(' '+tail if re.fullmatch(r'(?:price|cost|payable(?: amount)?)',tail,re.I) else '')}
            continue
        quote=objective.get('quote','')
        if not in_source(quote,source):raise ValueError('aggregate objective lacks source ownership')
        multiple=len(plan.get('items',[]))>1 or any(row.get('quantity',1)!=1 for row in plan.get('items',[]))
        if multiple and objective.get('scope')!='basket':raise ValueError('total objective requires whole-basket aggregation scope')
        if monetary:
            if not criteria or criteria[0].get('field')!='@payable_total' or criteria[0].get('direction','min')!=direction:raise ValueError('monetary total has no payable objective coordinate')
        else:
            matched=False
            for index,row in enumerate(criteria):
                field=str(row.get('field','')).replace('_',' ')
                if index or not field or field.startswith('@') or row.get('direction','min')!=direction:continue
                head=re.match(re.escape(field)+r'(?!\w)',tail,re.I)
                if head:
                    owned=match[0][:len(match[0])-len(match[2])]+match[2][:match[2].find(tail)+head.end()]
                    if in_source(owned.strip(),quote):
                        rest=tail[head.end():].strip()
                        matched=subsequent(rest,criteria,index)
                        if not matched and len(criteria)==1 and budget.get('unit'):
                            try:matched=money_operator(rest,budget.get('value'),budget['unit'],plan) is not None
                            except ValueError:pass
                if matched:row['_source_total']=True
            if not matched:raise ValueError('named aggregate cannot inherit an omitted or mismatched coordinate')
    for match in re.finditer(r'\bcheapest\b',source,re.I):
        if superlative_active(source,match.start()) is False:continue
        criteria=objective.get('criteria',[]);quote=objective.get('quote','')
        owned=in_source(quote,source) and bool(re.search(r'\bcheapest\b',quote,re.I))
        represented=objective.get('mode')!='none' and criteria and criteria[0].get('field') in {'@price','@payable_total'} and criteria[0].get('direction','min')=='min' and not criteria[0].get('order')
        represented=represented and (objective.get('mode')=='lexicographic' or len(criteria)==1)
        if not owned or not represented:objective['_source_debt']={'target':'objective','quote':match[0],'source':'request','attempted':True,'reason':'explicit monetary superlative has no faithful compiled coordinate'}
    return objective


class FrontierLedger:
    """Versioned observations and independently propagated basket constraints."""
    def __init__(self,request,interfaces,compiled,recover_money=False):
        self.request=request;self.tools={x['function']['name']:deepcopy(x['function']) for x in interfaces};self.plan=frontier_contract_shape(compiled,request,list(self.tools.values()))
        self.recover_money=recover_money
        self.items={};self.rules={};self.actions=[];self.duties={};self.epoch=0;self.offers={};self.journal={};self.members={};self.labels={};self.answers={};self.derived={};self.stock_readings={};self.scopes={};self.quotes={};self.cart=None;self.cart_dirty=False;self.consent=None;self.done={};self.pending=[];self.events=0;self.read_failures=set();self.profile_version=0;self.revision=0
        self.instruction_coverage={}
        self.dimension_owners={}
        self.exhausted_quotes={}
        self.failed_measurements={}
        self.declined_selections=set()
        self._validate()
        if self.dimensions_unbound and len(self.items)!=1:raise ValueError('bare dimension has no unique request item')
        if any(self.entailed_rule(name) is not True or str(self.rules[name]['item']) in self.optional for name in self.dimensions_unbound):raise ValueError('unbound dimension needs mandatory positive scope')
        self.bindings={};self.conversions={}

    def _validate(self):
        c=self.plan
        c['objective']=source_frontier_objective(self.request,c)
        for field in ('choice_groups','fallbacks','relations','opening_claims'):
            if field in c and c[field] is None:c[field]=[]
        for field in ('eligibility_by_item','eligibility'):
            if field in c and c[field] is None:c[field]={}
        # A model's complete flag is neither authority nor a reason to discard
        # partial facts: an open contract keeps every validated cell and its
        # unresolved clauses, and permits only effect-validated reads.
        # Completeness comes from code-side ownership, not from the model's flags:
        # a source-quoted or structured unresolved clause stays a debt (notes
        # already left the list), and an unowned binding sentence is found below.
        self.incomplete=None
        if c.get('unresolved'):
            unresolved=c.get('unresolved') if isinstance(c.get('unresolved'),list) else [c.get('unresolved')]
            self.incomplete={'unresolved':[stable(row) for row in unresolved],'complete':c.get('complete') is True,'coverage_complete':c.get('coverage_complete')}
        for index,item in enumerate(c.get('items',[])):
            key=str(item.get('key','')) if isinstance(item,dict) else ''
            if not key or key in self.items:raise CellDebt('item key is missing or repeated',['items',index,'key'],item.get('key') if isinstance(item,dict) else item)
            if not in_source(item.get('quote'),self.request):raise CellDebt('item quote is not a verbatim request span',['items',index,'quote'],item.get('quote'))
            # The kind is a word of the item's own quote: a placeholder noun
            # ("product") is repaired by the model, never substituted here.
            if not isinstance(item.get('kind'),str) or not item['kind'].strip() or words(item['kind']) not in words(item['quote']):raise CellDebt('item kind must be words of its own quote',['items',index,'kind'],item.get('kind'),item.get('quote'))
            if type(item.get('quantity')) is not int or item['quantity']<1:raise CellDebt('item quantity must be a positive count',['items',index,'quantity'],item.get('quantity'),item.get('quote'))
            if item['quantity']>1 and not stated_count(item['quote'],item['quantity']) and not any(stated_count(sentence,item['quantity']) for sentence in re.findall(r'(?:[^.!?]|\.(?=\d))+',self.request) if item['quote'] in sentence):raise CellDebt('a quantity above one must be stated in the request',['items',index,'quantity'],item['quantity'],item['quote'])
            self.items[key]=deepcopy(item)
        if not self.items:raise ValueError('no represented items')
        for index,rule in enumerate(c.get('predicates',[])):
            key=str(rule.get('key',''))
            if not key or key in self.rules or str(rule.get('item')) not in self.items or rule.get('op') not in ('eq','ne','lt','le','gt','ge','one_of') or not isinstance(rule.get('field'),str) or type(rule.get('hard',True)) is not bool or not in_source(rule.get('quote'),self.request):raise ValueError('unbound predicate')
            if rule.get('hard',True) is not False:source_literal_domain(rule,index)
            self.rules[key]=deepcopy(rule)
        self.money_bounds=native_price_intervals(c.get('money_bounds',[]),self.request,self.items)
        self.dimensions_unbound=price_interval_coverage(self.money_bounds,self.request,c)
        self.budget=deepcopy(c.get('budget'));self.objective=deepcopy(c.get('objective') or {'mode':'none','scope':'item','criteria':[]});self.seller=deepcopy(c.get('same_seller'));self.question_limit=deepcopy(c.get('question_limit'));self.voucher=deepcopy(c.get('voucher'))
        if self.objective.get('_source_debt'):self.pending.append(deepcopy(self.objective['_source_debt']))
        self.source_total_objective=stable((self.objective,sorted((key,row['quantity']) for key,row in self.items.items())))
        if c.get('money_uncertainty') is not None and not self.budget:raise ValueError('monetary gap requires a sourced amount and literal unit')
        if self.budget and (dec(self.budget.get('value')) is None or not self.budget.get('unit') or not in_source(self.budget.get('quote'),self.request)):raise ValueError('budget needs its actual unit and quote')
        if self.budget:
            if 'strict' in self.budget and type(self.budget['strict']) is not bool:raise ValueError('budget strictness requires a boolean')
            try:operator=money_operator(self.request,self.budget['value'],self.budget['unit'],self.plan)
            except ValueError:
                operator=None
                if not self.recover_money:raise
            if operator is None:
                partial=self.plan.get('money_uncertainty');currency=self.budget['unit'];amount=dec(self.budget['value'])
                literal=partial.get('quote') if isinstance(partial,dict) else None
                operands=list(re.finditer(r'(?<![\w.])(\d+(?:\.\d+)?)\s+'+re.escape(currency)+r'(?!\w)',monetary_spelling(literal or '',currency,True)))
                if not self.recover_money or not in_source(literal,self.request) or not any(dec(row[1])==amount for row in operands):raise ValueError('unknown source budget relation has no equality permission')
                financial_literal_coverage(self.request,currency,self.plan)
                count=len(list(re.finditer(r'(?<![\w.])(\d+(?:\.\d+)?)\s+'+re.escape(currency)+r'(?!\w)',monetary_spelling(self.request,currency,True))))
                request_spelling=monetary_spelling(self.request,currency,True)
                covered=[]
                for interval in self.money_bounds:
                    if interval['unit']==currency:
                        phrase=monetary_spelling(interval['quote'],currency,True)
                        if request_spelling.count(phrase)==1:
                            start=request_spelling.index(phrase);covered.append((start,start+len(phrase)))
                count=sum(not any(a<=term.start() and term.end()<=b for a,b in covered) for term in re.finditer(r'(?<![\w.])([0-9]+(?:\.[0-9]+)?)\s+'+re.escape(currency)+r'(?!\w)',request_spelling))
                if self.request.count(literal)!=1 or count!=len(operands):raise ValueError('partial monetary source omits another operand')
                self.pending.append({'target':'budget','monetary_gap':True,'quote':literal,'source':'query','original':deepcopy(self.budget),'single_operand':len(operands)==count==1,'attempted':False})
                self.budget['unresolved']=True
            else:self.budget['strict']=operator
        if not self.budget:self.recover_source_budget()
        if self.objective.get('mode') not in ('none','lexicographic','pareto','frontier') or self.objective.get('scope') not in ('item','basket'):raise ValueError('unknown optimization contract')
        if self.objective['mode']!='none' and (not in_source(self.objective.get('quote'),self.request) or not self.objective.get('criteria')):raise ValueError('optimization is not sourced')
        for rule in (self.seller,self.question_limit,self.voucher):
            if rule and not in_source(rule.get('quote'),self.request):raise ValueError('unsourced basket rule')
        if self.question_limit and (type(self.question_limit.get('value')) is not int or self.question_limit['value']<0):raise ValueError('invalid message allowance')
        # Source step and message ceilings bind whatever the compiled targets say;
        # a compiled allowance can only tighten them.
        self.count_limits=source_count_limits(self.request)
        steps=[row['allowed'] for row in self.count_limits if row['kind']=='steps']
        if steps:self.source_steps=min(steps)
        spoken=[row for row in self.count_limits if row['kind']=='messages']
        if spoken:
            tightest=min(spoken,key=lambda row:row['allowed'])
            if not self.question_limit:self.question_limit={'value':tightest['allowed'],'quote':tightest['quote'].rstrip('.!?;'),'source_owned':True}
            else:self.question_limit['value']=min(self.question_limit['value'],tightest['allowed'])
        if self.voucher and (self.voucher.get('kind') not in ('fixed','fraction','percent') or dec(self.voucher.get('discount')) is None or dec(self.voucher.get('discount'))<0 or dec(self.voucher.get('threshold',0)) is None or dec(self.voucher.get('threshold',0))<0 or not self.voucher.get('unit')):raise ValueError('unsupported voucher')
        self.trees=deepcopy(c.get('eligibility_by_item',c.get('eligibility',{})));self.owned={key:set() for key in self.items}
        def verify(node,item,depth=0):
            if not isinstance(node,dict) or len(node)!=1 or depth>20:raise ValueError('invalid Boolean tree')
            tag=next(iter(node));part=node[tag]
            if tag=='atom':
                if str(part) not in self.rules or str(self.rules[str(part)]['item'])!=item or self.rules[str(part)].get('hard',True) is False or self.rules[str(part)].get('retired'):raise ValueError('invalid/inactive Boolean atom')
                return {str(part)}
            if tag=='not':return verify(part,item,depth+1)
            if tag not in ('all','any') or not isinstance(part,list) or not 1<=len(part)<=64:raise ValueError('invalid Boolean group')
            result=set()
            for child in part:result|=verify(child,item,depth+1)
            return result
        for item,tree in self.trees.items():
            if item not in self.items:raise ValueError('unknown tree item')
            self.owned[item]=verify(tree,item)
        self.groups=deepcopy(c.get('choice_groups',[]));grouped=set()
        for group in self.groups:
            ids=group.get('items',[])
            if not ids or len(set(ids))!=len(ids) or set(ids)-set(self.items) or set(ids)&grouped or type(group.get('min')) is not int or type(group.get('max')) is not int or not 1<=group['min']<=group['max']<=len(ids) or not in_source(group.get('quote'),self.request):raise ValueError('invalid item-choice cardinality')
            grouped|=set(ids)
        self.optional=grouped;self.fallback={}
        for fallback in c.get('fallbacks',[]):
            item=str(fallback.get('item'));tiers=fallback.get('tiers',[])
            if item not in self.items or item in self.fallback or not 2<=len(tiers)<=8 or not in_source(fallback.get('quote'),self.request):raise ValueError('unbound ordered preference')
            used=set()
            for tier in tiers:
                if not isinstance(tier.get('conditions'),list):raise ValueError('fallback conditions need IDs')
                for key in tier['conditions']:
                    if key not in self.rules or str(self.rules[key]['item'])!=item or key in self.owned[item]:raise ValueError('fallback atom has wrong scope')
                    used.add(key)
            trigger=fallback.get('trigger');unknown=None
            moved=natural_branch_shift(trigger,fallback,self.request,self.rules)
            if trigger is None and not moved:
                # The fallback's own quote may carry the complete loss sentence;
                # it is then validated exactly like a typed trigger.
                for piece in re.findall(r'[^.!?]+[.!?]?',str(fallback.get('quote',''))):
                    head=piece.strip().casefold()
                    if not (head.startswith(('if ','should ','in case '))):continue
                    typed={'kind':'selected_offer_loss','quote':piece.strip(),'from_tier':0,'to_tier':1}
                    moved=natural_branch_shift(typed,fallback,self.request,self.rules)
                    if moved:trigger=typed;break
            if moved:trigger={**deepcopy(trigger),'moved':moved}
            elif not offer_loss_source(trigger,self.request):
                if not isinstance(trigger,dict) or trigger.get('kind')!='selected_offer_loss' or trigger.get('from_tier')!=0 or trigger.get('to_tier')!=1 or not in_source(trigger.get('quote'),self.request):raise ValueError('selected-offer fallback is not explicitly sourced')
                if not conditional_tier_permission(trigger,fallback,self.request):raise ValueError('unknown conditional may constrain preferred purchase')
                unknown=deepcopy(trigger)
            self.fallback[item]={**deepcopy(fallback),'trigger':None if unknown else trigger,'unresolved_trigger':unknown};self.owned[item]|=used
        self.source_branch_guards=source_order_cells(self.request,c,self.fallback)
        self.relations=deepcopy(c.get('relations',[]))
        for row in self.relations:
            if not in_source(row.get('quote'),self.request) or row.get('op') not in ('eq','ne','lt','le','gt','ge') or type(row.get('hard',True)) is not bool:raise ValueError('unbound selected relation')
            if str(row.get('left',{}).get('item')) not in self.items or not row['left'].get('field'):raise ValueError('invalid relation left component')
            if row.get('right') and (str(row['right'].get('item')) not in self.items or not row['right'].get('field')) or not row.get('right') and not (row.get('reference',{}).get('id') and row['reference'].get('field')):raise ValueError('invalid relation right component')
        for action in c.get('actions',[]):
            if action.get('tool') not in self.tools or action.get('role') not in ('search','detail','offer','quote','message','purchase','decline','procedure','cart_add','cart_remove','cart_view') or not isinstance(action.get('args',{}),dict):raise ValueError('unsupported action descriptor')
            self._declarations(action);self.actions.append(deepcopy(action))
        # A purchase role needs the interface's own affirmative purchase effect:
        # a decline tool ("end the session without buying") is never a purchase.
        for action in self.actions:
            if action['role']=='purchase' and not affirmative_purchase(self.tools[action['tool']].get('description','')):action['role']='decline'
        self.derive_interface_roles()
        if not self.action('purchase'):raise ValueError('no purchase operation')
        # requires_cart follows the purchase interface: checking out a cart or
        # trolley buys what is in it, so the cart is established first.
        if any(a['role']=='purchase' and re.search(r'\b(?:cart|trolley|basket|bag)\b',self.tools[a['tool']].get('description',''),re.I) for a in self.actions):self.plan['requires_cart']=True
        self.bind_selection_arguments()
        scope=c.get('decline_scope')
        if scope is not None:
            count=re.search(r'\bafter\s+(?:exactly\s+|at most\s+)?(\d+)\s+(?:searches|queries)\b',scope.get('quote',''),re.I)
            if not in_source(scope.get('quote'),self.request) or not count or not re.search(r'\bdecline\b',scope['quote'],re.I) or re.search(r"\b(?:do not|don't|never)\s+decline\b",scope['quote'],re.I) or scope.get('stop')!='all_observed_fail' or not isinstance(scope.get('searches'),list) or len(scope['searches'])!=int(count.group(1)) or not scope['searches']:raise ValueError('unbound search stopping rule')
            if any(not any(a['role']=='search' and a['tool']==row.get('tool') and stable(a.get('args',{}))==stable(row.get('args',{})) for a in self.actions) for row in scope['searches']):raise ValueError('bounded stop requires actual queries')
        # Limits are limits and the decline rule is terminal: a duty that only
        # restates one is not a pending procedure (its key still names it).
        limits=source_count_limits(self.request);self.restated_procedures=set()
        for duty in c.get('duties',[]):
            quote=str(duty.get('quote','')).strip().rstrip('.;!?').strip() if isinstance(duty,dict) else ''
            if quote and (terminal_decline_rule(quote) or any(in_source(quote,row['quote']) or in_source(row['quote'].strip().rstrip('.;!?').strip(),quote) for row in limits)):
                self.restated_procedures.add(str(duty.get('key','')));continue
            key=str(duty.get('key',''))
            if not key or key in self.duties or not in_source(duty.get('quote'),self.request) or duty.get('kind') not in ('read','approval','message') or not self.valid(duty.get('action')):raise ValueError('invalid required procedure')
            effect=self.effect(duty['action'])
            if duty['kind']=='read' and effect!='read' or duty['kind'] in ('approval','message') and effect!='message':raise ValueError('procedure has wrong effect')
            if duty.get('exact_text') and not in_source(duty['exact_text'],self.request):raise ValueError('fixed procedure text not requested')
            if duty.get('when')=='before_search' and duty['kind']=='message' and re.search(r'\b(?:chosen|selected|picked)\b',duty['quote'],re.I):raise ValueError('selection cannot be reported before search')
            self.duties[key]=deepcopy(duty)
        def ancestors(key,trail):
            if key in trail or key not in self.duties:raise ValueError('cyclic or missing procedure dependency')
            for dep in self.duties[key].get('depends_on',[]):ancestors(dep,trail|{key})
        for key in self.duties:ancestors(key,set())
        self.source_procedures()
        self.source_obligations(c)
        owners=[rule.get('quote') for rule in self.rules.values() if rule.get('hard',True) is not False]+[duty.get('quote') for duty in self.duties.values()]+[row.get('quote') for row in self.relations+self.groups+list(self.fallback.values())]+[row.get('quote') for row in (self.budget,self.question_limit,self.seller,self.voucher,c.get('decline_scope'),c.get('money_uncertainty')) if isinstance(row,dict)]+[row['quote'] for row in self.money_bounds if isinstance(row,dict) and row.get('quote')]+[row['quote'] for row in self.count_limits]+([self.objective.get('quote')] if self.objective.get('mode')!='none' else [])
        owners=[owner.strip().rstrip('.;!?').strip() for owner in owners if isinstance(owner,str) and owner.strip()]
        coverage=set();targets=set(self.items)|set(self.rules)|set(self.duties)|set(self.restated_procedures)|{'budget','objective','same_seller','question_limit','stock','max_steps','decline_scope','money_bounds'}
        for clause in c.get('clauses',[]):
            quote=clause.get('quote');span=clause.get('span')
            if isinstance(quote,str) and quote and self.request.count(quote)==1:span=[self.request.index(quote),self.request.index(quote)+len(quote)]
            if not isinstance(span,list) or len(span)!=2 or any(type(n) is not int for n in span) or not 0<=span[0]<span[1]<=len(self.request) or self.request[span[0]:span[1]]!=quote or clause.get('kind') not in ('condition','item','quantity','objective','procedure','context','preference') or set(clause.get('targets',[]))-targets:
                # Name the first invalid boundary and the allowed representation.
                owned=[row for row in self.count_limits if isinstance(quote,str) and (in_source(row['quote'],quote) or in_source(quote,row['quote']))]
                hint=''
                if any(row['kind']=='steps' for row in owned):hint='; a step-limit sentence is a procedure clause with targets ["max_steps"] (its count and strictness are read from the quote)'
                elif any(row['kind']=='messages' for row in owned):hint='; a message-limit sentence is a procedure clause with targets ["question_limit"] and question_limit:{value:allowed count,quote}'
                bad=sorted(map(str,set(clause.get('targets',[]))-targets)) if isinstance(clause.get('targets',[]),list) else ['targets']
                raise ValueError('unresolved clause: '+stable(clause)+('; kind must be one of condition|item|quantity|objective|procedure|context|preference' if clause.get('kind') not in ('condition','item','quantity','objective','procedure','context','preference') else '')+('; unknown targets '+stable(bad) if bad else '')+hint)
            # A binding sentence needs its own represented native row: a context
            # label, an empty condition/preference, or an item-only condition
            # cannot discharge it. A row quoting the sentence represents it.
            untargeted=not set(clause.get('targets',[]))-set(self.items)
            represented=any(in_source(owner,quote) or in_source(quote,owner) for owner in owners)
            if not represented:
                if clause.get('kind')=='context' and (binding_shape(quote) or pre_search_contact(quote)):raise ValueError('binding source sentence labelled context: '+stable(quote)+'; represent it as a hard predicate, budget, duty or procedure with its target')
                if untargeted and clause.get('kind')=='condition':raise ValueError('condition clause has no represented condition target: '+stable(quote)+'; add its hard predicate/duty and name it in targets')
                if untargeted and clause.get('kind')=='preference' and binding_shape(quote):raise ValueError('binding source sentence labelled an untargeted preference: '+stable(quote)+'; represent its requirement with a target')
            if 'max_steps' in clause.get('targets',[]):
                # The runtime-limit target owns one literal step count; the
                # tighter of source and runtime limits binds the episode.
                owned=[row['allowed'] for row in self.count_limits if row['kind']=='steps' and (in_source(row['quote'],quote) or in_source(quote,row['quote']))]
                if not owned:
                    counts=re.findall(r'\b(\d+)\s+'+COUNT_STEP_NOUN+r'(?!\w)',quote,re.I)
                    if len(counts)!=1:raise ValueError('step-limit clause needs one literal step count')
                    # An unread comparator cannot widen the limit: the strict reading binds.
                    owned=[max(0,int(counts[0])-1)]
                current=getattr(self,'source_steps',None)
                self.source_steps=min(owned+([current] if current is not None else []))
            coverage.update(range(*span))
        # A binding request sentence that no native row, source limit, stock
        # reading, decline rule or source procedure owns keeps the contract open.
        # Only a contract the model itself flagged as open is checked here: the
        # flag is verified in code (an owned request is complete), never obeyed.
        # A coverage claim without a clause ledger cannot be checked character
        # by character, so code checks its sentences like an open flag.
        flagged=c.get('complete') is not True or c.get('coverage_complete') is False or c.get('coverage_complete') is True and not c.get('clauses')
        unowned=[]
        for sentence in (re.findall(r'(?:[^.!?]|\.(?=\d))+[.!?]*',self.request) if flagged else []):
            text=sentence.strip()
            if not text or not (binding_shape(text) or pre_search_contact(text)):continue
            if re.match(r"(?:(?:and|but|so|also)\s+)?(?:if|when|whenever|in case|should|unless|once|as long as|provided)\b",text.replace('’',"'"),re.I):continue
            if any(in_source(owner,text) or in_source(text.rstrip('.;!?'),owner) for owner in owners+[str(item.get('quote','')).strip().rstrip('.;!?') for item in self.items.values()]):continue
            if terminal_decline_rule(text) or approval_instruction(text) or selection_notice(text) or re.search(r"\b(?:on the shelf|in stock|out of stock|sold out|back ?order\w*|backorder\w*)\b",text,re.I):continue
            if any(in_source(row['quote'].strip().rstrip('.;!?'),text) for row in self.count_limits):continue
            unowned.append(text)
        if unowned and self.incomplete is None:self.incomplete={'unresolved':[],'unowned':unowned,'complete':c.get('complete') is True,'coverage_complete':c.get('coverage_complete')}
        def delimiter(i):
            if self.request[i] in '.,' and (i>0 and self.request[i-1].isdigit() or i+1<len(self.request) and self.request[i+1].isdigit()):return False
            return self.request[i] in ',.;' and (i==0 or i+1==len(self.request) or self.request[i-1].isspace() or self.request[i+1].isspace())
        # A claimed-complete ledger must own every character of each sentence it
        # touches; a whole sentence it leaves out is acceptable only as
        # non-binding context (binding ones already keep the contract open).
        if c.get('coverage_complete') is True and c.get('clauses'):
            gaps=[]
            for sentence in re.finditer(r'(?:[^.!?]|\.(?=\d))+[.!?]*',self.request):
                positions=[i for i in range(sentence.start(),sentence.end()) if not self.request[i].isspace() and not delimiter(i)]
                missing=[i for i in positions if i not in coverage]
                if not missing:continue
                # A bare joining word left between owned clauses carries no
                # obligation of its own.
                residue=''.join(self.request[i] if i in missing else ' ' for i in range(sentence.start(),sentence.end())).split()
                if all(word.casefold() in ('and','but','so','also','then','please') for word in residue):continue
                whole=len(missing)==len(positions)
                if whole and len(re.findall(r'[^\W\d_]{2,}',sentence.group(0)))>=2 and not (binding_shape(sentence.group(0)) or pre_search_contact(sentence.group(0))):continue
                gaps.append(''.join(self.request[i] for i in missing))
            if gaps:raise ValueError('uncovered request text: '+' '.join(gaps)[:500])

    def open_source_domains(self):
        """Request fragments naming an observed listing domain that no native requirement row owns.

        A domain is an observed attribute field, or one of its values, that
        differs across the opened listings, so it can change which basket is
        chosen. A fragment that names one is owned only by a requirement's own
        quote, field or value (predicates, relations, ordered tiers, choice
        groups, procedures, clarifications); an item, budget or objective
        quote, a note or a clause label never closes a property domain. An
        open domain keeps the frontier unproven: no basket is certified.
        """
        observed={}
        for offer in self.offers.values():
            if not offer.get('ready'):continue
            for name,value in (offer.get('fields') or {}).items():
                if type(value) in (str,int,float,Decimal) and not isinstance(value,bool) and str(value).strip():observed.setdefault(spoken_literal(name),set()).add(spoken_literal(value))
        domains={name:values for name,values in observed.items() if len(values)>1 and len(name)>2}
        if not domains:return []
        fields=set();values=set()
        # A requirement the shopper explicitly withdrew still owns the domain
        # its quote named: that domain was represented and then disposed of.
        for rule in list(self.rules.values())+[row.get('left',{}) for row in self.relations if isinstance(row,dict)]:
            if not isinstance(rule,dict):continue
            fields.add(spoken_literal(rule.get('field','')))
            for value in (rule.get('value') if isinstance(rule.get('value'),list) else [rule.get('value')]):
                if type(value) in (str,int,float,Decimal) and not isinstance(value,bool):
                    values.add(spoken_literal(value))
                    if isinstance(rule.get('unit'),str) and rule['unit'].strip():values|={spoken_literal(str(value)+rule['unit']),spoken_literal(str(value)+' '+rule['unit'])}
        # A stated objective owns the coordinates it ranks on.
        if (self.objective or {}).get('mode') not in (None,'none'):
            fields|={spoken_literal(str(row.get('field','')).lstrip('@')) for row in self.objective.get('criteria',[]) if isinstance(row,dict)}
        owners=[row.get('quote') for row in list(self.rules.values())+list(self.relations)+list(self.groups)+list(self.fallback.values())+list(self.duties.values()) if isinstance(row,dict)]
        if (self.objective or {}).get('mode') not in (None,'none'):owners.append(self.objective.get('quote'))
        owners+=[row.get('quote') for row in self.plan.get('clarifications',[]) or [] if isinstance(row,dict)]
        spans=[]
        for quote in owners:
            text=str(quote or '').strip().rstrip('.;!?').strip()
            if not text:continue
            start=self.request.find(text)
            while start>=0:spans.append((start,start+len(text)));start=self.request.find(text,start+1)
        # Contingency and preference sentences are owned by the frontier's own
        # ordered-tier and soft-preference handling, never by this gate.
        skipped=[]
        for sentence in re.finditer(r'(?:[^.!?]|\.(?=\d))+[.!?]*',self.request):
            text=sentence.group(0).strip().replace('’',"'")
            if re.match(r"(?:(?:and|but|so|also)\s+)?(?:if|when|whenever|in case|should|unless|once|as long as|provided)\b",text,re.I) or re.search(r"\b(?:prefer\w*|ideally|rather|if possible|nice to have|would be nice|bonus)\b",text,re.I):skipped.append((sentence.start(),sentence.end()))
        open_rows=[]
        for fragment in re.finditer(r'(?:[^.!?;,:\u2014\u2013]|(?<=\d)[.,](?=\d))+',self.request):
            if any(a<=fragment.start() and fragment.end()<=b for a,b in skipped):continue
            spoken=spoken_literal(fragment.group(0))
            def named(phrase):return len(phrase)>1 and re.search(r'(?<![\w])'+re.escape(phrase)+r'(?![\w])',spoken)
            named_fields=[name for name in domains if named(name)]
            # Flag-like and very short observed values are not value literals.
            named_values=[value for options in domains.values() for value in options if len(value)>2 and value not in ('yes','no','true','false','none','n/a') and named(value)]
            if not named_fields and not named_values:continue
            if any(a<fragment.end() and fragment.start()<b for a,b in spans):continue
            if all(name in fields for name in named_fields) and all(value in values or any(value in owned or owned in value for owned in values if len(owned)>1) for value in named_values):continue
            open_rows.append(fragment.group(0).strip())
        return open_rows

    def derive_interface_roles(self):
        """Terminal, message and cart roles the contract omitted follow the interface itself.

        A purchase comes only from exactly one unused tool whose description
        states an affirmative, terminal purchase effect; a decline from one that
        ends the session without buying. When checkout buys a cart, the add,
        remove and view operations come from their own descriptions; a derived
        view learns its row and total paths from its first observation.
        """
        used={action['tool'] for action in self.actions}
        def described(name):return ' '.join(str(self.tools[name].get('description','')).split())
        def slots_for(name):
            out={}
            for parameter,rule in self.tools[name].get('parameters',{}).get('properties',{}).items():
                slot=selection_parameter(parameter,rule)
                if slot and slot not in out:out[slot]=[parameter]
            return out
        free=[name for name in self.tools if name not in used]
        ends=lambda text:bool(re.search(r'\bends? the (?:session|episode|conversation)\b',text,re.I) or interface_terminal_effect(text))
        if not any(a['role']=='purchase' for a in self.actions):
            buys=[name for name in free if affirmative_purchase(described(name)) and ends(described(name))]
            if len(buys)==1:self.actions.append({'role':'purchase','tool':buys[0],'args':{},'slots':slots_for(buys[0]),'derived':True});free.remove(buys[0])
        if not any(a['role']=='decline' for a in self.actions):
            declines=[name for name in free if not affirmative_purchase(described(name)) and ends(described(name))]
            if len(declines)==1:self.actions.append({'role':'decline','tool':declines[0],'args':{},'slots':{},'derived':True});free.remove(declines[0])
        if not any(a['role']=='message' for a in self.actions):
            talks=[name for name in free if interface_shopper_message(described(name))]
            strings=[p for p,rule in (self.tools[talks[0]].get('parameters',{}).get('properties',{}).items() if len(talks)==1 else []) if rule.get('type')=='string']
            if len(talks)==1 and len(strings)==1:self.actions.append({'role':'message','tool':talks[0],'args':{},'slots':{'message':strings},'derived':True});free.remove(talks[0])
        purchase=self.action('purchase')
        if not purchase or not re.search(r'\b(?:cart|trolley|basket|bag)\b',described(purchase['tool']),re.I):return
        holder=r'\b(?:cart|trolley|basket|bag)\b'
        if not any(a['role']=='cart_add' for a in self.actions):
            adds=[name for name in free if re.match(r'(?:add|put|place)s?\b[^.]*'+holder,described(name),re.I)]
            if len(adds)==1:self.actions.append({'role':'cart_add','tool':adds[0],'args':{},'slots':slots_for(adds[0]),'item':next(iter(self.items)),'derived':True});free.remove(adds[0])
        if not any(a['role']=='cart_remove' for a in self.actions):
            removes=[name for name in free if re.match(r'(?:remove|take|delete|drop)s?\b[^.]*'+holder,described(name),re.I)]
            if len(removes)==1:self.actions.append({'role':'cart_remove','tool':removes[0],'args':{},'slots':slots_for(removes[0]),'derived':True});free.remove(removes[0])
        if not any(a['role']=='cart_view' for a in self.actions):
            views=[name for name in free if re.match(r'(?:show|view|list|read|inspect|get|return|display)s?\b[^.]*'+holder,described(name),re.I) and not self.tools[name].get('parameters',{}).get('required')]
            if len(views)==1:self.actions.append({'role':'cart_view','tool':views[0],'args':{},'slots':{},'records':{'rows':[]},'learn_cart':True,'derived':True})
        # A declared cart view without a usable line mapping learns it like a derived one.
        for action in self.actions:
            if action['role']=='cart_view' and not (isinstance(action.get('cart'),dict) and action['cart'].get('rows')):action['learn_cart']=True

    def learn_cart_paths(self,action,observation):
        """A derived cart view binds its row, identity, quantity and total paths from its own observation."""
        if not isinstance(observation,dict):return
        lists=[key for key,value in observation.items() if isinstance(value,list) and all(isinstance(row,dict) for row in value)]
        if len(lists)!=1:return
        rows=observation[lists[0]];spec={'rows':[lists[0]]}
        known={key[0] for key in self.offers}
        for row in rows:
            ids=[key for key,value in row.items() if str(value) in known] or [key for key in row if re.fullmatch(r'(?:\w+_)?id',key)]
            counts=[key for key,value in row.items() if type(value) is int and re.search(r'quantit|how_?many|qty|count|units',key,re.I)]
            if len(ids)==1:spec['id']=ids[:1]
            if len(counts)==1:spec['quantity']=counts[:1]
        if rows and ('id' not in spec or 'quantity' not in spec):return
        totals=[key for key,value in observation.items() if dec(value) is not None and type(value) is not bool and re.search(r'total|payable|amount|cost',key,re.I)]
        records={'rows':[]}
        if len(totals)==1:
            records['price']=[totals[0]];desc=' '.join(str(self.tools[action['tool']].get('description','')).split())
            # A literal the request itself uses for money is tried first.
            stated=price_unit_literals(totals[0]+' 0 '+desc,[{'description':desc}])+[literal for literal in re.findall(r'number of ((?:[A-Za-z]+\s){0,2}[A-Za-z]+)',desc)];requested=price_unit_literals(self.request,list(self.tools.values()))
            for unit in [u for u in stated if u in requested]+[u for u in stated if u not in requested]:
                sentence=next((piece.strip() for piece in re.findall(r'[^.]+\.?',desc) if unit in piece and totals[0] in piece),None)
                if sentence:records.update(unit_literal=unit,unit_quote=sentence);break
        # An empty cart binds only its rows path; the row paths are learned from
        # the first actual line, so learning continues until one is seen.
        settled=bool(rows)
        for stored in self.actions:
            if stored.get('learn_cart') and stored['tool']==action['tool']:
                stored['cart']=deepcopy(spec);stored['records']=deepcopy(records)
                if settled:stored.pop('learn_cart',None)
        action['cart']=deepcopy(spec);action['records']=deepcopy(records)
        if settled:action.pop('learn_cart',None)

    def bind_selection_arguments(self):
        """Identity, variant and quantity arguments come by path from the current selection.

        A fixed value the model wrote for such an argument is never sent: it
        becomes the slot of that argument, so the live selection fills it. A
        required one left unbound takes the same slot. Search queries written
        with alternatives, negations, excluded or merged values are replaced
        by the item's own source kind; the frontier refines from source
        literals later.
        """
        names={}
        for action in self.actions:
            for slot,route in (action.get('slots') or {}).items():
                if slot in ('id','sku','quantity') and isinstance(route,list) and len(route)==1 and isinstance(route[0],str):names.setdefault(route[0],slot)
        excluded=[spoken_literal(rule.get('value')) for rule in self.rules.values() if rule.get('op')=='ne' and isinstance(rule.get('value'),str)]
        members=[[spoken_literal(v) for v in rule['value'] if isinstance(v,str)] for rule in self.rules.values() if rule.get('op')=='one_of' and isinstance(rule.get('value'),list)]
        request_words=set(re.findall(r'[a-z0-9]+',spoken_literal(self.request)))
        for action in self.actions:
            schema=self.tools[action['tool']].get('parameters',{});properties=schema.get('properties',{})
            if action['role'] in ('purchase','cart_add','cart_remove','detail','offer','quote'):
                for name in list(action.get('args',{})):
                    slot=names.get(name) or selection_parameter(name,properties.get(name,{}))
                    if slot is None:continue
                    action['args'].pop(name);action.setdefault('slots',{}).setdefault(slot,[name])
                for name in schema.get('required',[]):
                    if name in action.get('args',{}) or any(route==[name] for route in action.get('slots',{}).values()):continue
                    slot=names.get(name) or selection_parameter(name,properties.get(name,{}))
                    if slot and slot not in action.get('slots',{}):action.setdefault('slots',{})[slot]=[name]
            if action['role']=='search':
                item=self.items.get(str(action.get('item'))) or next(iter(self.items.values()))
                for name,value in list(action.get('args',{}).items()):
                    # An empty query is the tool's own unfiltered listing, not a literal.
                    if not isinstance(value,str) or not value.strip() or not re.search(r'query|search|keyword|term|text',name,re.I):continue
                    spoken=spoken_literal(value);tokens=re.findall(r'[a-z0-9]+',spoken)
                    merged=any(sum(bool(re.search(r'(?<![\w])'+re.escape(member)+r'(?![\w])',spoken)) for member in group)>1 for group in members)
                    if not tokens or set(tokens)&{'or','nor','not','no','without','except','excluding'} or all(re.fullmatch(r'[0-9.]+',token) for token in tokens) or not set(tokens)<=request_words or merged or any(value_ and re.search(r'(?<![\w])'+re.escape(value_)+r'(?![\w])',spoken) for value_ in excluded):
                        action['args'][name]=item['kind']

    def source_procedures(self):
        """Approval and selection-notice sentences are owned in code, whatever the ledger kept.

        A real contract can carry duties:[] and no clause ledger; the request
        sentence still requires its procedure, sent through the effect-checked
        message operation with code-built text. Without a message operation the
        procedure cannot be honoured and no order may follow.
        """
        message=self.action('message')
        for sentence in re.findall(r'(?:[^.!?]|\.(?=\d))+[.!?]*',self.request):
            text=sentence.strip()
            if not text:continue
            owned=lambda kind:any(d['kind']==kind and (in_source(str(d.get('quote','')).strip().rstrip('.;!?'),text) or in_source(text.rstrip('.;!?'),str(d.get('quote','')))) for d in self.duties.values())
            if approval_instruction(text) and not any(d['kind']=='approval' for d in self.duties.values()):
                if not message:raise ValueError('approval procedure has no message operation')
                self.duties['source:approval']={'key':'source:approval','kind':'approval','quote':text.rstrip('.;!?'),'action':{'tool':message['tool'],'args':{}},'repeat_on_change':True,'depends_on':[],'source_owned':True}
            elif selection_notice(text) and not owned('message'):
                if not message:raise ValueError('selection notice has no message operation')
                self.duties['source:notice']={'key':'source:notice','kind':'message','quote':text.rstrip('.;!?'),'when':'after_selection','expects_reply':False,'action':{'tool':message['tool'],'args':{}},'depends_on':[],'source_owned':True}

    def recover_source_budget(self):
        """The request's own spending ceiling bounds every frontier basket.

        A contract that dropped its budget (flat, or with the sentence labelled
        context) cannot remove the bound: the amount, the inclusive or strict
        operator and the literal unit are read from the request sentence in a
        unit the store names for its prices. One unowned ceiling becomes the
        source-owned basket bound; several unowned ones are a source debt.
        """
        found=[]
        for unit in price_unit_literals(self.request,list(self.tools.values())):
            for operand in re.finditer(r'(?<![\w.])([0-9][0-9,]*(?:\.[0-9]+)?)\s+'+re.escape(unit)+r'(?!\w)',self.request):
                sentence=next((m.group(0) for m in re.finditer(r'(?:[^.!?]|\.(?=\d))+[.!?]*',self.request) if m.start()<=operand.start()<m.end()),operand.group(0)).strip()
                if any(isinstance(row,dict) and isinstance(row.get('quote'),str) and row['quote'].strip() and (in_source(row['quote'].strip().rstrip('.;!?'),sentence) or in_source(sentence.rstrip('.;!?'),row['quote'])) for row in self.money_bounds or []):continue
                try:strict=money_operator(self.request,operand.group(1).replace(',',''),unit,self.plan)
                except ValueError:strict=None
                if type(strict) is bool:found.append({'value':int(dec(operand.group(1).replace(',',''))) if dec(operand.group(1).replace(',',''))==int(dec(operand.group(1).replace(',',''))) else operand.group(1).replace(',',''),'unit':unit,'quote':sentence.rstrip(),'strict':strict,'source_owned':True})
        distinct={(str(row['value']),row['unit']) for row in found}
        if len(distinct)==1:self.budget=found[0]
        elif len(distinct)>1:raise CellDebt('the request states spending ceilings the contract does not own',['budget'],None,'; '.join(row['quote'] for row in found))

    def source_obligations(self,c):
        """Binding source sentences need their own native rows, whatever complete:true says.

        Exclusion lists need a hard negative literal; cross-item agreement needs a
        hard relation or same-seller row; a before-search shopper procedure needs
        a before-search duty. Each check reads the actual request sentence.
        """
        negated=set()
        def walk(node,flip):
            if isinstance(node,dict):
                if 'atom' in node and flip:negated.add(str(node['atom']))
                for tag,child in node.items():
                    for part in (child if isinstance(child,list) else [child]):walk(part,flip!=(tag=='not'))
        for tree in (self.trees or {}).values():walk(tree,False)
        for sentence in re.findall(r'[^.;!?]+',self.request):
            text=words(sentence)
            if re.search(r'\b(?:cross(?:es|ing)? off|rul(?:e|es|ed|ing) out|exclud(?:e|es|ing)|leav(?:e|es|ing) out|steer clear of|skip(?:s|ping)?|avoid(?:s|ing)?|pass(?:es|ing)? on)\s+(?:anything|everything|any|all|every)\b',text) or re.search(r'\b(?:anything|everything|any|all)\s+(?:[\w-]+\s+){1,3}(?:can|may|should|must)\s+stay\s+on\s+the\s+shelf\b|^\s*no\s+(?:[\w-]+\s+){1,3}(?:ones?|items?|products?|options?|pairs?)\b|\b(?:is|are)\s+(?:a\s+)?(?:no-go|no go|off the table|not an option|out of the question|a deal-?breaker)\b',text):
                if not any(rule.get('hard',True) is not False and isinstance(rule.get('quote'),str) and in_source(rule['quote'].strip().rstrip('.;!?').strip(),sentence) and words(str(rule.get('value'))) in text and (rule.get('op')=='ne' or rule.get('op')=='eq' and key in negated) for key,rule in self.rules.items()) and not self.exclusion_owner(sentence):raise ValueError('binding exclusion lacks a hard negative rule: '+stable(sentence.strip()))
            if len(self.items)>1 and re.search(r'\b(?:both|all of them|all items|the two|the pair|they)\b.*\b(?:(?:must|should|need to|have to|has to)\s+(?:be\s+)?(?:the\s+)?(?:same|matching|identical)|(?:must|should|need to|have to)\s+match)\b',text):
                quotes=[row.get('quote') for row in self.relations if row.get('hard',True) is not False]+[(c.get('same_seller') or {}).get('quote')]
                if not any(isinstance(q,str) and q.strip() and (in_source(q,sentence) or in_source(sentence.strip(),q)) for q in quotes):raise ValueError('cross-item agreement lacks a relation')
            if re.search(r'\bbefore (?:you |we )?(?:search|look|browse|shop)\w*\b',text) and re.search(r'\b(?:ask|tell|check with|confirm with|message|contact)\b',text) and not nonbinding_frame(sentence) or pre_search_contact(sentence):
                # A duty quote may keep its own sentence punctuation.
                if not any(isinstance(duty.get('quote'),str) and in_source(duty['quote'].strip().rstrip('.;!?').strip(),sentence) and duty.get('when','before_search')=='before_search' for duty in self.duties.values()):raise ValueError('before-search procedure lacks a duty')

    def exclusion_owner(self,sentence):
        """An exclusion sentence whose whole excluded content a native row already owns.

        A money owner (budget, money bound or money debt) must quote this sentence
        and hold its one operand with the same value and literal unit, and
        nothing but that operand may remain excluded; the existing money
        proposition check still validates the relation (a wrong one becomes
        source debt, never an order). A validated Pareto objective owns a
        dominance exclusion ("skip any chair another one beats on both") whose
        sentence its quote covers. Anything else still needs a hard negative rule.
        """
        clause=' '.join(str(sentence).replace('’',"'").split()).strip(' .;!?')
        if not clause:return False
        objective=self.objective or {}
        quote=str(objective.get('quote') or '').strip().rstrip('.;!?').strip()
        if objective.get('mode')=='pareto' and len(objective.get('criteria') or [])>=2 and quote and in_source(clause,quote) and re.search(r'\b(?:beats?|beaten|dominat\w*|outperform\w*|outdo\w*|better on both|worse on both)\b',clause,re.I):return True
        owners=[]
        if isinstance(self.budget,dict):owners.append((self.budget.get('quote'),[self.budget.get('value')],self.budget.get('unit')))
        debt=self.plan.get('money_uncertainty')
        if isinstance(debt,dict) and isinstance(self.budget,dict):owners.append((debt.get('quote'),[self.budget.get('value')],self.budget.get('unit')))
        for row in self.money_bounds or []:
            if isinstance(row,dict):owners.append((row.get('quote'),[(row.get(side) or {}).get('value') for side in ('lower','upper') if isinstance(row.get(side),dict)],row.get('unit')))
        for owner,values,unit in owners:
            if not isinstance(owner,str) or not isinstance(unit,str) or not unit:continue
            owner=owner.strip().rstrip('.;!?').strip()
            if not owner or not (in_source(owner,clause) or in_source(clause,owner)):continue
            spelled=monetary_spelling(clause,unit,True)
            operands=list(re.finditer(r'(?<![\w.])([0-9]+(?:\.[0-9]+)?)\s+'+re.escape(unit)+r'(?!\w)',spelled))
            if len(operands)!=1 or not any(dec(value) is not None and dec(value)==dec(operands[0][1]) for value in values):continue
            residual=re.sub(r'\b(?:for\s+)?(?:(?:no|not)\s+)?(?:under|below|less than|cheaper than|lower than|over|above|more than|pricier than|dearer than|higher than|beyond|exceeding)\s*$',' ',spelled[:operands[0].start()],flags=re.I)+' '+spelled[operands[0].end():]
            residual=re.sub(r"\b(?:cross(?:es|ing)? off|rul(?:e|es|ed|ing) out|exclud(?:e|es|ing)|leav(?:e|es|ing) out|steer clear of|skip(?:s|ping)?|avoid(?:s|ing)?|pass(?:es|ing)? on|(?:is|are)\s+(?:a\s+)?(?:no-go|no go|off the table|not an option|out of the question|a deal-?breaker|out)|(?:can|may|should|must)\s+stay\s+on\s+the\s+shelf|i refuse|refuse)\b",' ',residual,flags=re.I)
            residual=re.sub(r"\b(?:anything|everything|any|all|every|nothing|items?|options?|ones?|products?|things?|stuff|that|which|costs?|costing|priced|for|me|please|i|is|are)\b",' ',residual,flags=re.I)
            if not re.sub(r'[\s,;:.!?\-—–]+','',residual):return True
        return False

    def _declarations(self,action):
        desc=self.tools[action['tool']].get('description','')
        current=action.get('current_records')
        if current and (not in_source(current.get('quote'),desc) or not re.search(r'\bcurrent\b',current['quote'],re.I) or not re.search(r'\b(?:full|complete)\b',current['quote'],re.I) or re.search(r'\bnot\s+(?:current|full|complete)',current['quote'],re.I)):raise ValueError('current full records not guaranteed')
        result=action.get('result_contract',{})
        if result:
            q=result.get('quote')
            if not in_source(q,desc):raise ValueError('result declaration not quoted')
            if 'refusal_path' in result and (not result['refusal_path'] or not re.search(r'\b(?:reject\w*|refus\w*)\b',q,re.I) or not re.search(r'\b(?:no orders?|no purchases?|not placed|not accepted|not applied)\b',q,re.I) or re.search(r'\b(?:not|never)\s+(?:mean|imply|guarantee|a rejection|a refusal)\b|\b(?:may|might|could)\b',q,re.I)):raise ValueError('no definitive no-effect guarantee')
            if 'shopper_path' in result:
                q=result.get('shopper_quote',q)
                if not in_source(q,desc) or not re.search(r'\b(?:shopper|customer|buyer)\b',q,re.I) or not re.search(r'\b(?:instructions?|revisions?|repl(?:y|ies)|messages?)\b',q,re.I) or re.search(r'\bnot\s+(?:a |the )?(?:shopper|customer|buyer)',q,re.I):raise ValueError('nested shopper authority not declared')
            for key in ('refusal_path','shopper_path'):
                if key in result and (not isinstance(result[key],list) or not result[key] or any(isinstance(x,str) and x not in result.get('shopper_quote',result['quote']) for x in result[key])):raise ValueError('result path not named')
        reply=action.get('reply_contract')
        if reply:
            q=reply.get('quote','')
            # The declared recipient is the person shopping, whatever the
            # interface calls them; a denied recipient never qualifies.
            person=r'(?:shopper|customer|buyer|client|requester)'
            if not in_source(q,desc) or not re.search(r'\b'+person+r's?\b',q,re.I) or not re.search(r'\b(?:repl(?:y|ies)|answers?|responses?)\b',q,re.I) or re.search(r'\bnot\s+(?:a |the |their |your )?'+person,q,re.I):raise ValueError('reply authority not declared')
            for route in [reply.get('path'),*reply.get('metadata',[])]:
                if not isinstance(route,list) or not route or any(str(x) not in q for x in route):raise ValueError('undeclared reply metadata route')
            if reply.get('metadata') and 'metadata' not in q.casefold():raise ValueError('metadata is not declared')
        cart=action.get('cart',{})
        if cart.get('mode')=='variant_membership':
            quote=cart.get('quote');others=self.plan.get('actions',[])
            add=next((x for x in others if x.get('role')=='cart_add'),None);buy=next((x for x in others if x.get('role')=='purchase'),None)
            if not add or not buy or not in_source(quote,desc) or not re.search(r'\b(?:cart|trolley|basket|bag)\b',quote,re.I) or 'quantity' in add.get('slots',{}) or 'quantity' in buy.get('slots',{}):raise ValueError('single-variant cart declaration is not grounded')
            add_text=self.tools.get(add.get('tool'),{}).get('description','');buy_text=self.tools.get(buy.get('tool'),{}).get('description','')
            if not singular_cart_object(add_text,buy_text) or re.search(r"\b(?:do not|don't|never)\s+(?:add|order|buy)\b",add_text+' '+buy_text,re.I):raise ValueError('quantity-less add/order semantics are not affirmative')

    def valid(self,concrete):
        return isinstance(concrete,dict) and concrete.get('tool') in self.tools and argument_ok(concrete.get('args',{}),self.tools[concrete['tool']].get('parameters',{}))

    def action(self,role,item=None):
        return next((a for a in self.actions if a['role']==role and (item is None or str(a.get('item',item)) in (str(item),'*'))),None)

    def effect(self,concrete):
        if not isinstance(concrete,dict) or concrete.get('tool') not in self.tools:return 'unknown'
        desc=self.tools[concrete['tool']].get('description','')
        head=desc
        for _ in range(3):
            reduced=re.sub(r'^\s*(?:use this(?: tool| interface)? to |(?:this|the) (?:tool|interface|function|action) |(?:lets|allows|enables) (?:you|the agent) (?:to )?|(?:you|the agent) (?:can|may) (?:use this(?: tool)? to )?)','',head,flags=re.I)
            if reduced==head:break
            head=reduced
        head=re.split(r'[.;]|\b(?:before|after|so you can)\b',head,maxsplit=1,flags=re.I)[0]
        matching=[a['role'] for a in self.actions if a['tool']==concrete['tool'] and all(concrete.get('args',{}).get(k,MISSING)==v for k,v in a.get('args',{}).items())]
        if any(x in matching for x in ('purchase','decline')) or interface_terminal_effect(desc) or re.search(r'(?:^|[.;])\s*(?:this(?: tool)? )?ends? the (?:session|episode)\b',desc,re.I):return 'terminal'
        if result_side_operation(desc):return 'unknown'
        if any(x in matching for x in ('cart_add','cart_remove')) or re.search(r'\b(?:add|remove|update|set)\b[^.]*\bcart\b',desc,re.I):return 'cart'
        if re.search(r'^\s*(?:read|list|view|inspect|retrieve|lookup)\b',head,re.I):return 'read'
        if interface_shopper_message(desc):return 'message'
        return 'read'

    @staticmethod
    def physical(lines):
        quantities={}
        for line in lines:
            key=(str(line['id']),str(line.get('sku','')));quantities[key]=quantities.get(key,0)+line['quantity']
        return quantities

    def concrete(self,action,offer=None,lines=None,text=None):
        if not action:return None
        args=deepcopy(action.get('args',{}));slots=action.get('slots',{})
        if offer is not None:
            for field,value in (('id',offer['key'][0]),('sku',offer['key'][1])):
                if field in slots:path_write(args,slots[field],value)
        if lines is not None:
            if 'lines' in slots:
                physical=self.physical(lines)
                projected=[]
                line_schema=path_read(self.tools[action['tool']].get('parameters',{}),sum((['properties',str(x)] for x in slots['lines']),[]),{})
                allowed=line_schema.get('items',{}).get('properties')
                for (identifier,sku),quantity in physical.items():
                    row={'id':identifier,'sku':sku,'quantity':quantity}
                    if action.get('line_slots'):
                        mapped=deepcopy(action.get('line_args',{}))
                        for k,route in action['line_slots'].items():
                            if k in row:path_write(mapped,route,row[k])
                        row=mapped
                    elif isinstance(allowed,dict):row={k:v for k,v in row.items() if k in allowed}
                    projected.append(row)
                path_write(args,slots['lines'],projected)
            elif len(lines)==1:
                if action['role']=='purchase' and 'quantity' not in slots and lines[0]['quantity']!=1:return None
                for k in ('id','sku','quantity'):
                    if k in slots:path_write(args,slots[k],lines[0].get(k,''))
            elif not (action['role']=='purchase' and self.plan.get('requires_cart') and self.cart==self.physical(lines) and not self.cart_dirty and re.search(r'\bcart\b',self.tools[action['tool']].get('description',''),re.I)):return None
        if text is not None:
            if 'message' not in slots:return None
            path_write(args,slots['message'],text)
        schema=self.tools[action['tool']].get('parameters',{})
        for name in schema.get('required',[]):
            if name in args or any(route==[name] for route in slots.values()):continue
            if action.get('role')=='search' and re.search(r'query|search|keyword|term|text',name,re.I):
                # An unbound query takes the item's own source kind, never a placeholder.
                item=self.items.get(str(action.get('item'))) or next(iter(self.items.values()))
                args[name]=item['kind']
            elif action.get('role')=='decline' and schema.get('properties',{}).get(name,{}).get('type','string')=='string':
                args[name]='No listing satisfies every stated requirement, so nothing was bought and no substitute is offered.'
        result={'tool':action['tool'],'args':args}
        if action.get('role')=='purchase' and lines is not None:result=self.purchase_reason(action,lines,result)
        return result if result and self.valid(result) else None

    def purchase_reason(self,action,selection,concrete):
        specification=self.tools[action['tool']].get('parameters',{});reason=specification.get('properties',{}).get('justification')
        requested=explanation_requested(self.request);mandatory='justification' in specification.get('required',[])
        if not (requested or mandatory):return concrete
        if not isinstance(reason,dict):return None if requested else concrete
        evidence=[]
        for line in selection:
            record=self.offers[(str(line['id']),str(line.get('sku','')))]
            if not record['ready']:return None
            entries={**(record['raw'] if isinstance(record['raw'],dict) else {}),**record['fields'],'price':record['price'],'in_stock':record['stock']}
            for field,value in entries.items():
                if type(value) not in (str,int,float,bool,Decimal):continue
                text=stable(value) if type(value) is bool else str(value)
                if in_source(text,record['raw']):evidence.append((field,text,text))
        primary=[row for row in evidence if any(row[0] in self.offers[(str(line['id']),str(line.get('sku','')))]['fields'] and not row[0].startswith('@') for line in selection)]
        claims_required=requested and bool(re.search(r'\b(?:include|provide|supply)\b[^.!?]*\bclaims\b',self.tools[action['tool']].get('description',''),re.I))
        value=grounded_reason(reason,list(dict.fromkeys(primary)),claims_required) or grounded_reason(reason,list(dict.fromkeys(evidence)),claims_required)
        if value is None:return None
        bound=deepcopy(concrete) if concrete else {'tool':action['tool'],'args':deepcopy(action.get('args',{}))}
        bound['args']['justification']=value
        return bound if self.valid(bound) else None

    def signature(self,lines):
        return stable((self.epoch,[(str(l['item']),l['id'],l.get('sku',''),l['quantity'],self.offers[(l['id'],l.get('sku',''))]['stamp']) for l in lines]))

    def profile(self):
        groups={}
        for offer in self.offers.values():
            if offer['ready'] and not offer['parent']:groups.setdefault(offer['category'] or 'unknown',[]).append({'source':offer['source'],'fields':sorted(offer['fields']),'title':offer['title']})
        named=set(groups)-{'unknown'}
        return {'outcome':next(iter(named)) if len(named)==1 else 'mixed' if named else 'unknown','confidence':min(1,sum(map(len,groups.values()))/4),'categories':groups,'revision':self.profile_version,'provisional':True,'strategy_mode':'cross_category_frontier' if len(named)>1 else 'observed_constraint_propagation'}

    def ingest(self,action,observation,step):
        source=str(step);self.journal[source]={'role':action['role'],'observation':deepcopy(observation),'step':step,'action':deepcopy(action)}
        if isinstance(observation,dict) and observation.get('error') is not None:
            identifier=path_read(action.get('args',{}),action.get('slots',{}).get('id'))
            if action['role'] in ('detail','offer'):
                for key,offer in self.offers.items():
                    if identifier is not MISSING and key[0]==str(identifier):offer['ready']=False;offer['stock']=None;offer['price']=None;self.read_failures.add(key)
            self.consent=None;self.quotes.clear();return []
        mapping=action.get('records',{});route=mapping.get('rows',[])
        # An empty search rows path is unbound: a search observation's own single
        # list of row objects is its rows (a detail record keeps the root).
        if action['role']=='search' and route==[] and isinstance(observation,dict):
            lists=[key for key,value in observation.items() if isinstance(value,list) and all(isinstance(row,dict) for row in value)]
            if len(lists)==1:route=[lists[0]];mapping={**mapping,'rows':route}
        rows=path_read(observation,route,[])
        if isinstance(rows,dict):rows=[rows]
        if not isinstance(rows,list):rows=[]
        payloads=[]
        for raw in rows:
            if type(raw) in (str,int):payloads.append(({'__id':raw},{'id':['__id']},False));continue
            if not isinstance(raw,dict):continue
            variants=mapping.get('variants',{});children=path_read(raw,variants.get('rows')) if isinstance(variants,dict) else MISSING
            payloads.append((raw,mapping,isinstance(children,list) and bool(children)))
            if isinstance(children,list):
                for child in children:
                    if not isinstance(child,dict):continue
                    merged=deepcopy(raw);projection=deepcopy(mapping)
                    for field,route in variants.items():
                        if field in ('rows','fields','attributes') or not isinstance(route,list):continue
                        value=path_read(child,route)
                        if value is not MISSING:
                            target=projection.setdefault(field,route);path_write(merged,target,value)
                    if variants.get('attributes') and mapping.get('attributes'):
                        a=path_read(raw,mapping['attributes'],{});b=path_read(child,variants['attributes'],{})
                        if isinstance(a,dict) and isinstance(b,dict):path_write(merged,mapping['attributes'],{**a,**b})
                    for field,route in variants.get('fields',{}).items():
                        value=path_read(child,route)
                        if value is not MISSING:
                            destination=projection.setdefault('fields',{}).setdefault(field,route);path_write(merged,destination,value)
                    payloads.append((merged,projection,False))
        seen=[]
        for raw,projection,parent in payloads:
            # An unbound identity path of a row object is its own literal id key.
            identity=projection.get('id') or (['id'] if isinstance(raw,dict) and 'id' in raw else None)
            identifier=path_read(raw,identity);sku=path_read(raw,projection.get('sku'),'')
            if type(identifier) not in (str,int) or type(sku) not in (str,int):continue
            key=(str(identifier),str(sku));seen.append(key)
            if action['role']=='search' and key in self.offers and self.offers[key]['ready'] and not action.get('current_records'):continue
            attributes=projection.get('attributes')
            # An unbound attribute path of an opened record (or one naming no
            # object in it) is that record's own single nested object of scalar facts.
            if attributes and action['role'] in ('detail','offer') and not isinstance(path_read(raw,attributes,None),dict):attributes=None
            if not attributes and action['role'] in ('detail','offer') and isinstance(raw,dict):
                nested=[name for name,value in raw.items() if isinstance(value,dict) and value and all(type(v) in (str,int,float,bool) for v in value.values())]
                if len(nested)==1:attributes=[nested[0]]
            attrs=path_read(raw,attributes,{}) if attributes else {};fields=deepcopy(attrs) if isinstance(attrs,dict) else {}
            fields.update({name:path_read(raw,route) for name,route in projection.get('fields',{}).items() if path_read(raw,route) is not MISSING})
            # An opened record's own top-level scalar named exactly as a
            # requirement's field is that field, when no mapping bound it.
            if action['role'] in ('detail','offer') and isinstance(raw,dict):
                for rule in self.rules.values():
                    name=rule.get('field')
                    if isinstance(name,str) and not name.startswith('@') and name not in fields and type(raw.get(name)) in (str,int,float,bool):fields[name]=raw[name]
            unit=path_read(raw,projection.get('unit'),'')
            if not unit and projection.get('unit_literal') and in_source(projection.get('unit_quote'),self.tools[action['tool']].get('description','')) and projection['unit_literal'] in projection['unit_quote']:unit=projection['unit_literal']
            amount,unit=listed_money(path_read(raw,projection.get('price')),unit,self.tools[action['tool']].get('description',''),path_read(raw,projection.get('number_format'),{}))
            offer={'key':key,'raw':deepcopy(raw),'fields':fields,'units':path_read(raw,projection.get('units'),{}),'title':str(path_read(raw,projection.get('title') or next(([name] for name in ('name','title') if isinstance(raw,dict) and isinstance(raw.get(name),str)),None),'')),'category':str(path_read(raw,projection.get('category'),'')),'price':amount,'currency':str(unit or ''),'stock':path_read(raw,projection.get('stock'),None),'seller':path_read(raw,projection.get('seller'),None),'parent':parent or path_read(raw,projection.get('parent'),False) is True,'ready':action['role'] in ('detail','offer') or bool(action.get('current_records')),'source':source}
            offer['number_format']=path_read(raw,projection.get('number_format'),{})
            if not isinstance(offer['units'],dict):offer['units']={}
            stamp=stable({k:v for k,v in offer.items() if k not in ('source','raw')});old=self.offers.get(key);offer['stamp']=stamp
            if old and old['stamp']!=stamp:self.consent=None;self.quotes.clear();self.revision+=1
            # Page chains follow the store's own coordinates: a richer read of the
            # same offer is not a catalogue change; a moved price/stock is.
            if old and old.get('price') is not None and offer.get('price') is not None and (old['price'],old.get('currency'))!=(offer['price'],offer.get('currency')) or old and old.get('stock') is not None and offer.get('stock') is not None and old['stock']!=offer['stock']:self.catalog_revision=getattr(self,'catalog_revision',0)+1
            self.offers[key]=offer
            if offer['ready'] and (not old or old['stamp']!=stamp):self.profile_version+=1
            conversion=mapping.get('conversions',{});entries=path_read(observation,conversion.get('rows'),[]) if isinstance(conversion,dict) else []
            for entry in entries if isinstance(entries,list) else []:
                frm=path_read(entry,conversion.get('from'));to=path_read(entry,conversion.get('to'));factor=dec(path_read(entry,conversion.get('factor')));dimension=path_read(entry,conversion.get('dimension'))
                if isinstance(frm,str) and isinstance(to,str) and factor is not None and factor>0 and isinstance(dimension,str) and dimension:self.conversions[(key,stamp,frm,to)]=factor
        if action['role'] in ('detail','offer') and not seen:
            identifier=path_read(action.get('args',{}),action.get('slots',{}).get('id'))
            for key,offer in self.offers.items():
                if identifier is not MISSING and key[0]==str(identifier):offer['ready']=False;offer['stock']=None;offer['price']=None;self.read_failures.add(key)
            self.consent=None;self.quotes.clear()
        if action.get('scope'):
            declaration=action['scope'];desc=self.tools[action['tool']].get('description','');q=declaration.get('description_quote')
            total=path_read(observation,declaration.get('total'));more=path_read(observation,declaration.get('has_more'))
            paging={str(route[-1]) for route in (declaration.get('cursor_arg'),declaration.get('page_arg')) if isinstance(route,list) and route}
            declared=in_source(q,desc) and coverage_promise(q)
            promise=declared and bool(re.search(r'\b(?:exhaust\w*|all products|entire catalog(?:ue)?)\b',q or '',re.I))
            filters=[v for k,v in action.get('args',{}).items() if re.search(r'query|search|filter|keyword',k,re.I) and v not in ('',None,{},[])]
            if not filters:
                # A renamed query argument is still the scope's own selector.
                filters=[v for k,v in action.get('args',{}).items() if k not in paging and isinstance(v,str) and v.strip()]
            if filters and not re.search(r'\brequested catalog(?:ue)?\b',q or '',re.I):promise=False
            # A declared complete enumeration proves only its exact, unqualified
            # requested-kind selector (the support domain of that item).
            request=self.items.get(str(action.get('item','*')),{})
            def same_kind(value):
                value=words(str(value));return any(value and words(str(term)) and value.rstrip('s')==words(str(term)).rstrip('s') for term in (request.get('kind'),request.get('quote')))
            # A ranked or truncated selector anywhere in the tool's description
            # withholds keyword coverage (page sizes are not truncation).
            limited=re.search(r'\b(?:bm25|top[- ]?\d+|top (?:results|matches|hits)|up to \d+|at most \d+|relevant|some|few|first \d+)\b',desc,re.I)
            if declared and not limited and len(filters)==1 and same_kind(filters[0]) and not request.get('qualifiers') and request.get('generic') is not True:promise=True
            if more is MISSING and declaration.get('next') and declaration.get('cursor_arg'):
                named=all(isinstance(part,str) and re.search(r'(?<!\w)'+re.escape(part)+r'(?!\w)',desc) for part in [*declaration['next'],*declaration['cursor_arg']])
                token=path_read(observation,declaration.get('next'))
                # A declared cursor that is the tool's own schema argument pages
                # on an observed token even when the description does not say how.
                schema_cursor=len(declaration['cursor_arg'])==1 and declaration['cursor_arg'][0] in self.tools[action['tool']].get('parameters',{}).get('properties',{})
                if (named or schema_cursor) and token not in (MISSING,None,''):more=True
                # An observed null token of a schema-declared cursor serves no
                # further page: the chain ended (this proves no coverage).
                elif schema_cursor and not named and token is None:more=False
                elif named and (re.search(r'\b(?:null|none|empty|absent|omitted)\b[^.]*\blast page\b|\blast page\b[^.]*\b(?:null|none|empty|absent|omitted)\b',desc,re.I) or chain_end_declared(desc,declaration['next'][-1])):more=False
            page_arg=declaration.get('page_arg') if isinstance(declaration.get('page_arg'),list) and declaration.get('page_arg') else None
            current_page=None
            if page_arg and not declaration.get('cursor_arg') and all(isinstance(part,str) and re.search(r'(?<!\w)'+re.escape(part)+r'(?!\w)',desc) for part in page_arg):
                requested=path_read(action.get('args',{}),page_arg,1);observed=path_read(observation,declaration.get('page')) if declaration.get('page') else MISSING;pages=path_read(observation,declaration.get('pages')) if declaration.get('pages') else MISSING
                current_page=requested if type(requested) is int else None
                if observed is not MISSING and observed!=requested:current_page=None
                if current_page is not None and more is MISSING and type(pages) is int:more=current_page<pages
            chain=stable((action['tool'],{k:v for k,v in action.get('args',{}).items() if k not in paging},self.epoch,getattr(self,'catalog_revision',0)));prior=self.scopes.get(chain,{'seen':set(),'valid':True,'total':total,'cursors':set()})
            duplicate=bool(prior['seen']&set(seen)) or len(seen)!=len(set(seen))
            # Without a page count, the declared scope count closes the chain; an
            # empty page past the last ends it (complete only if every row was seen).
            if current_page is not None and more is MISSING and type(total) is int:more=len(prior['seen']|set(seen))<total and bool(seen)
            prior['seen'].update(seen);prior['followable']=prior.get('followable',True) and not duplicate and type(more) is bool
            prior['valid']=prior['valid'] and promise and not duplicate and type(total) is int and total>=0 and type(more) is bool and prior['total']==total
            # The chain's own integrity, apart from any coverage promise.
            prior['intact']=prior.get('intact',True) and not duplicate and type(more) is bool and prior['total']==total
            if declaration.get('args') and stable(path_read(observation,declaration['args']))!=stable(action.get('args',{})):prior['valid']=False;prior['intact']=False
            # A declared served-search echo must stay the same along the chain.
            if declaration.get('echo') and in_source(declaration.get('echo_quote'),desc):
                served=path_read(observation,declaration['echo'])
                if served is MISSING or 'echo' in prior and prior['echo']!=stable(served) or filters and words(str(served))!=words(str(filters[0])):prior['valid']=False;prior['followable']=False;prior['intact']=False
                prior['echo']=stable(served)
            if declaration.get('cursor_arg'):
                cursor=stable(path_read(action.get('args',{}),declaration['cursor_arg'],None));next_cursor=path_read(observation,declaration.get('next'))
                if cursor in prior['cursors'] or prior.get('next') is not None and cursor!=prior['next']:prior['valid']=False;prior['intact']=False
                prior['cursors'].add(cursor)
                if more is True:
                    if next_cursor is MISSING or next_cursor is None or stable(next_cursor) in prior['cursors']:prior['valid']=False;prior['intact']=False
                    else:
                        follow=deepcopy(action);path_write(follow.setdefault('args',{}),declaration['cursor_arg'],next_cursor)
                        follow['continuation']=True
                        if (prior['valid'] or prior['followable']) and self.valid({'tool':follow['tool'],'args':follow['args']}) and not any(a['tool']==follow['tool'] and stable(a.get('args',{}))==stable(follow['args']) for a in self.actions):self.actions.append(follow)
                prior['next']=stable(next_cursor) if next_cursor is not MISSING else None
            elif page_arg:
                # Page numbers continue the same scope one page at a time.
                if current_page is None or current_page in prior['cursors'] or prior.get('next') is not None and current_page!=prior['next']:prior['valid']=False;prior['followable']=False;prior['intact']=False
                else:prior['cursors'].add(current_page)
                if more is True and current_page is not None:
                    follow=deepcopy(action);path_write(follow.setdefault('args',{}),page_arg,current_page+1)
                    follow['continuation']=True
                    if (prior['valid'] or prior['followable']) and self.valid({'tool':follow['tool'],'args':follow['args']}) and not any(a['tool']==follow['tool'] and stable(a.get('args',{}))==stable(follow['args']) for a in self.actions):self.actions.append(follow)
                prior['next']=current_page+1 if current_page is not None else None
            prior['complete']=prior['valid'] and more is False and len(prior['seen'])==total;prior['item']=str(action.get('item','*'));prior['epoch']=self.epoch
            # The followed chain reached its own end (no further page): every row it serves was seen.
            # A relevance order is not truncation when the description itself
            # declares that every matching listing is served.
            truncating=re.search(r'\b(?:bm25|top[- ]?\d+|top (?:results|matches|hits)|up to \d+|at most \d+|first \d+|ranked|relevan\w*)\b',desc,re.I) and not (declared and not re.search(r'\b(?:bm25|top[- ]?\d+|top (?:results|matches|hits)|up to \d+|at most \d+|first \d+|ranked)\b',desc,re.I))
            prior['ended']=more is False and not truncating and bool(prior.get('followable',True)) and bool(prior.get('intact',True)) and (type(total) is not int or len(prior['seen'])==total);self.scopes[chain]=prior
        if action['role']=='search' and isinstance(observation,dict) and observation.get('complete') is True:
            item=str(action.get('item','*'));request=self.items.get(item,{});arguments=action.get('args',{})
            queries=[value for name,value in arguments.items() if re.fullmatch('query|keyword|search',str(name),re.I)]
            rows=path_read(observation,mapping.get('rows',[]),[])
            counts=type(observation.get('total')) is int and type(observation.get('returned')) is int and isinstance(rows,list) and observation['total']==observation['returned']==len(rows)==len(seen)==len(set(seen))
            closed=observation.get('has_more',False) is False and not any(observation.get(name) for name in ('next','next_cursor','truncated'))
            kind_only=len(queries)==1 and words(queries[0])==words(request.get('kind','')) and not request.get('qualifiers') and all(re.fullmatch('query|keyword|search|k|limit|page_size',str(name),re.I) for name in arguments)
            if counts and closed and kind_only:self.scopes['response:'+stable((action['tool'],arguments))]={'complete':True,'epoch':self.epoch,'item':item,'seen':set(seen),'response_source':source}
        if action.get('learn_cart'):self.learn_cart_paths(action,observation)
        if action.get('cart'):
            spec=action['cart'];cart_rows=path_read(observation,spec.get('rows'));physical={}
            if isinstance(cart_rows,list):
                valid=True
                for row in cart_rows:
                    identifier=path_read(row,spec.get('id',['id']));sku=path_read(row,spec.get('sku',['sku']),'');quantity=path_read(row,spec.get('quantity',['quantity']))
                    if quantity is MISSING and spec.get('mode')=='variant_membership':
                        purchase=self.action('purchase');add=self.action('cart_add');pdesc=self.tools[purchase['tool']].get('description','') if purchase else '';adesc=self.tools[add['tool']].get('description','') if add else ''
                        if in_source(spec.get('quote'),self.tools[action['tool']].get('description','')) and singular_cart_object(adesc,pdesc) and all('quantity' not in a.get('slots',{}) for a in (purchase,add)):quantity=1
                    if identifier is MISSING or type(quantity) is not int or quantity<1:valid=False;break
                    key=(str(identifier),str(sku));physical[key]=physical.get(key,0)+quantity
                if valid:self.cart=physical;self.cart_dirty=False
        if action['role'] in ('cart_add','cart_remove'):self.cart_dirty=True
        if action['role']=='cart_view' and action.get('_lines') and not self.cart_dirty and self.cart==self.physical(action['_lines']):
            # A current cart total bound to its own declared unit measures the
            # exact selected lines when the checkout declares it pays that total.
            records=action.get('records') if isinstance(action.get('records'),dict) else {};desc=self.tools[action['tool']].get('description','')
            total=path_read(observation,records.get('price')) if records.get('price') else MISSING
            unit=path_read(observation,records.get('unit'),'') if records.get('unit') else ''
            if not unit and records.get('unit_literal') and in_source(records.get('unit_quote'),desc) and records['unit_literal'] in records['unit_quote']:unit=records['unit_literal']
            purchase=self.action('purchase')
            pays=purchase is not None and re.search(r'\b(?:pays?|charges?)\b[^.]*\b(?:its|the|this|that)\s+(?:\w+\s+)?total\b',self.tools[purchase['tool']].get('description',''),re.I)
            amount,unit=listed_money(total,unit,desc) if total is not MISSING else (None,'')
            if amount is not None and amount>=0 and isinstance(unit,str) and unit and pays:
                if not hasattr(self,'cart_totals'):self.cart_totals={}
                self.cart_totals[self.signature(action['_lines'])]={'amount':amount,'unit':unit,'source':str(step),'revision':self.revision}
        if action.get('payable'):self.capture_quote(action,observation,step)
        events=action.get('records',{}).get('events')
        event=path_read(observation,events.get('path')) if isinstance(events,dict) and events.get('kind')=='store' else MISSING
        if event is not MISSING:
            target=event.get('target') if isinstance(event,dict) else None
            key=(str(target.get('product_id')),str(target.get('sku'))) if isinstance(target,dict) and set(target)=={'product_id','sku'} and all(isinstance(target.get(k),(str,int)) and not isinstance(target[k],bool) for k in target) else None
            closed=isinstance(event,dict) and not (set(event)-{'contract_version','currency','in_stock_after','in_stock_before','kind','new_price','old_price','target'})
            stock_event=closed and event.get('kind')=='stockout' and event.get('in_stock_before') is True and event.get('in_stock_after') is False and event.get('new_price') is None
            price_event=closed and event.get('kind') in {'price_change','price_changed'} and dec(event.get('old_price')) is not None and dec(event.get('new_price')) is not None and dec(event['new_price'])>=0
            if key in self.offers and (stock_event or price_event) and event.get('currency')==self.offers[key]['currency']:
                # A complete one-target event invalidates that domain, not the
                # independent observed fields of every other basket candidate.
                self.offers[key]['ready']=False
                def depends(signature):
                    try:return any((str(line[1]),str(line[2]))==key for line in json.loads(signature)[1])
                    except (ValueError,TypeError,IndexError):return True
                if self.consent and depends(self.consent):self.consent=None
                for cache in (self.quotes,getattr(self,'measured_payables',{})):
                    for signature in list(cache):
                        if depends(signature):cache.pop(signature,None)
            else:
                self.revision+=1;self.consent=None;self.quotes.clear();self.catalog_revision=getattr(self,'catalog_revision',0)+1
                for offer in self.offers.values():offer['ready']=False
        return seen

    def relate(self,evidence,source):
        def variants(key,offer):
            # A listing-level row (no SKU) speaks for that listing's own exact
            # SKUs read from the same observation; a SKU row only for itself.
            if key[1] or offer and not offer['parent']:return [(key,offer)] if offer else []
            return [(other['key'],other) for other in self.offers.values() if other['key'][0]==key[0] and other['key'][1] and other['source']==source and not other['parent']]
        for row in evidence.get('meanings',[]):
            key=(str(row.get('id','')),str(row.get('sku','')));parent=self.offers.get(key);item=str(row.get('item',''))
            for key,offer in variants(key,parent) or [(key,None)]:
              if offer and parent is not None and parent is not offer and not in_source(row.get('quote'),parent['raw']):continue
              if offer and parent is not None and parent is not offer:offer={**offer,'raw':parent['raw']}
              if offer and item in self.items and offer['ready'] and offer['source']==source and str(row.get('source'))==source and type(row.get('member')) is bool and in_source(row.get('quote'),offer['raw']) and (not self.items[item].get('qualifiers') or row.get('qualifiers')==self.items[item]['qualifiers']):
                self.members[(item,key,offer['stamp'])]=row['member']
                # A refutation resting only on a declared exact, exclusive
                # category applies to every listing shelved in that category.
                if row['member'] is False and offer['category'] and words(str(row.get('quote')))==words(offer['category']) and self.exclusive_category(self.journal.get(source,{}).get('action',{}).get('tool')):
                    if not hasattr(self,'category_refuted'):self.category_refuted={}
                    self.category_refuted[(item,words(offer['category']))]=source
        for row in evidence.get('values',[]):
            key=(str(row.get('id','')),str(row.get('sku','')));parent=self.offers.get(key)
            for key,offer in variants(key,parent):
                if not offer or offer['source']!=source or str(row.get('source'))!=source or row.get('relation') not in ('equal','different') or not in_source(row.get('quote'),offer['raw'] if parent is None or parent is offer else parent['raw']):continue
                actual,_=self.value(offer,row.get('field'))
                if actual is MISSING or row.get('actual',actual)!=actual:continue
                for name,rule in self.rules.items():
                    if str(rule['item'])==str(row.get('item')) and rule['field']==row.get('field') and stable(rule.get('value'))==stable(row.get('expected')):self.labels[(str(rule['item']),key,offer['stamp'],name,self.epoch)]=row['relation']
        for row in evidence.get('availability',[]):
            key=(str(row.get('id','')),str(row.get('sku','')));offer=self.offers.get(key);value=row.get('value');quote=row.get('quote')
            if not offer or offer['source']!=source or str(row.get('source'))!=source or quote!=offer['stock'] or not isinstance(quote,str) or not (type(value) is bool or type(value) is int and value>=0):continue
            if value is not False and re.search(r'\b(?:not|no|out of|unavailable|sold out|backorder|preorder|unknown|may|pending|usually|normally|possibly|might)\b',quote,re.I):continue
            if type(value) is int and str(value) not in quote:continue
            self.stock_readings[(key,offer['stamp'])]=value
        for row in evidence.get('bindings',[]):
            key=(str(row.get('id','')),str(row.get('sku','')))
            matches=[offer for offer in self.offers.values() if offer['ready'] and offer['source']==source and row.get('field') in offer['fields']]
            rule=self.rules.get(str(row.get('predicate','')))
            if rule and str(rule['item'])==str(row.get('item')) and str(row.get('source'))==source and row.get('request_quote')==rule['quote']:
                for offer in matches:
                    if in_source(row.get('quote'),offer['raw']):self.bindings[(str(row['predicate']),offer['key'],offer['stamp'],self.epoch)]=deepcopy(row)
        for row in evidence.get('facts',[]):
            key=(str(row.get('id','')),str(row.get('sku','')));offer=self.offers.get(key);rule=self.rules.get(str(row.get('predicate','')))
            if not offer or not rule or offer['source']!=source or str(row.get('source'))!=source or row.get('field')!=rule['field'] or row.get('request_quote')!=rule['quote'] or not in_source(row.get('quote'),offer['raw']) or 'value' not in row:continue
            if row['value'] is True and re.search(r'\b(?:not|no|without)\b',row['quote'],re.I):continue
            if row['value'] is True:
                location=stable(offer['raw']).find(row['quote'])
                if location>=0 and re.search(r'\b(?:not|no|without)\s*$',stable(offer['raw'])[:location],re.I):continue
            self.derived[(key,offer['stamp'],self.epoch,rule['field'])]=(deepcopy(row['value']),row.get('unit',''))

    def exclusive_category(self,tool):
        """The tool declares its bound category field the exact, exclusive shelving category."""
        if tool not in self.tools:return False
        routes=[a['records']['category'] for a in self.actions if a.get('tool')==tool and isinstance(a.get('records'),dict) and isinstance(a['records'].get('category'),list) and a['records']['category']]
        if not routes:return False
        key=str(routes[0][-1]);desc=self.tools[tool].get('description','')
        return any(re.search(r'(?<!\w)'+re.escape(key)+r'(?!\w)',sentence) and re.search(r'\bexclusive\b',sentence,re.I) and re.search(r'\bexact(?:ly)?\b',sentence,re.I) and not re.search(r'\bnot\s+(?:an?\s+)?(?:exact|exclusive)\b',sentence,re.I) for sentence in re.split(r'(?<=[.;])\s+',desc))

    def value(self,offer,field):
        if not offer:return MISSING,''
        if field=='@price':return offer['price'],offer['currency']
        if field=='@stock':return self.stock_readings.get((offer['key'],offer['stamp']),offer['stock']),''
        if field=='@seller':return offer['seller'],''
        if field=='@title':return offer['title'],''
        if field=='@category':return offer['category'],''
        if field in offer['fields']:
            value=offer['fields'][field];unit=str(offer['units'].get(field,''));fmt=offer.get('number_format',{})
            if isinstance(value,str) and isinstance(fmt,dict) and fmt.get('decimal_separator') in ('.',','):
                decimal=fmt['decimal_separator'];group=fmt.get('group_separator',fmt.get('grouping_separator',''))
                if group in ('',',','.',' ','\u00a0') and group!=decimal:
                    text=value.strip()
                    if unit and text.endswith(unit):text=text[:-len(unit)].strip()
                    if group:text=text.replace(group,'')
                    parsed=dec(text.replace(decimal,'.'))
                    if parsed is not None:value=parsed
            return value,unit
        return self.derived.get((offer['key'],offer['stamp'],self.epoch,field),(MISSING,''))

    def observed_dimension_proof(self,name,offer):
        rule=self.rules[name]
        if len(self.items)!=1:return None
        if self.dimensions_unbound.get(name,{}).get('rule')!=stable(rule) or not offer['ready'] or offer['parent'] or rule['field'] not in offer['fields']:return None
        if self.entailed_rule(name) is not True or str(rule['item']) in self.optional:return None
        raw=offer['fields'][rule['field']];actual=raw;unit=offer['units'].get(rule['field'],'');scale=rule.get('unit','')
        if isinstance(raw,str):
            match=re.fullmatch(r'\s*([0-9]+(?:\.[0-9]+)?)\s*'+re.escape(scale)+r'\s*',raw)
            if match and (not unit or unit==scale):actual=dec(match[1]);unit=scale
        if dec(actual) is None or unit!=scale or atomic(actual,rule['value'],rule['op'],unit,scale)!=1:return None
        return stable((rule,offer['key'],offer['stamp'],self.epoch,raw,unit))

    def dimension_ownership_question(self,name,offer):
        rule=self.rules[name];operator={'eq':'equal to','lt':'less than','le':'no more than','gt':'greater than','ge':'at least'}[rule['op']]
        return f"For {offer['title']} (ID {offer['key'][0]}), does original condition '{self.dimensions_unbound[name]['proposition']}' describe observed {rule['field']}={offer['fields'][rule['field']]} rather than money, and is this value {operator} {rule['value']} {rule['unit']}? Answer the source role and comparison alone, not permission to order."

    def predicate(self,name,offer,force=False):
        rule=self.rules[name]
        if rule.get('retired') or not force and rule.get('hard',True) is False:return 1
        if name in self.dimensions_unbound:
            proof=self.observed_dimension_proof(name,offer)
            if proof is None or self.dimension_owners.get((str(rule['item']),offer['key'],offer['stamp'],name,self.epoch))!=proof:return 0
        current=self.answers.get((str(rule['item']),offer['key'],offer['stamp'],name,self.epoch))
        if current is not None:return current
        actual,unit=self.value(offer,rule['field']);expected=rule.get('value');expected_unit=rule.get('unit','')
        if rule.get('reference'):
            ref=rule['reference'];other=self.offers.get((str(ref['id']),str(ref.get('sku',''))))
            if not other or not other['ready']:return 0
            expected,expected_unit=self.value(other,ref['field'])
            if expected is MISSING:return 0
        # "<number> <literal>" states its own unit; only the identical literal compares.
        if isinstance(actual,str) and expected_unit and not unit and dec(expected) is not None:
            stated=re.fullmatch(r'\s*(\d+(?:\.\d+)?)\s*('+re.escape(str(expected_unit))+r')\s*',actual,re.I)
            if stated:actual,unit=stated[1],expected_unit
        factor=self.conversions.get((offer['key'],offer['stamp'],unit,expected_unit))
        if unit!=expected_unit and factor is not None and dec(actual) is not None:actual=dec(actual)*factor;unit=expected_unit
        result=atomic(actual,expected,rule['op'],unit,expected_unit,rule.get('exact') is True)
        label=self.labels.get((str(rule['item']),offer['key'],offer['stamp'],name,self.epoch))
        if not result and label and rule['op'] in ('eq','ne'):result=1 if (label=='equal')==(rule['op']=='eq') else -1
        # A 'different' label never passes an exclusion whose literal and the
        # observed value state one another's words ("2 pin" in "type 2 pin"):
        # that support stays unknown.
        if result==1 and rule['op']=='ne' and label and isinstance(actual,str) and isinstance(expected,str) and words(actual) and words(expected) and any(re.search(r'(?<![\w-])'+re.escape(words(inner))+r'(?![\w-])',words(outer)) for inner,outer in ((actual,expected),(expected,actual))):result=0
        # D.3: an otherwise unknown observed value that states the whole required
        # value as words counts for a positive requirement; exclusions never use it.
        if not result and not label and rule['op'] in ('eq','one_of') and not str(rule.get('field','')).startswith('@') and not expected_unit and not rule.get('reference') and isinstance(actual,str):
            if any(word_containment(actual,wanted) for wanted in (expected if isinstance(expected,list) else [expected])):result=1
        if not result and rule['op']=='one_of' and isinstance(actual,str):
            # A neighbouring exact label never proves a closed vocabulary, so it
            # can never pass an exclusion; it may only keep a closed list from
            # admitting an unmatched label (a conservative refusal).
            wanted={words(v) for v in (expected if isinstance(expected,list) else [expected]) if isinstance(v,str)}
            labels={words(self.value(other,rule['field'])[0]) for other in self.offers.values() if other is not offer and other['ready'] and isinstance(self.value(other,rule['field'])[0],str)}
            if wanted&labels and words(actual) not in wanted:result=-1
        return result

    def tree(self,node,offer):
        tag=next(iter(node));part=node[tag]
        if tag=='atom':
            rule=self.rules[str(part)]
            return 0 if rule.get('retired') or rule.get('hard',True) is False else self.predicate(str(part),offer)
        if tag=='not':return -self.tree(part,offer)
        values=[self.tree(child,offer) for child in part]
        return tri_and(values) if tag=='all' else 1 if 1 in values else 0 if 0 in values else -1

    def tier_states(self,item,offer):
        fallback=self.fallback.get(item)
        if not fallback:return [1]
        states=[tri_and([self.predicate(name,offer,True) for name in tier['conditions'] if not self.rules[name].get('retired')]) for tier in fallback['tiers']]
        if fallback.get('unresolved_trigger'):return states[:1]+[0]*(len(states)-1)
        moved=(fallback.get('trigger') or {}).get('moved')
        if moved and len(states)>1 and states[1]==1 and self.offer_loss_ready(item,1):
            # The moved coordinate must differ from the actually lost line.
            lost=self.offers.get(tuple(self.committed_offers[item]['key']))
            field=self.rules[moved]['field'];was,_=self.value(lost,field) if lost else (None,None);now,_=self.value(offer,field)
            states[1]=0 if was is None or now is None else 1 if words(str(was))!=words(str(now)) else -1
        return states

    def unary(self,item,key):
        cache=getattr(self,'_frontier_unary',None)
        if cache is None:return self._unary(item,key)
        pair=(item,key)
        if pair not in cache:cache[pair]=self._unary(item,key)
        return cache[pair]

    def _unary(self,item,key):
        offer=self.offers[key];reasons=[];votes=[]
        if not offer['ready'] or offer['parent']:votes.append(0);reasons.append('current purchasable SKU')
        stock,_=self.value(offer,'@stock');quantity=self.items[item]['quantity']
        votes.append(-1 if stock is False or dec(stock) is not None and dec(stock)<quantity else 1 if stock is True or dec(stock) is not None else 0)
        if votes[-1]!=1:reasons.append('stock')
        generic=self.items[item].get('generic') is True and words(self.items[item]['kind']) in ('item','product') and not self.items[item].get('qualifiers')
        member=True if generic else self.members.get((item,key,offer['stamp']))
        if member is None and offer['category'] and (item,words(offer['category'])) in getattr(self,'category_refuted',{}) and self.exclusive_category(self.journal.get(offer['source'],{}).get('action',{}).get('tool')):member=False
        votes.append(0 if member is None or offer['parent'] else 1 if member else -1)
        if votes[-1]!=1:reasons.append('membership')
        guard=self.source_branch_guards.get(item)
        if guard and self.source_order_loss(item) and any(self.rules.get(name)!=rule or self.predicate(name,offer,True)!=1 for name,rule in guard['conditions'].items()):votes.append(0);reasons.append('omitted ordered alternative remains unresolved')
        # Before any loss an offer outside the preferred atoms waits while an
        # observed preferred rival is eligible or unknown ("before changing").
        if guard and not getattr(self,'_rival_probe',False) and not self.source_order_loss(item):
            names=[name for name,rule in guard['conditions'].items() if self.rules.get(name)==rule]
            if names and any(self.predicate(name,offer,True)==-1 for name in names):
                self._rival_probe=True
                try:
                    for other_key,other in self.offers.items():
                        if other_key==key or other['parent'] or self.members.get((item,other_key,other['stamp'])) is False:continue
                        if any(self.predicate(name,other,True)==-1 for name in names) or self._unary(item,other_key)[0]==-1:continue
                        # Listed unit price x quantity is a floor on its payable: over budget refutes it.
                        floor=other['price']*self.items[item]['quantity'] if other['price'] is not None else None
                        if floor is not None and self.budget and words(other['currency'] or '')==words(self.budget['unit']) and (floor>dec(self.budget['value']) or self.budget.get('strict') and floor==dec(self.budget['value'])):continue
                        votes.append(0);reasons.append('observed preferred source alternative still possible');break
                finally:self._rival_probe=False
        for name,rule in self.rules.items():
            if str(rule['item'])==item and name not in self.owned[item] and rule.get('hard',True) and not rule.get('retired'):
                verdict=self.predicate(name,offer);votes.append(verdict)
                if verdict!=1:reasons.append(name)
        if item in self.trees:
            verdict=self.tree(self.trees[item],offer);votes.append(verdict)
            if verdict!=1:reasons.extend(name for name in self.owned[item] if self.predicate(name,offer)!=1)
        if item in self.fallback:
            tiers=self.tier_states(item,offer);votes.append(1 if 1 in tiers else 0 if 0 in tiers else -1)
        return tri_and(votes),reasons

    def subtotal(self,lines):
        total=Decimal(0);unit=None;eligible=Decimal(0);sellers=set();eligible_sellers=set();v=self.voucher
        eligible_keys=None if not v or v.get('eligible_keys') is None else {tuple(map(str,key)) for key in v['eligible_keys']}
        for line in lines:
            offer=self.offers[(line['id'],line.get('sku',''))]
            if offer['price'] is None or offer['price']<0 or not offer['currency'] or unit is not None and words(unit)!=words(offer['currency']):return None,''
            unit=offer['currency'];amount=offer['price']*line['quantity'];total+=amount;sellers.add(stable(offer['seller']))
            if eligible_keys is None or offer['key'] in eligible_keys:eligible+=amount;eligible_sellers.add(stable(offer['seller']))
        if v:
            if words(v['unit'])!=words(unit):return None,''
            met=eligible>dec(v.get('threshold',0)) if v.get('strict_threshold') else eligible>=dec(v.get('threshold',0))
            allowed=not v.get('same_seller') or len(eligible_sellers)==1 and 'null' not in eligible_sellers
            if v.get('same_seller') and 'null' in eligible_sellers:return None,''
            applied=eligible>0 and met and allowed
            if v.get('must_apply') and not applied:return None,''
            if applied:
                factor=dec(v['discount'])
                if v['kind']=='percent' and factor>100 or v['kind']=='fraction' and factor>1:return None,''
                discount=factor if v['kind']=='fixed' else eligible*factor/(100 if v['kind']=='percent' else 1)
                if 'cap' in v:
                    cap=dec(v['cap'])
                    if cap is None or cap<0:return None,''
                    discount=min(discount,cap)
                total-=min(eligible,discount)
        return total,unit or ''

    def price(self,lines,step):
        quote=self.quotes.get(self.signature(lines))
        if quote and (quote['until'] is None or step<=quote['until']):return quote['amount'],quote['unit']
        old=getattr(self,'measured_payables',{}).get(self.signature(lines))
        if old and old['repeatable'] and old.get('revision')==self.revision and step<=old['until']:return old['amount'],old['unit']
        if self.plan.get('requires_quote') or self.action('quote') or any(a.get('payable') for a in self.actions if a['role']=='cart_view'):return None,''
        amount,unit=self.subtotal(lines)
        if amount is None and all(self.offers[(l['id'],l.get('sku',''))]['price'] is not None and not self.offers[(l['id'],l.get('sku',''))]['currency'] for l in lines):
            measured=getattr(self,'cart_totals',{}).get(self.signature(lines))
            if measured and measured['revision']==self.revision and not self.cart_dirty and self.cart==self.physical(lines):return measured['amount'],measured['unit']
        return amount,unit

    def capture_quote(self,action,observation,step):
        spec=dict(action['payable']);lines=action.get('_lines');amount=dec(path_read(observation,spec.get('total')));unit=path_read(observation,spec.get('unit'))
        desc=self.tools[action['tool']].get('description','')
        # A one-element unit "path" that names the description's own literal unit
        # is that literal, not an observed field.
        if unit is MISSING and isinstance(spec.get('unit'),list) and len(spec['unit'])==1 and isinstance(spec['unit'][0],str) and in_source(spec['unit'][0],spec.get('description_quote')) and in_source(spec['unit'][0],desc):unit=spec['unit'][0]
        # A cart view's payable reads its lines through the cart's own line mapping when its own paths are unbound.
        cart=action.get('cart') or (self.action('cart_view') or {}).get('cart') or {}
        if action['role']=='cart_view' and spec.get('lines') and not isinstance(path_read(observation,spec['lines']),list):
            # A lines path that names no list in this observation is unbound;
            # its row paths go with it.
            for key in ('lines','id','sku','quantity'):spec.pop(key,None)
        if action['role']=='cart_view' and not spec.get('lines') and isinstance(cart,dict) and cart.get('rows'):spec.update({key:cart[key] for key in ('rows','id','sku','quantity') if cart.get(key)});spec['lines']=spec.pop('rows')
        # An unbound payable unit is the literal the view's own description
        # states for its total, as its record mapping already grounded it.
        records=action.get('records') or {}
        if unit is MISSING and not spec.get('unit') and isinstance(records,dict) and records.get('price')==spec.get('total') and isinstance(records.get('unit_literal'),str) and in_source(records.get('unit_quote'),desc) and records['unit_literal'] in records['unit_quote']:unit=records['unit_literal']
        if not lines or amount is None or amount<0 or not isinstance(unit,str) or not in_source(spec.get('description_quote'),desc):return
        if spec.get('complete') and path_read(observation,spec['complete']) is not True:return
        rows=path_read(observation,spec.get('lines'))
        if not isinstance(rows,list):return
        echoed=[]
        for row in rows:
            identifier=path_read(row,spec.get('id',['id']));sku=path_read(row,spec.get('sku',['sku']),'');quantity=path_read(row,spec.get('quantity',['quantity']))
            if identifier is MISSING or type(quantity) is not int or quantity<1:return
            echoed.append({'id':str(identifier),'sku':str(sku),'quantity':quantity})
        if self.physical(echoed)!=self.physical(lines):return
        if action['role']=='cart_view' and (self.cart_dirty or self.cart!=self.physical(lines)):return
        base,base_unit=self.subtotal(lines);charges=path_read(observation,spec.get('charges'),[]);extra=Decimal(0)
        # Listing values whose scope declares no unit cannot contradict a quote
        # bound to its own declared unit; a different declared unit still does.
        unbound=base is None and all(self.offers[(str(l['id']),str(l.get('sku','')))]['price'] is not None and not self.offers[(str(l['id']),str(l.get('sku','')))]['currency'] for l in lines)
        if (base is None and not unbound) or base is not None and words(base_unit)!=words(unit) or not isinstance(charges,list):return
        for charge in charges:
            fee=dec(charge.get('amount')) if isinstance(charge,dict) else dec(charge)
            if fee is None or fee<0 or isinstance(charge,dict) and words(charge.get('unit',unit))!=words(unit):return
            extra+=fee
        if not unbound and amount<base+extra:return
        until=path_read(observation,spec.get('valid_through'),None)
        if until is not None and (type(until) is not int or until<step):return
        signature=self.signature(lines);old=self.quotes.get(signature)
        if old and (old['amount']!=amount or words(old['unit'])!=words(unit)):
            self.consent=None;self.done={name:value for name,value in self.done.items() if self.duties[name]['kind']!='approval'}
        self.quotes[signature]={'amount':amount,'unit':unit,'until':until,'source':str(step)}
        if not hasattr(self,'measured_payables'):self.measured_payables={}
        description=self.tools[action['tool']].get('description','');expiry=spec.get('valid_through',[])
        name=str(expiry[-1]) if isinstance(expiry,list) and expiry else ''
        last_sentence=re.split(r'[.!?]\s*',description.rstrip(' .!?'))[-1]
        deadline_note=r'(?:,\s*(?:the\s+)?reported\s+local\s+environment\s+step\s+deadline)?'
        sustained=bool(name and re.fullmatch(r'(?:Final\s+)?Quotes?\s+remain\s+valid\s+through\s+'+re.escape(name)+deadline_note,last_sentence,re.I))
        restrictions=re.search(r'\b(?:invalid\w*|void\w*|revok\w*|expir\w*|unless|except|provided|only while|no longer valid|valid only|only valid)\b',description,re.I)
        self.measured_payables[signature]={**deepcopy(self.quotes[signature]),'repeatable':until is not None and sustained and not restrictions,'interface_quote':spec.get('description_quote'),'cart_at_measurement':deepcopy(self.cart),'revision':self.revision}
        if until is not None and until<=step:self.exhausted_quotes[signature]=self.revision

    def relation(self,row,selected):
        left=row['left'];right=row.get('right');ref=row.get('reference')
        a=selected.get(str(left['item']));b=selected.get(str(right['item'])) if right else self.offers.get((str(ref['id']),str(ref.get('sku',''))))
        if a is None or right and b is None:return 1
        if not b or not b['ready']:return 0
        av,au=self.value(a,left['field']);bv,bu=self.value(b,right['field'] if right else ref['field'])
        key=stable((row,a['key'],a['stamp'],b['key'],b['stamp'],self.epoch))
        if key in self.answers:return self.answers[key]
        cache=getattr(self,'_frontier_pairs',None)
        if cache is not None and key in cache:
            self._frontier_support['relation_cache_hits']+=1
            return cache[key]
        verdict=atomic(av,bv,row['op'],au,bu,row.get('exact') is True)
        if cache is not None:
            cache[key]=verdict;self._frontier_support['relation_evaluations']+=1
        return verdict

    def basket(self,lines,step,partial=False):
        selected={str(line['item']) for line in lines};votes=[];reasons=[]
        if not partial:
            if set(self.items)-self.optional-selected or any(not g['min']<=len(selected&set(g['items']))<=g['max'] for g in self.groups):return -1,['item cardinality']
        elif any(len(selected&set(g['items']))>g['max'] for g in self.groups):return -1,['item cardinality']
        for line in lines:
            if line['quantity']!=self.items[str(line['item'])]['quantity']:return -1,['quantity']
            verdict,why=self.unary(str(line['item']),(line['id'],line.get('sku','')));votes.append(verdict);reasons.extend(why)
        for key,quantity in self.physical(lines).items():
            stock,_=self.value(self.offers[key],'@stock')
            if dec(stock) is not None and dec(stock)<quantity:return -1,['combined stock']
        offers={str(line['item']):self.offers[(line['id'],line.get('sku',''))] for line in lines}
        if self.seller and self.seller.get('value'):
            sellers=[offer['seller'] for offer in offers.values()]
            votes.append(-1 if len({stable(x) for x in sellers if x is not None})>1 else 0 if None in sellers else 1)
        for row in self.relations:
            if row.get('hard',True):votes.append(self.relation(row,offers))
        if not partial:
            for interval in self.money_bounds:
                group=lines if interval['scope']=='basket' else [l for l in lines if str(l['item'])==str(interval['item'])]
                if not group:continue
                payable,currency=(self.offers[(str(group[0]['id']),str(group[0].get('sku','')))]['price'],self.offers[(str(group[0]['id']),str(group[0].get('sku','')))]['currency']) if interval.get('basis')=='unit_price' else self.price(group,step)
                verdict=interval_vote(interval,payable,currency)
                votes.append(0 if verdict is None else 1 if verdict else -1)
                if verdict is not True:reasons.append('money interval')
        if not partial:
            amount,unit=self.price(lines,step)
            if amount is None:votes.append(0);reasons.append('payable')
            elif self.budget:
                verdict=0 if words(unit)!=words(self.budget['unit']) else -1 if amount>dec(self.budget['value']) or self.budget.get('strict') and amount==dec(self.budget['value']) else 1;votes.append(verdict)
                if verdict!=1:reasons.append('budget/unit')
        return tri_and(votes),reasons

    def complete(self,item):
        kind=self.items[item]['kind'];qualifiers=self.items[item].get('qualifiers',{})
        for scope in self.scopes.values():
            other=self.items.get(scope['item'])
            if scope.get('complete') and scope['epoch']==self.epoch and (scope['item'] in (item,'*') or other and words(other['kind'])==words(kind) and other.get('qualifiers',{})==qualifiers):return True
        return False

    def bounded_stop(self):
        scope=self.plan.get('decline_scope')
        if not scope or self.pending:return False
        observed=set()
        for event in self.journal.values():
            if event['role']!='search':continue
            action=event.get('action',{});raw=event['observation']
            if isinstance(raw,dict) and raw.get('error') is not None:continue
            if isinstance(path_read(raw,action.get('records',{}).get('rows')),list):observed.add(stable((action.get('tool'),action.get('args',{}))))
        return all(stable((row['tool'],row['args'])) in observed for row in scope['searches'])

    def vector(self,lines,step):
        data=[]
        if self.objective.get('scope')=='item' and len(lines)>1:
            for line in sorted(lines,key=lambda l:str(l['item'])):
                part=self.vector([line],step)
                if part is None:return None
                data.extend(part)
            return tuple(data)
        for criterion in self.objective.get('criteria',[]):
            if criterion.get('_source_total') is True and self.source_total_objective!=stable((self.objective,sorted((key,row['quantity']) for key,row in self.items.items()))):return None
            if criterion['field']=='@payable_total':value,unit=self.price(lines,step)
            elif criterion.get('_source_total') is True and self.objective.get('scope')=='basket':
                if criterion.get('order'):return None
                components=[(self.value(self.offers[(line['id'],line.get('sku',''))],criterion['field']),line['quantity']) for line in lines]
                if not components or any(dec(value) is None or not isinstance(unit,str) for (value,unit),quantity in components) or len({unit for (value,unit),quantity in components})!=1:return None
                value=sum((dec(value)*quantity for (value,unit),quantity in components),Decimal(0));unit=components[0][0][1]
            elif len(lines)==1:value,unit=self.value(self.offers[(lines[0]['id'],lines[0].get('sku',''))],criterion['field'])
            else:return None
            if criterion.get('order'):
                ranks=[i for i,x in enumerate(criterion['order']) if words(x)==words(value)]
                if not ranks:return None
                n=Decimal(ranks[0])
            else:n,unit=measured(value,unit)
            if n is None:return None
            data.append((n if criterion.get('direction','min')=='min' else -n,words(unit)))
        return tuple(data)

    def compare(self,left,right,step):
        if self.objective.get('scope')=='item' and {str(l['item']) for l in left}!={str(l['item']) for l in right}:return None
        a,b=self.vector(left,step),self.vector(right,step)
        if a is None or b is None or len(a)!=len(b) or any(x[1]!=y[1] for x,y in zip(a,b)):return None
        signs=[(x[0]>y[0])-(x[0]<y[0]) for x,y in zip(a,b)]
        if self.objective['mode']=='lexicographic' and self.objective['scope']=='basket' or self.objective['mode']=='lexicographic' and len(left)==1:return next((s for s in signs if s),0)
        return -1 if all(s<=0 for s in signs) and any(s<0 for s in signs) else 1 if all(s>=0 for s in signs) and any(s>0 for s in signs) else 0 if not any(signs) else None

    def dominance_possible(self,rival,chosen,step):
        incomplete=False;improvement=False
        comparisons=[(rival,chosen)]
        if self.objective.get('scope')=='item' and len(chosen)>1:
            by_item={str(line['item']):line for line in rival}
            if {str(line['item']) for line in chosen}!=set(by_item):return True
            comparisons=[([by_item[str(line['item'])]],[line]) for line in chosen]
        for criterion,pair in ((criterion,pair) for pair in comparisons for criterion in self.objective.get('criteria',[])):
            cells=[]
            for basket in pair:
                if criterion['field']=='@payable_total':value,unit=self.price(basket,step)
                elif len(basket)==1:value,unit=self.value(self.offers[(basket[0]['id'],basket[0].get('sku',''))],criterion['field'])
                else:value,unit=None,''
                order=criterion.get('order')
                if order:
                    ranks=[i for i,entry in enumerate(order) if words(value)==words(entry)];value=Decimal(ranks[0]) if ranks else None
                else:value,unit=measured(value,unit)
                cells.append((value,words(unit)))
            (r,ru),(c,cu)=cells
            if r is None or c is None or ru!=cu:incomplete=True;continue
            delta=(r>c)-(r<c)
            if criterion.get('direction','min')=='max':delta=-delta
            if delta>0:return False
            improvement=improvement or delta<0
        return incomplete or improvement

    def offer_loss_ready(self,item,tier):
        rule=self.fallback.get(item,{})
        if tier!=1 or not rule.get('trigger') or self.objective['mode']!='none':return False
        selected=getattr(self,'committed_offers',{}).get(item)
        if not selected or selected['epoch']!=self.epoch:return False
        record=self.offers.get(tuple(selected['key']))
        if not record or not record['ready'] or int(record['source'])<=selected['step']:return False
        available,_=self.value(record,'@stock')
        return available is False or dec(available) is not None and dec(available)<selected['quantity']

    def source_order_loss(self,item):
        """An omitted conditional stays latent until its owned selection loses stock."""
        guard=self.source_branch_guards.get(item)
        if not guard:return False
        if guard.get('loss'):return True
        selected=getattr(self,'committed_offers',{}).get(item)
        if not selected or selected['epoch']!=self.epoch:return False
        record=self.offers.get(tuple(selected['key']))
        if not record or not record['ready']:return True
        available,_=self.value(record,'@stock')
        if available is not True and available is not False and dec(available) is None:return True
        if int(record['source'])<=selected['step']:return False
        if available is False or dec(available) is not None and dec(available)<selected['quantity']:
            guard['loss']={**deepcopy(selected),'observed_source':record['source'],'store_revision':self.revision}
            return True
        return False

    def fallback_rank(self,lines):
        ranks={}
        for line in lines:
            item=str(line['item'])
            if item in self.fallback:
                states=self.tier_states(item,self.offers[(line['id'],line.get('sku',''))]);rank=next((i for i,x in enumerate(states) if x==1),None)
                ranks[item]=None if rank is None or 0 in states[:rank] else rank
        return ranks

    def frontier(self,step,limit=20000):
        self._frontier_unary={}
        self._frontier_pairs={}
        self._frontier_support={'work':0,'arcs':0,'probes':0,'evaluations':0,'cache_hits':0,'relation_evaluations':0,'relation_cache_hits':0,'pruned':0,'truncated':False}
        try:
            result=self._expand(step,limit)
            result['support']=deepcopy(self._frontier_support)
            result['work']=result.get('visited',0)+self._frontier_support['work']
            return result
        finally:self._frontier_unary=None;self._frontier_support=None;self._frontier_pairs=None

    def support_domains(self,domains,step,limit):
        """Propagate proved incompatibility from forced live domains.

        A pair uses the native partial-basket contract, including real seller,
        stock and selected-component relations. Unknown and absent optional
        choices remain support. The cache exists for this invocation only;
        payable/voucher bounds are deliberately left to the final basket gate.
        """
        neighbours={item:set() for item in domains}
        pairs=set()
        for row in self.relations:
            if row.get('hard',True) and row.get('right'):
                a,b=str(row['left']['item']),str(row['right']['item'])
                if a!=b:pairs.add(tuple(sorted((a,b))))
        keys={item:{(line['id'],line['sku']) for line in values if line is not None} for item,values in domains.items()}
        items=list(domains)
        for i,a in enumerate(items):
            for b in items[i+1:]:
                if self.seller and self.seller.get('value') or keys[a]&keys[b]:pairs.add(tuple(sorted((a,b))))
        for a,b in sorted(pairs):neighbours[a].add(b);neighbours[b].add(a)
        queue=[];serial=0;pending=set();cache={};stats=self._frontier_support
        def enqueue(a,b):
            nonlocal serial
            # A forced component supplies a sound decisive support witness.
            # General wide-pair consistency can cost more than an existing
            # cheap optimum proof, so it remains the native heap's work.
            if len(domains[b])!=1 or len(domains[a])<=1 or (a,b) in pending:return
            serial+=1;heappush(queue,(len(domains[b]),serial,a,b));pending.add((a,b))
        for a,b in sorted(pairs):enqueue(a,b);enqueue(b,a)
        while queue:
            if stats['work']>=limit:stats['truncated']=True;return False
            _,_,a,b=heappop(queue);pending.discard((a,b));stats['arcs']+=1;stats['work']+=1
            kept=[]
            for left in domains[a]:
                supported=False
                for right in domains[b]:
                    if stats['work']>=limit:stats['truncated']=True;return False
                    stats['probes']+=1;stats['work']+=1
                    key=stable((a,left,b,right))
                    if key in cache:stats['cache_hits']+=1;verdict=cache[key]
                    else:
                        reverse=stable((b,right,a,left))
                        if reverse in cache:stats['cache_hits']+=1;verdict=cache[reverse]
                        else:
                            verdict=self.basket([line for line in (left,right) if line is not None],step,partial=True)[0]
                            cache[key]=verdict;stats['evaluations']+=1
                    if verdict!=-1:supported=True;break
                if supported:kept.append(left)
            if len(kept)!=len(domains[a]):
                stats['pruned']+=len(domains[a])-len(kept);domains[a]=kept
                for other in sorted(neighbours[a]):enqueue(other,a)
        return True

    def _expand(self,step,limit):
        if self.pending:return {'state':'unknown','lines':[],'reason':'unresolved shopper update','pending':[]}
        domains={}
        for item in self.items:
            options=[{'item':item,'id':key[0],'sku':key[1],'quantity':self.items[item]['quantity']} for key,offer in self.offers.items() if not offer['parent'] and self.unary(item,key)[0]!=-1]
            domains[item]=([None] if item in self.optional else [])+sorted(options,key=lambda l:(self.offers[(l['id'],l['sku'])]['price'] is None,self.offers[(l['id'],l['sku'])]['price'] or Decimal(0),l['id'],l['sku']))
        if not self.support_domains(domains,step,limit):return {'state':'unknown','lines':[],'pending':[],'reason':'joint support proof work bound','visited':0}
        order=sorted(domains,key=lambda item:(len(domains[item]),item));queue=[];serial=0;heappush(queue,(0,Decimal(0),serial,0,[]));ready=[];unknown=[];declined=[];visited=0;incumbent=None
        criteria=self.objective.get('criteria',[])
        bounded=self.objective['mode']=='lexicographic' and len(criteria)==1 and criteria[0].get('field') in ('@price','@payable_total') and criteria[0].get('direction','min')=='min' and not self.fallback and not self.voucher and not self.plan.get('requires_quote') and not any(a['role']=='quote' or a.get('payable') for a in self.actions) and not any(r.get('hard',True) is False for r in self.rules.values()) and all(domains[item] and all(line is not None and self.offers[(line['id'],line['sku'])]['price'] is not None for line in domains[item]) for item in order)
        while queue and visited+self._frontier_support['work']<limit:
            _,_,_,depth,lines=heappop(queue);visited+=1
            if self.basket(lines,step,partial=True)[0]==-1:continue
            if bounded and incumbent is not None:
                optimistic=lines+[domains[item][0] for item in order[depth:]]
                if self.compare(optimistic,incumbent,step) in (0,1):continue
            if depth==len(order):
                result,_=self.basket(lines,step)
                if result==1:
                    if self.signature(lines) in self.declined_selections:
                        declined.append(lines)
                        continue
                    ready.append(lines)
                    if self.objective['mode']=='none' and not self.fallback and not any(r.get('hard',True) is False and not r.get('retired') for r in self.rules.values()):return {'state':'ready','lines':lines,'pending':[],'reason':'verified feasible basket','visited':visited}
                    if incumbent is None or self.compare(lines,incumbent,step)==-1:incumbent=lines
                elif result==0:unknown.append(lines)
                continue
            for choice in domains[order[depth]]:
                expanded=lines if choice is None else [*lines,choice];bound,_=self.subtotal(expanded);serial+=1
                uncertainty=sum(self.unary(str(line['item']),(line['id'],line['sku']))[0]==0 for line in expanded) if self.objective['mode']=='none' else 0
                heappush(queue,(uncertainty,bound if bound is not None else Decimal(0),serial,depth+1,expanded))
        if queue:return {'state':'unknown','lines':ready[0] if ready else [],'pending':unknown,'reason':'frontier proof work bound','visited':visited}
        if not ready:return {'state':'infeasible' if (all(self.complete(item) for item in self.items) or self.bounded_stop()) and not unknown and not declined else 'unknown','lines':[],'pending':unknown,'reason':'verified proposals lack shopper consent' if declined else 'no verified basket','visited':visited}
        if self.fallback:
            ranked=[(lines,self.fallback_rank(lines)) for lines in ready+declined]
            def dominates(a,b):return set(a)==set(b) and all(a[x] is not None and b[x] is not None and a[x]<=b[x] for x in a) and any(a[x]<b[x] for x in a)
            frontier=[pair for pair in ranked if not any(dominates(other[1],pair[1]) for other in ranked)]
            priorities={stable(pair[1]) for pair in frontier}
            ranks=frontier[0][1]
            if len(priorities)>1 or any(v is None for v in ranks.values()):return {'state':'unknown','lines':frontier[0][0],'pending':unknown,'reason':'fallback priorities unresolved'}
            if any(v>0 for v in ranks.values()):
                if not all(self.complete(item) or self.offer_loss_ready(item,ranks.get(item)) for item in self.items):return {'state':'unknown','lines':frontier[0][0],'pending':unknown,'reason':'preferred tiers lack complete coverage'}
                for lines in unknown:
                    other=self.fallback_rank(lines)
                    if set(other)!=set(ranks) or any(other.get(x) is None or other[x]<ranks[x] for x in ranks):return {'state':'unknown','lines':frontier[0][0],'pending':unknown,'reason':'possible higher preference tier'}
            ready=[pair[0] for pair in frontier if pair[0] not in declined]
            if not ready:return {'state':'unknown','lines':[],'pending':unknown,'reason':'preferred verified proposals lack shopper consent'}
        selected=ready[0]
        if self.objective['mode']!='none':
            for lines in ready[1:]:
                if self.compare(lines,selected,step)==-1:selected=lines
            if not all(self.complete(item) for item in self.items):return {'state':'unknown','lines':selected,'pending':unknown,'reason':'global inventory scope is incomplete'}
            if self.objective['mode']=='pareto':
                proved=[choice for choice in ready if self.vector(choice,step) is not None and not any(rival!=choice and self.dominance_possible(rival,choice,step) for rival in ready+unknown+declined)]
                if proved:selected=selected if selected in proved else proved[0]
            vector=self.vector(selected,step)
            def competitive(lines):
                if self.objective['mode']=='pareto':return lines!=selected and self.dominance_possible(lines,selected,step)
                other=self.vector(lines,step)
                if vector is None or other is None or len(vector)!=len(other) or any(a[1]!=b[1] for a,b in zip(vector,other)):return True
                relation=self.compare(lines,selected,step)
                return relation==-1 or relation is None and self.objective['mode']!='pareto'
            if vector is None or any(competitive(lines) for lines in ready+unknown+declined):return {'state':'unknown','lines':selected,'pending':unknown,'reason':'potentially competitive unknown basket'}
            if self.objective['mode']=='frontier':return {'state':'unknown','lines':selected,'pending':unknown,'reason':'full frontier output contract is absent'}
        else:
            def preference(lines):return sum(self.predicate(name,self.offers[(line['id'],line.get('sku',''))],True)==1 for line in lines for name,r in self.rules.items() if str(r['item'])==str(line['item']) and r.get('hard',True) is False and not r.get('retired'))
            selected=max(ready,key=preference)
        return {'state':'ready','lines':selected,'pending':unknown,'reason':'frontier exhausted with verified selection','visited':visited}

    def entailed_rule(self,name):
        rule=self.rules[name];item=str(rule['item'])
        if name not in self.owned[item]:return True
        def obligations(node,positive):
            tag=next(iter(node));parts=node[tag]
            if tag=='atom':return {(str(parts),positive)}
            if tag=='not':return obligations(parts,not positive)
            groups=[obligations(child,positive) for child in parts]
            if (tag=='all' and positive) or (tag=='any' and not positive):return set().union(*groups)
            return set.intersection(*groups) if groups else set()
        required=obligations(self.trees[item],True) if item in self.trees else set()
        return True if (name,True) in required else False if (name,False) in required else None

    INDIFFERENCE=('no preference','no opinion','whatever','whichever','either','anything','any of them','any option','any one',"don't mind","do not mind","doesn't matter",'does not matter',"don't care",'not fussed','not fussy','not bothered',"won't be fussed",'is fine','are fine',"'s fine",'happy with','open on','leave that open','leave it open','surprise me','up to you','nothing in particular','will do')

    # Grammatical indifference forms: delegation, equivalence, ease and no view.
    INDIFFERENCE_FORMS=r"\b(?:no (?:strong |real |particular )?(?:preference|opinion|view|feelings?)s?|(?:haven't|have not|don't have|do not have) (?:got )?(?:a|any) (?:view|opinion|preference)|(?:you|u) (?:choose|decide|pick|judge)|your (?:call|choice|pick|decision)|all the same|makes? no (?:odds|difference)|no difference|(?:i'm|i am) (?:easy|flexible|open|relaxed|not (?:particular|picky|fussy|fussed|bothered))|easy either way)\b"

    @classmethod
    def stance_cue(cls,text):
        return any(re.search(r'(?<!\w)'+re.escape(cue)+r'(?!\w)',text) for cue in cls.INDIFFERENCE) or bool(re.search(cls.INDIFFERENCE_FORMS,text))

    @classmethod
    def stance_parts(cls,text):
        """Split a reply into minimal sub-clauses: (stance/discourse parts, other parts).

        A part counts as stance only if it carries an indifference cue, a
        discourse filler or a conversational act; anything else is content.
        """
        text=' '.join(str(text).replace('’',"'").casefold().split())
        parts=[p.strip(' .!?') for p in re.split(r'[,;:—–]|\b(?:just|but|though|although|and|also|so long as|as long as|ideally|preferably|provided)\b',text) if p.strip(' .!?')]
        filler=r"(?:honestly|really|frankly|truthfully|well|so|ok|okay|sure|thanks|thank you|to be honest|i think|i guess|for me|either way|(?:what a |such a )?(?:shame|pity)|oh well|never mind|no worries|fair enough|no strong (?:feelings?|preferences?|views?|opinions?)|no (?:real|particular) (?:preference|opinion|view)s?)"
        stance,other=[],[]
        for part in parts:
            cue=cls.stance_cue(part)
            (stance if cue or re.fullmatch(filler+r'(?:\s+'+filler+r')*',part) or conversational(part,None) else other).append(part)
        return stance,other

    def scoped_indifference(self,part):
        """A no-preference stance that carries no property content of its own.

        Every minimal sub-clause must itself be stance or discourse: a
        co-occurring need ('just make sure it's roomy') is never absorbed.
        """
        text=' '.join(part.replace('’',"'").casefold().split())
        if not self.stance_cue(text):return False
        if re.search(r'\d',text) or set(re.findall(r'[a-z]+',text))&{'must','need','needs','require','requires','required','only','unless','if','except','prefer','preferably','ideally','rather','instead','but','provided'} or re.search(r'\b(?:has|have|got) to\b|\b(?:as|so) long as\b|\bmake sure\b|\bnothing (?:that|which|too)\b',text):return False
        if self.stance_parts(text)[1]:return False
        observed={str(value).casefold() for offer in self.offers.values() for value in offer.get('fields',{}).values() if isinstance(value,(str,int,float)) and not isinstance(value,bool)}
        return not any(len(value)>2 and re.search(r'(?<!\w)'+re.escape(value)+r'(?!\w)',text) for value in observed)

    def reply_scope_matches(self,source,item,text):
        context=self.journal.get(source,{}).get('items')
        if context is None:context=list(self.items) if len(self.items)==1 else []
        if len(context)==1:return str(item)==context[0]
        mentions=[key for key,entry in self.items.items() if re.search(r'(?<!\w)'+re.escape(entry['kind'])+r'(?!\w)',text,re.I)]
        return mentions==[str(item)] and (not context or str(item) in context)

    def retain_instruction(self,source,dispositions=None):
        entry=self.journal.get(source,{})
        if entry.get('role')!='message':return False
        statement=entry.get('text') or scalar_reply(entry.get('observation'))
        if not statement:return False
        if self.budget and self.budget.get('source')==source:
            operator=money_operator(statement,self.budget['value'],self.budget['unit'],self.plan)
            if operator is not None:self.budget['strict']=operator
        records=getattr(self,'instruction_coverage',None)
        if records is None:self.instruction_coverage={};records=self.instruction_coverage
        report=records.setdefault(source,{'witnesses':[]})
        if dispositions is not None:report['dispositions']=deepcopy(dispositions)
        else:dispositions=report.get('dispositions',[])
        former={p.get('detail'):p for p in self.pending if p.get('instruction_residue') and p.get('source')==source}
        self.pending=[p for p in self.pending if not (p.get('instruction_residue') and p.get('source')==source)]
        response_spans=set()
        # Interpret exact response_to events before joining them to instruction
        # coverage. This join grants no credit to a sibling outside the event.
        for record in dispositions or []:
            if not isinstance(record,dict) or record.get('kind')!='answer':continue
            reference=record.get('response_to',{});literal=record.get('quote')
            if not isinstance(reference,dict) or not in_source(literal,statement):continue
            expected='accept' if entry.get('vote') is True else 'reject' if entry.get('vote') is False else None
            if entry.get('question_kind')!='approval' or expected is None or reference.get('question')!=entry.get('question') or reference.get('subject')!='selection' or reference.get('items')!=entry.get('items') or reference.get('act')!=expected:continue
            attributes=[str(v) for offer in self.offers.values() for f,v in offer['fields'].items() if not f.startswith('@') and isinstance(v,str)]
            entry['bound_direction']=entry['vote']
            expression=scoped_selection_record(literal,entry['vote'],entry,dispositions or [],attributes)
            if expression is None:
                if 'semantic_event' in record:self.pending.append({'target':'selection_role_ownership','detail':literal,'quote':literal,'source':source,'instruction_residue':True,'detail_only':True,'attempted':True})
                continue
            directions=[p.get('orientation') for p in expression.get('parts',[]) if isinstance(p,dict)]+[expression.get('orientation')]
            if any(direction is not None and direction is not entry.get('vote') for direction in directions):continue
            position=statement.find(literal);event={'source':source,'clause':literal,'span':[position,position+len(literal)],'reference':deepcopy(reference),'expression':expression}
            if event not in report.setdefault('response_events',[]):report['response_events'].append(event)
            for cell in expression.get('cells',[]):
                left,right=cell['range'];response_spans.update(range(position+left,position+right))
        def witnessed(part):
            position=statement.find(part)
            if report.get('meaning_answer_witness')==statement:return True
            if part.strip(' ,.!;:-') in report.get('resolved_money_objects',[]):return True
            withdrawal_span=report.get('withdrawal_span')
            if withdrawal_span and withdrawal_span[0]<=position and position+len(part)<=withdrawal_span[1]:return True
            if response_spans and position>=0 and all(position+i in response_spans or ch.isspace() or ch in ',.;!?:—–-' for i,ch in enumerate(part)):return True
            withdrawn=report.get('withdrawn_detail')
            if withdrawn and in_source(withdrawn,part) and re.search(r'\b(?:withdraw|drop|remove|no longer require)\b',part,re.I) and not re.search(r"\b(?:do not|don.t|never|unless|if|maybe)\b",part,re.I):return True
            if plain_boolean(part) is not None:return True
            if entry.get('vote') is False and re.fullmatch(r'(?:please )?(?:pass|skip|decline)(?: please)?',part,re.I):return True
            # A first-person refusal act ("I'll decline") is the reply's own act
            # only where the model types that exact span as the rejection event.
            if entry.get('vote') is False and re.fullmatch(r"(?:please )?(?:I|we)(?:'ll| will| must| have to|'m going to| am going to)? (?:pass|skip|decline|say no)(?: (?:on|to) (?:that|this|it)(?: one)?)?(?: please)?",part.replace('’',"'"),re.I) and any(isinstance(record,dict) and isinstance(record.get('response_to'),dict) and record['response_to'].get('act')=='reject' and record['response_to'].get('question')==entry.get('question') and str(record.get('quote','')).strip(' .!;,—–-')==part.strip(' .!;,—–-') for record in dispositions or []):return True
            phase=entry.get('question_kind')
            if report.get('readback_confirmed') and explicit_scope_readback(statement):return True
            if report.get('remark_disposition')==statement:return True
            if report.get('confirmed'):part=re.sub(r'\b(?:perhaps|maybe)\b','',part,flags=re.I).strip()
            if phase in ('meaning','relation','membership') and re.fullmatch(r"I (?:am not sure(?: what you mean)?|do not know|don't know|am unsure)",part,re.I):return True
            # A committed answer to the asked property owns exactly one
            # requirement proposition of its own reply; stance parts beside it
            # are discourse. Two requirement parts cannot share one answer.
            answered=report.get('answered_clarification')
            if answered and in_source(part,answered['quote']) and answered.get('rule') in self.rules:
                content=self.stance_parts(answered['quote'])[1];rule=self.rules[answered['rule']];text=part.casefold()
                # Only a paraphrase that cannot contradict the committed answer is
                # owned: numbers and named values keep the literal checks below.
                committed={str(v).casefold() for v in (rule.get('value') if isinstance(rule.get('value'),list) else [rule.get('value')]) if isinstance(v,(str,int,float)) and not isinstance(v,bool)}
                others={str(o['fields'][rule['field']]).casefold() for o in self.offers.values() if isinstance(o['fields'].get(rule['field']),(str,int,float))}-committed
                def named(value):return bool(value) and re.search(r'(?<!\w)'+re.escape(value)+r'(?!\w)',text)
                negated=bool(negated_literals(part,[value for value in committed if value]))
                contrary=any(named(value) for value in others) or any(named(value) for value in committed) and negated!=(rule['op']=='ne')
                if len(content)==1 and all(sub in content for sub in self.stance_parts(part)[1]) and rule['op'] in ('eq','ne','one_of') and not re.search(r'\d',part) and not contrary:return True
            # A reply to a required procedure question may authorize that
            # procedure, or state indifference that carries no property content.
            if phase=='procedure' and (re.fullmatch(r"(?:please\s+)?(?:go ahead|go for it|feel free|you (?:can|may)|carry on|proceed)(?:\s+(?:and|to))?(?:\s+(?:search|look|browse|shop)(?:\s+(?:now|away|around))?)?",part.strip(' ,.!;:'),re.I) or self.scoped_indifference(part)):return True
            if any(part.strip(' ,.!;')==fact.get('quote','').strip(' ,.!;') for fact in report.get('facts',[])):return True
            sections=[x.strip() for x in re.split('[,—–]',part) if x.strip()]
            if len(sections)>1 and all(witnessed(section) for section in sections):return True
            if conversational(part,phase,entry.get('payable'),entry.get('unit','')):return True
            if phase=='approval' and type(entry.get('vote')) is bool and any(isinstance(record,dict) and record.get('kind')=='neutral' and in_source(record.get('quote'),statement) and part in record['quote'] for record in dispositions or []):
                cell=selection_cell(part,entry['vote'])
                if cell and cell.get('frame') in {'proposal_appraisal','subjective_appraisal','subjective_stance','courtesy','selection_relative'}:return True
            if part in report.get('attitudes_confirmed',[]) or part in report.get('withdrawn_clauses',[]) or part in report.get('bound_arguments',[]) or part in report.get('emptied_cells',[]):return True
            for neutral in report.get('no_preference',[]):
                if self.reply_scope_matches(source,neutral['item'],part) and self.scoped_indifference(part):return True
                if self.reply_scope_matches(source,neutral['item'],part) and re.fullmatch(r"(?:I have |there is )?no preference(?: (?:on|for|about) (?:the )?"+re.escape(neutral['field'].replace('_',' '))+r")?",part,re.I):return True
                if self.reply_scope_matches(source,neutral['item'],part):
                    tail=re.sub(r'^no preference(?: on that)?\s*,?\s*','',part,flags=re.I)
                    if tail!=part:
                        if not tail:return True
                        part=tail
            if any(part.strip(' ,.!;')==fact.get('quote','').strip(' ,.!;') for fact in report.get('facts',[])):return True
            plain=re.sub(r"\bit's\b",'it is',part,flags=re.I)
            conditional=re.search(r'\b(?:as long as|provided(?: that)?|only if|if|on condition that|only when)\s+(.+)',plain,re.I)
            body=conditional[1] if conditional else part
            if re.fullmatch(r'(?:yes[ ,]*)?(?:it|they|the items?|the order)\s+(?:is|are|must be|stays?|remains?)\s+(?:still\s+)?(?:available|in stock)(?:,? of course)?',body,re.I):return True
            if self.budget:
                unit=self.budget['unit']
                price=re.search(r'\b(at or (?:below|under)|under|below|less than|within|at most|up to|no more than)\s+([0-9]+(?:\.[0-9]+)?)\s+'+re.escape(unit)+r'(?!\w)',part,re.I)
                if price:
                    operand=re.search(re.escape(unit)+r'(?!\w)',price[0],re.I)
                    if operand and operand[0]!=unit:
                        correction=report.get('confirmed') and any(change.get('target')=='budget' and change.get('unit')==unit and dec(change.get('new'))==dec(price[2]) for change in report.get('changes',[]))
                        return bool(correction and instruction_shape(part,[price[2],operand[0]],('total','budget','price')))
                if price and instruction_shape(part,[price[2],unit],('total','budget','price')):
                    maximum=dec(price[2]);strict=money_operator(part,maximum,unit) is True;old=dec(self.budget['value'])
                    if maximum<old or maximum==old and strict and not self.budget.get('strict'):
                        self.budget={**self.budget,'value':str(maximum),'strict':strict,'source':source,'quote':price[0]};self.epoch+=1;self.consent=None
                        self.done={k:v for k,v in self.done.items() if not self.duties[k].get('repeat_on_change',True)}
                    return True
                if re.fullmatch(r"(?:do not|don't|never)\s+(?:lower|change|replace)\s+(?:my|the)?\s*budget\s+to\s+[0-9]+(?:\.[0-9]+)?(?:\s+"+re.escape(unit)+r")?",part,re.I):return True
            coordinates=[];labels=[]
            for update in report.get('changes',[]):
                target=update.get('target','')
                if target.startswith('predicate:') and update.get('operation') in ('add','replace'):
                    name=target.split(':',1)[1]
                    if name not in self.rules or (self.rules[name].get('hard',True) and self.entailed_rule(name) is not True) or not self.reply_scope_matches(source,self.rules[name]['item'],part):continue
                    rule=self.rules[name];literal=str(rule.get('value',''))
                    if rule['op'] in ('eq','ne') and type(rule.get('value')) is not bool:
                        excluded=bool(re.search(r'\b(?:not|no|without|different from)\s+(?:be\s+)?'+re.escape(literal)+r'(?!\w)',part,re.I))
                        if excluded!=(rule['op']=='ne'):continue
                coordinates.extend(update.get(name) for name in ('new','unit'))
                if not target.startswith('predicate:'):coordinates.extend(update.get('terms',[]))
                if update.get('old') is not None and re.search(r'\b(?:from|rather than|instead of)\s+'+re.escape(str(update['old']))+r'(?!\w)',part,re.I):coordinates.append(update['old'])
                if update.get('operation') in ('withdraw','set-strength'):coordinates.extend([update.get('old'),update.get('field')])
                labels.append(update.get('field',''))
            for name,rule in self.rules.items():
                if rule.get('retired') or rule.get('hard',True) is False:continue
                forced=self.entailed_rule(name)
                if forced is None or not self.reply_scope_matches(source,rule['item'],part):continue
                if rule.get('op')=='one_of':
                    owned=disjunction_tokens(part,rule.get('value')) if forced else None
                    if owned:coordinates.extend(owned);labels.extend([rule['field'],self.items[str(rule['item'])]['kind']])
                    continue
                literal=str(rule.get('value')) if type(rule.get('value')) is not bool else rule['field'].replace('_',' ')
                form=re.escape(literal).replace(r'\ ',r'[ _-]+') if type(rule.get('value')) is bool else re.escape(literal)
                matched=re.search(r'(?<!\w)'+form+r'(?!\w)',part,re.I)
                if not matched:continue
                if type(rule.get('value')) is bool:literal=matched[0]
                op=rule['op'] if forced else {'eq':'ne','ne':'eq','lt':'ge','le':'gt','gt':'le','ge':'lt'}.get(rule['op'],'unknown')
                marker=exclusion_marker(part,literal) if type(rule.get('value')) is not bool else None
                excluded=bool(re.search(r'\b(?:not|no|without|different from)\s+(?:be\s+)?'+re.escape(literal)+r'(?!\w)',part,re.I)) or marker is not None
                if op in ('eq','ne') and excluded!=(op=='ne'):continue
                if op in ('lt','le','gt','ge'):
                    shape={'ge':r'at least|no less than','gt':r'more than|greater than|above|over','le':r'at most|up to|no more than','lt':r'below|under|less than'}[op]
                    if not re.search(r'\b(?:'+shape+r')\s+'+re.escape(literal)+r'(?!\w)',part,re.I):continue
                coordinates.extend([literal,rule.get('unit')]+([marker] if marker else []));labels.extend([rule['field'],self.items[str(rule['item'])]['kind']])
            if coordinates and instruction_shape(part,coordinates,labels):return True
            return any(instruction_shape(part,[it['kind']]) for it in self.items.values())
        # Every minimal source component needs its own live witness. Neither a
        # broad quote on one rule nor a model's empty conditions covers a tail.
        for sentence in re.finditer(r'[^.!?;\n]+[.!?;]*',statement):
            raws=re.split(r"((?<!is )(?<!'s )(?<!’s )(?<!are )\balso\b|\bbut\b)|\band\b(?!\s+(?:buy|order|purchase|search|look|browse|shop)\b)",sentence[0],flags=re.I)
            merged=[]
            # Rejoin "anything | but | X": one exclusion, not a contrast.
            for index in range(0,len(raws),2):
                piece=raws[index] or ''
                joint=raws[index-1] if index else None
                if joint and joint.casefold()=='but' and merged and re.search(r'\b(?:anything|everything|nothing)\s*$',merged[-1],re.I):merged[-1]=merged[-1]+'but'+piece
                else:merged.append(piece)
            for raw in merged:
                part=raw.strip(' ,.!;:-')
                if not part:continue
                start=statement.find(part,sentence.start());span=[start,start+len(part)]
                claims=[p for p in dispositions or [] if isinstance(p,dict) and p.get('kind')!='unresolved' and in_source(p.get('quote'),statement) and part in p['quote']]
                if witnessed(part):
                    if not any(w['span']==span for w in report['witnesses']):report['witnesses'].append({'span':span,'quote':part,'validated_claims':len(claims)})
                else:
                    tail=re.search(r'\b(?:as long as|provided(?: that)?|only if|if|on condition that|only when)\s+(.+)',part,re.I);detail=tail[1].strip(' .!;,') if tail else part
                    # Shell subtraction keeps a named value as an exact open
                    # argument, whether or not it also looks like an instruction.
                    values=appositive_values(part,entry.get('vote'));material=material_instruction(part,entry,dispositions,self.offers.values())
                    arguments=values+[c for c in (open_selection_cells(part,entry) if not material else []) if all(c['quote']!=v['quote'] for v in values)]
                    self.pending.append({'target':'unrepresented shopper clause','detail':detail,'clause':part,'quote':statement,'source':source,'detail_only':True,'instruction_residue':True,'open_arguments':arguments,'material_cell':material or bool(arguments) or bool(open_selection_cells(part,entry)),'opaque_role':unknown_selection_head(part),'response_scope':entry.get('question_kind')=='approval' and not entry.get('direction_conflict') and (response_attitude(part) or selection_role_open(part,entry,dispositions)),'task_pace':bool(re.fullmatch(r'(?:please\s+)?be\s+(?:quick|brief|concise)',part,re.I)),'attempted':former.get(detail,{}).get('attempted',False)})
                    self.consent=None
        return any(p.get('source')==source and p.get('instruction_residue') for p in self.pending)

    def revise(self,changes,source,confirmed=False):
        evidence=self.journal.get(source)
        if not evidence or evidence['role']!='message' or not isinstance(changes,list) or not changes:raise ValueError('fresh shopper authority required')
        text=scalar_reply(evidence['observation']);snapshot=deepcopy((self.items,self.rules,self.budget,self.objective,self.duties,self.trees,self.owned,self.fallback))
        touched=set()
        try:
            for change in changes:
                target=change.get('target');quote=change.get('quote');op=change.get('op',change.get('action','replace'));value=change.get('new_value',change.get('value'))
                if target in touched or not isinstance(target,str) or change.get('explicit') is not True or not in_source(quote,text) or op not in ('add','replace','withdraw','set-strength'):raise ValueError('invalid atomic revision')
                touched.add(target)
                context=re.split(r'[.!?;\n]',text[:text.find(quote)])[-1]+' '+quote
                if not confirmed and re.search(r"\b(?:do not|don't|never)\s+(?:drop|withdraw|remove|change|set|add|lower)\b|\b(?:maybe|perhaps|unless|if)\b",context,re.I):raise ValueError('unasserted update')
                if target=='budget' and op=='replace':
                    currency=value.get('unit') if isinstance(value,dict) else None
                    if isinstance(currency,str) and self.budget and currency!=self.budget['unit'] and words(currency)==words(self.budget['unit']) and not any(offer['currency']==currency for offer in self.offers.values() if offer['ready']):raise ValueError('currency alias differs from the observed literal')
                    spelling=re.search(r'(?<!\w)'+re.escape(currency)+r'(?!\w)',quote,re.I) if isinstance(currency,str) and currency else None
                    if spelling and spelling[0]!=currency:raise ValueError('budget source currency spelling is not its decoded literal')
                    if isinstance(value,dict) and 'strict' in value and type(value['strict']) is not bool:raise ValueError('revised budget strictness requires boolean')
                    if not isinstance(value,dict) or dec(value.get('value')) is None or not value.get('unit'):raise ValueError('budget unit unresolved')
                    # A quoted sub-span owns its own comparator even when the
                    # whole reply ("No, keep it under 50 credits") does not.
                    operator=money_operator(quote,value['value'],value['unit'],self.plan) if in_source(quote,text) and quote.strip(' .!')!=text.strip(' .!') else None
                    if operator is None:operator=money_operator(text,value['value'],value['unit'],self.plan)
                    if operator is None:
                        binding=evidence.get('budget_confirmation',{})
                        if evidence.get('question_kind')=='revision' and plain_boolean(text) is True and binding.get('question')==evidence.get('question') and binding.get('epoch')==self.epoch and dec(binding.get('amount'))==dec(value['value']) and binding.get('currency')==value['unit'] and type(binding.get('exclusive')) is bool:operator=binding['exclusive']
                        else:raise ValueError('revised budget operator is unknown')
                    self.budget={**deepcopy(value),'strict':operator,'quote':quote,'source':source}
                elif target.startswith('quantity:') and op=='replace':
                    item=target.split(':',1)[1]
                    if item not in self.items or type(value) is not int or value<1:raise ValueError('invalid quantity')
                    self.items[item]['quantity']=value
                elif target.startswith('predicate:'):
                    name=target.split(':',1)[1];old=self.rules.get(name)
                    if op in ('add','replace'):
                        desired=value.get('value') if isinstance(value,dict) else value
                        comparison=value.get('op') if isinstance(value,dict) else (old or {}).get('op')
                        positives=desired if comparison=='one_of' and isinstance(desired,list) else [desired] if comparison=='eq' else []
                        if not confirmed and any(type(v) is not bool and not affirmative_literal(text,quote,v,semantic=not (value if isinstance(value,dict) else old or {}).get('exact') and not (value if isinstance(value,dict) else old or {}).get('field','@').startswith('@')) for v in positives):raise ValueError('actual statement does not affirm the new positive value')
                    if op=='add' or old is None:
                        if op not in ('add','replace') or old is not None or not isinstance(value,dict) or str(value.get('item')) not in self.items or value.get('op') not in ('eq','ne','lt','le','gt','ge','one_of') or not isinstance(value.get('field'),str) or 'value' not in value:raise ValueError('new predicate unresolved')
                        self.rules[name]={**deepcopy(value),'key':name,'quote':quote,'source':source}
                    elif op=='replace':self.rules[name]={**old,'value':deepcopy(value),'source':source,'revision_quote':quote}
                    else:
                        item=str(old['item']);tree=self.trees.get(item)
                        named=any(re.search(r'(?<!\w)'+re.escape(str(v))+r'(?!\w)',quote,re.I) for v in (old.get('field'),old.get('value'),old.get('quote')) if v not in (None,''))
                        def inside(node,alternative=False):
                            tag=next(iter(node));part=node[tag]
                            if tag=='atom':return str(part)==name and alternative
                            if tag=='not':return inside(part,True)
                            return any(inside(child,alternative or tag=='any') for child in part)
                        if tree and inside(tree) and 'eligibility' not in change:raise ValueError('remaining alternative formula required')
                        if op=='withdraw':
                            if not confirmed and (not named or not re.search(r"\b(?:drop|withdraw|remove|no longer|back burner|doesn.t matter anymore|does not matter anymore|not needed anymore)\b",quote,re.I)):raise ValueError('withdrawal not explicit')
                            self.rules[name]={**old,'retired':True,'hard':False,'source':source}
                        else:
                            strength=value.get('hard') if isinstance(value,dict) else value
                            if type(strength) is not bool or not confirmed and (not named or not re.search(r'\b(?:prefer|optional|soft|back burner|not essential|not required|nonessential)\b' if not strength else r'\b(?:must|required|hard|non-negotiable)\b',quote,re.I)):raise ValueError('strength unresolved')
                            self.rules[name]={**old,'hard':strength,'source':source}
                        if 'eligibility' in change:
                            def atoms(node):
                                tag=next(iter(node));part=node[tag]
                                if tag=='atom':
                                    rule=self.rules.get(str(part))
                                    if not rule or str(rule['item'])!=item or rule.get('retired') or rule.get('hard',True) is False:raise ValueError('invalid remaining atom')
                                    return {str(part)}
                                if tag=='not':return atoms(part)
                                if tag not in ('all','any') or not part:raise ValueError('invalid remaining formula')
                                return set().union(*(atoms(child) for child in part))
                            self.owned[item]=atoms(change['eligibility']);self.trees[item]=deepcopy(change['eligibility'])
                        elif tree and self.rules[name].get('hard',True) is False:
                            def prune(node):
                                tag=next(iter(node));part=node[tag]
                                if tag=='atom':return None if str(part)==name else node
                                children=[kept for child in part if (kept:=prune(child)) is not None]
                                return {tag:children} if children else None
                            kept=prune(tree)
                            if kept is None:self.trees.pop(item,None)
                            else:self.trees[item]=kept
                            self.owned[item].discard(name)
                elif target=='objective':
                    if op=='withdraw':self.objective={'mode':'none','scope':self.objective['scope'],'criteria':[]}
                    elif isinstance(value,dict) and value.get('mode') in ('none','lexicographic','pareto','frontier') and value.get('scope') in ('item','basket') and isinstance(value.get('criteria'),list):self.objective=deepcopy(value)
                    else:raise ValueError('objective unresolved')
                elif target.startswith('duty:'):
                    name=target.split(':',1)[1]
                    if op=='withdraw' and name in self.duties and not any(name in d.get('depends_on',[]) for k,d in self.duties.items() if k!=name):self.duties.pop(name)
                    elif isinstance(value,dict) and self.valid(value.get('action')) and value.get('kind') in ('message','approval','read') and not value.get('depends_on') and value.get('when')!='before_search' and (not value.get('exact_text') or in_source(value['exact_text'],text)):self.duties[name]={**deepcopy(value),'key':name,'quote':quote}
                    else:raise ValueError('procedure revision unresolved')
                else:raise ValueError('unsupported scoped revision')
            # A negative in the actual instruction is a separate rule, even
            # when a positive coordinate was just committed in this event.
            for change in changes:
                updated=self.rules.get(str(change.get('target','')).partition(':')[2])
                if not updated or updated['op']!='eq' or change.get('op',change.get('action')) not in ('add','replace'):continue
                observed={str(o['fields'][updated['field']]) for o in self.offers.values() if o['ready'] and updated['field'] in o['fields'] and isinstance(o['fields'][updated['field']],str)}
                for excluded in observed-{str(updated['value'])}:
                    phrase=re.search(r'\b(?:without|no|not)\s+'+re.escape(excluded)+r'(?!\w)',text,re.I)
                    if phrase is None or re.search(r'\b(?:unless|if|perhaps|maybe)\b',text,re.I):continue
                    key='contrast:'+hashlib.sha256(stable((source,updated['field'],excluded)).encode()).hexdigest()[:16]
                    self.rules[key]={'key':key,'item':updated['item'],'field':updated['field'],'op':'ne','value':excluded,'unit':updated.get('unit',''),'hard':True,'quote':phrase[0],'source':source}
            if not hasattr(self,'instruction_coverage'):self.instruction_coverage={}
            proof=self.instruction_coverage.setdefault(source,{'witnesses':[]})
            for change in changes:
                name=change['target'].split(':',1)[-1];old=snapshot[1].get(name,{}) if change['target'].startswith('predicate:') else snapshot[2] if change['target']=='budget' else {}
                current=self.rules.get(name,{}) if change['target'].startswith('predicate:') else self.budget if change['target']=='budget' else {}
                def lexical_coordinates(data):
                    if isinstance(data,dict):
                        result=set()
                        for k,v in data.items():
                            if k not in ('quote','revision_quote','source','tier'):result.update(re.findall(r'\w+',str(k).replace('_',' ').casefold()));result.update(lexical_coordinates(v))
                        return result
                    if isinstance(data,list):return set().union(*(lexical_coordinates(v) for v in data)) if data else set()
                    return set(re.findall(r'\w+',str(data).replace('_',' ').casefold()))
                terms=lexical_coordinates(current)
                terms.update({'ge':('least','at'),'gt':('greater','than','over'),'le':('most','at'),'lt':('less','than','under')}.get(current.get('op'),()))
                if change.get('op',change.get('action')) in ('withdraw','set-strength'):terms|=lexical_coordinates(old)
                if 'eligibility' in change:terms.add('alternative')
                proof.setdefault('changes',[]).append({'target':change['target'],'operation':change.get('op',change.get('action','replace')),'terms':sorted(terms),'field':current.get('field') or old.get('field',''),'old':old.get('value'),'new':current.get('value'),'unit':current.get('unit','')})
        except (ValueError,TypeError,KeyError,AttributeError):
            self.items,self.rules,self.budget,self.objective,self.duties,self.trees,self.owned,self.fallback=snapshot
            raise ValueError('atomic request update remains unresolved')
        finally:
            self.retain_instruction(source)
        now=(self.items,self.rules,self.budget,self.objective,self.duties,self.trees,self.owned,self.fallback)
        if stable(snapshot)!=stable(now):
            self.epoch+=1;self.consent=None;self.quotes.clear();self.done={key:value for key,value in self.done.items() if key in self.duties and not self.duties[key].get('repeat_on_change',True)}
            return True
        return False


COMPILE += "\nFor independently sourced price floors, equality or total ranges, use money_bounds:[{scope:basket|item,basis:unit_price|line_payable|basket_payable,item:exact item key when item,unit:literal unit,quote:complete exact relation,lower:{value,strict:boolean},upper:{value,strict:boolean}}], omitting absent bounds. Item scope defaults to unit_price, line_payable requires explicit line-total source, and basket_payable requires actual whole-basket payable scope. Never disguise a lower bound as budget or a basket total as a per-item predicate. Approximate targets require money_uncertainty and a registered clarification; retain all independent hard bounds.\n"

class BasketFrontierAgent:
    def __init__(self,problem,telemetry=None):
        self.discovery_reads=0
        self.view=problem['environment']['policy_view'];self.binding=deepcopy(problem['environment']['binding']);self.request=str(self.view['query']);self.tools=self.view['tools'];self.maximum=int(self.view.get('max_steps',0));self.step=0;self.finished=False;self.messages=0;self.inferences=0;self.policy=InferenceModelPolicy();self.proxy=ProxyClient(timeout=45,max_retries=1);self.end=time.monotonic()+270;self.state=None;self.history=[];self.telemetry=telemetry;self.searches=set();self.checked={};self.questions=set();self.extractions=set();self.rejections=set();self.refinements=0;self.preference_fields={};self.last_effect='unknown';self.reconfirm=set();self.delivered=set();self.search_epoch=None;self.cart_plan=None;self.duty_failures={}

    def emit(self,event,**values):
        if event in ('blocked','episode') and getattr(self,'route_stop',None):values['reason']=str(values.get('reason','stopped'))+'; '+self.route_stop
        if event in ('blocked','episode'):values['stage']=values.get('stage') if values.get('stage') in STOP_STAGES else self.stop_stage(str(values.get('reason','')))
        row={'event':event,'family':BUILD_FAMILY,'implementation':IMPLEMENTATION_ID,**values}
        if self.telemetry is not None:self.telemetry.append(row)
        else:print(json.dumps({'oro_telemetry':row},default=str),file=sys.stderr)

    def stop_stage(self,reason):
        """Which operation stopped: the reason is one of this engine's fixed stop strings."""
        if self.state is None:return 'extraction' if getattr(self,'key_spent',False) or not getattr(self,'answered',False) else 'coverage' if 'coverage' in reason else 'compile'
        for stage,cues in (('extraction',('exhausted','inference')),('coverage',('monetary','opening','coverage')),('dispatch',('procedure','consent','cart','purchase','order','dispatch')),('post_observation',('unavailable','unchanged','valid through','duties','shopper update'))):
            if any(cue in reason for cue in cues):return stage
        return 'selection'

    @staticmethod
    def spent_key(status,detail):
        """Only a definitive key-limit / insufficient-credit answer exhausts the key."""
        text=str(detail if isinstance(detail,str) else json.dumps(detail,default=str)).casefold()
        if status==403:return 'key limit exceeded' in text
        return status==402 and any(cue in text for cue in ('insufficient credits','requires more credits'))

    def infer(self,purpose,data,validator=None):
        if getattr(self,'key_spent',False):raise ValueError('inference key definitively exhausted')
        prompt=COMPILE if purpose=='compile' else RELATE if purpose=='relate' else REPLY
        shape=hashlib.sha256(stable((purpose,sorted(data),tuple((t['function']['name'],sorted(t['function'].get('parameters',{}).get('properties',{}))) for t in self.tools))).encode()).hexdigest()
        role='preference' if purpose=='reply' and data.get('kind')=='preference' else purpose
        models=self.policy.candidates(role,shape,self.maximum-self.step<=3 or self.end-time.monotonic()<45)
        messages=[{'role':'system','content':prompt},{'role':'user','content':stable(data)}]
        last='no compatible model';self.last_infer_attempts=0
        if not models and self.policy.pin==self.policy.SPECIALIST and self.policy.specialized>=2:
            self.route_stop='explicit_sonnet_pin_attempt_cap'
            last='two permitted Sonnet attempts are exhausted for the explicit pin'
            self.emit('inference_route_unavailable',purpose=purpose,reason_code='explicit_sonnet_pin_attempt_cap')
        attempts=list(models[:2])
        # A compile answer that arrived but failed to parse or validate is
        # repaired by the same model first; a provider or transport failure,
        # or a failed same-model repair, falls back to the other model.
        basis=None;basis_model=None;cited=[];same_model_repaired=False;position=0;citation=None
        while position<len(attempts):
            model=attempts[position];position+=1;delivered=False
            if self.inferences>=80 or self.end-time.monotonic()<8:break
            if model not in self.policy.candidates(role,shape,self.maximum-self.step<=3 or self.end-time.monotonic()<45):continue
            self.inferences+=1;self.last_infer_attempts+=1
            if model==self.policy.SPECIALIST:self.policy.specialized+=1
            request=self.policy.pack(model,messages,5000 if purpose=='compile' else 1800);body=None;explicit=False
            saved_timeout=getattr(self.proxy,'timeout',None)
            self.proxy.timeout=min(45,max(.1,self.end-time.monotonic()-8))
            try:
                verbose=getattr(self.proxy,'post_verbose',None)
                if callable(verbose):
                    transport=verbose('/inference/chat/completions',json_data=request);body=getattr(transport,'data',None);error=getattr(transport,'error',None)
                else:body=self.proxy.post('/inference/chat/completions',json_data=request);error=None
                err=body.get('error',{}) if isinstance(body,dict) else {};status=err.get('code') if isinstance(err,dict) else None
                if error is not None or err:
                    if status is None and isinstance(error,dict):status=error.get('status')
                    if isinstance(status,str) and status.isdigit():status=int(status)
                    explicit=type(status) is int and 400<=status<600
                    if self.spent_key(status,error.get('body') if isinstance(error,dict) else err):
                        # No other model or retry can run on an exhausted key.
                        self.key_spent=True;self.route_stop='inference_key_exhausted';last='inference key definitively exhausted'
                        break
                    if status in (400,422):self.policy.bad_shapes.add((model,shape))
                    raise ValueError('provider result is not successful')
                self.answered=True
                previous=complete_object_content(body)
                # Only a complete answer earns the same-model repair: its content
                # failed to parse as JSON or failed validation. A cut, filtered,
                # refused, errored or thinking answer is a provider failure.
                try:answer=self.policy.unpack(previous,model)
                except json.JSONDecodeError:
                    delivered=True;raise
                delivered=True
                # The same-model repair was given its previous output and asked to
                # change only the cited cells; a fallback model compiles afresh and
                # is validated in full like any first answer.
                if purpose=='compile' and basis is not None and cited and model==basis_model:
                    tools=[row['function'] for row in self.tools]
                    if repair_projection(answer,self.request,tools,cited)!=repair_projection(basis,self.request,tools,cited):
                        raise ValueError('the repair changed a field that was not cited; return the previous output with only the cited field repaired')
                if purpose=='compile':basis=answer;basis_model=model
                if validator:validator(answer)
                return answer
            except (ValueError,TypeError,KeyError,IndexError,AttributeError) as exc:
                last=str(exc);repair={'detail':last[:1200],'instruction':'Repair this sourced obligation without dropping uncertainty or a hard clause.'}
                if purpose=='compile':
                    if isinstance(exc,CellDebt):
                        cited.append(list(exc.path))
                        repair['field']='.'.join(str(step) for step in exc.path);repair['field_path']=list(exc.path)
                        if exc.value is not MISSING:repair['value']=exc.value
                        if exc.source is not None:repair['source_span']=exc.source
                    if basis is not None:
                        repair['previous_output']=basis
                        repair['instruction']='Return the complete previous_output again with only the cited field repaired from its source span. Keep every other field exactly as it was; do not drop or add any requirement.'
                    if hasattr(exc,'spending_diagnostic'):repair['spending_diagnostic']=exc.spending_diagnostic
                    if isinstance(exc,CellDebt):citation=deepcopy(repair)
                    if delivered and not same_model_repaired:same_model_repaired=True;attempts.insert(position,model)
                    # A same-model repair that failed without naming a cell leaves
                    # the earlier cited cell outstanding: the fallback model gets
                    # that citation and its basis, not an uncited failure.
                    elif citation is not None and not isinstance(exc,CellDebt) and position<len(attempts) and attempts[position]!=model:repair=deepcopy(citation)
                messages[-1]={'role':'user','content':stable({**data,'repair':repair})}
            finally:
                self.proxy.timeout=saved_timeout
                self.emit('inference',purpose=purpose,model=model,thinking_requested=False,**self.policy.account(body,body is not None,explicit))
        raise ValueError('bounded inference unresolved: '+last)

    def observed_route(self,action,mapping,missing,raw):
        """The observation itself locates an unbound rows path or opened-listing id.

        A rows path is the one top-level collection whose every row holds each
        declared row coordinate with its native type; an opened listing's id
        is the one top-level value equal to the requested id. Anything else
        stays unbound.
        """
        found=[]
        if missing==[['rows']]:
            if not isinstance(mapping.get('id'),list) or not isinstance(mapping.get('price'),list):return None
            def witnessed(rows):
                for row in rows:
                    for field in ('id','title','price'):
                        if field not in mapping:continue
                        v=path_read(row,mapping[field])
                        if v is MISSING or field!='price' and (type(v) not in (str,int) or v=='') or field=='price' and (type(v) is bool or dec(v) is None):return False
                return True
            found=[key for key,value in raw.items() if isinstance(value,list) and value and all(isinstance(row,dict) for row in value) and witnessed(value)]
        elif missing==[['id']] and action['role'] in ('detail','offer') and mapping.get('rows') in (None,[]):
            expected=path_read(action.get('args',{}),action.get('slots',{}).get('id'))
            if type(expected) in (str,int) and str(expected):found=[key for key,value in raw.items() if type(value) in (str,int) and str(value)==str(expected)]
        return {**deepcopy(mapping),missing[0][0]:[found[0]]} if len(found)==1 else None

    def rebind_observed_records(self,action,raw,source):
        if action.get('role') not in ('search','detail','offer') or not isinstance(raw,dict) or raw.get('error') is not None:return action
        mapping=action.get('records')
        if not isinstance(mapping,dict) or not mapping:return action
        value=path_read(raw,mapping.get('rows',[]));rows=[value] if isinstance(value,dict) else value if isinstance(value,list) else []
        missing=[['rows']] if value is MISSING else []
        names=('id','title','price','unit','stock')
        for field in names:
            if isinstance(mapping.get(field),list) and rows and any(isinstance(r,dict) and path_read(r,mapping[field]) is MISSING for r in rows):missing.append([field])
        variants=mapping.get('variants')
        if isinstance(variants,dict):
            records=[path_read(r,variants.get('rows'),[]) for r in rows if isinstance(r,dict)]
            child_rows=[c for group in records for c in group if isinstance(c,dict)] if all(isinstance(group,list) for group in records) else []
            for field in names:
                if isinstance(variants.get(field),list) and child_rows and any(path_read(r,variants[field]) is MISSING for r in child_rows):missing.append(['variants',field])
        if not missing:return action
        # An observation with no listed record cannot witness a rows path, so
        # it spends no binding attempt.
        if missing==[['rows']] and not any(isinstance(value,list) and value and all(isinstance(row,dict) for row in value) for value in raw.values()):return action
        if not hasattr(self,'binding_attempts'):self.binding_attempts=set();self.bound_extractions={}
        identity=stable((action['tool'],action['role'],mapping,sorted(raw)))
        if identity in self.binding_attempts:return action
        self.binding_attempts.add(identity)
        def validate(output):
            proof=output.get('record_binding',{});proposed=proof.get('records')
            if proof.get('source')!=source or proof.get('tool')!=action['tool'] or proof.get('role')!=action['role'] or not isinstance(proposed,dict):raise ValueError('unbound observed record proposal')
            retained=deepcopy(proposed);changed=False
            for entry in missing:
                route=path_read(proposed,entry);prior=path_read(mapping,entry)
                if route is MISSING or not isinstance(route,list) or any(type(k) not in (str,int) for k in route):raise ValueError('unobserved record route')
                if route!=prior:
                    tokens=set(re.findall(r'[a-z]+',str(route[-1]).lower())) if route else set()
                    field=entry[-1]
                    if field in ('id','sku','title','price','stock') and field not in tokens:raise ValueError('record role is not present at this source coordinate')
                    if field=='unit' and not tokens&{'unit','currency'}:raise ValueError('literal monetary unit role is not observed')
                changed|=route!=prior;path_write(retained,entry,prior)
            if retained!=mapping or not changed:raise ValueError('record repair is not limited to missing paths')
            products=path_read(raw,proposed.get('rows',[]));products=[products] if isinstance(products,dict) else products
            if not isinstance(products,list) or not products or not all(isinstance(row,dict) for row in products):raise ValueError('record rows have no actual witness')
            for entry in missing:
                owner=proposed.get('variants') if entry[0]=='variants' else proposed
                actual=products
                if entry[0]=='variants':
                    groups=[path_read(r,owner.get('rows'),[]) for r in products]
                    if not all(isinstance(g,list) for g in groups):raise ValueError('variant rows are not observed')
                    actual=[r for g in groups for r in g if isinstance(r,dict)]
                if not actual:raise ValueError('empty record repair witness')
                field=entry[-1]
                if field=='rows':continue
                for row in actual:
                    v=path_read(row,owner[field])
                    prior_owner=mapping.get('variants') if entry[0]=='variants' else mapping
                    previous=path_read(row,prior_owner[field])
                    if previous is not MISSING and stable(previous)!=stable(v):raise ValueError('record repair changed a present source coordinate')
                    good=v is not MISSING
                    if field in ('id','sku','title','unit'):good&=type(v) in (str,int) and v!=''
                    if field=='price':good&=type(v) is not bool and dec(v) is not None
                    if field=='stock':good&=type(v) is bool or dec(v) is not None and dec(v)>=0
                    if field=='attributes':good&=isinstance(v,dict)
                    if not good:raise ValueError('source record coordinate type mismatch')
            expected=path_read(action.get('args',{}),action.get('slots',{}).get('id'))
            if action['role'] in ('detail','offer') and expected is not MISSING and any(str(path_read(p,proposed.get('id')))!=str(expected) for p in products):raise ValueError('source record identity changed')
            return proposed
        try:
            output=self.infer('relate',{'source':source,'observation':raw,'items':self.state.items,'predicates':self.state.rules,'record_binding_request':{'tool':action['tool'],'role':action['role'],'records':mapping,'missing':missing}},validator=validate)
            accepted=validate(output)
        except (ValueError,TypeError,KeyError):
            if getattr(self,'route_stop',None) or self.policy.pin in self.policy.disabled or set(self.policy.OPENROUTER_CONTROLS)<=self.policy.disabled:raise
            located=self.observed_route(action,mapping,missing,raw)
            if located is None:self.emit('record_routes_unresolved',source=source,role=action['role']);return action
            for native in self.state.actions:
                if native['role']==action['role'] and native['tool']==action['tool'] and native.get('records')==mapping:native['records']=deepcopy(located)
            self.emit('record_routes_observed',source=source,role=action['role'],paths=missing)
            return {**deepcopy(action),'records':located}
        for native in self.state.actions:
            if native['role']==action['role'] and native['tool']==action['tool'] and native.get('records')==mapping:native['records']=deepcopy(accepted)
        self.bound_extractions[source]=output
        self.emit('record_routes_repaired',source=source,role=action['role'],paths=missing)
        return {**deepcopy(action),'records':deepcopy(accepted)}

    def call(self,action,concrete,terminal=False):
        if self.finished or self.step>=self.maximum or self.end-time.monotonic()<2 or not concrete or not self.state.valid(concrete):raise ValueError('action is unavailable')
        effect=self.state.effect(concrete)
        if effect=='unknown':raise ValueError('a tool with an undeclared compound effect is never dispatched')
        if effect=='cart':
            if self.cart_plan is None or any(self.phase(d)=='before_cart' and self.state.done.get(name)!=self.state.signature(self.cart_plan) for name,d in self.state.duties.items()):raise ValueError('before-cart authorization is unresolved')
        if effect=='terminal' and (not terminal or action['role'] not in ('purchase','decline')) or effect=='cart' and action['role'] not in ('cart_add','cart_remove') or action['role']=='message' and effect!='message':raise ValueError('effect cannot be relabelled')
        if effect=='message' and self.state.question_limit and self.messages>=self.state.question_limit['value']:raise ValueError('shopper allowance exhausted')
        if not hasattr(self,'unchanged_reads'):self.unchanged_reads={};self.mutation_generation=0
        if action['role'] in ('cart_add','cart_remove'):self.mutation_generation+=1
        envelope={**self.binding,'step':self.step+1,'action':{'name':concrete['tool'],'args':deepcopy(concrete['args'])}};accepted=None
        timeout_before=getattr(self.proxy,'timeout',None)
        for attempt in range(2):
            if self.end-time.monotonic()<=2:break
            sleep=getattr(time,'sleep',None)
            if attempt and callable(sleep) and self.end-time.monotonic()>3:sleep(min(.05,max(0,self.end-time.monotonic()-3)))
            if self.end-time.monotonic()<=2:break
            self.proxy.timeout=min(20,max(.1,self.end-time.monotonic()-1))
            try:
                verbose=getattr(self.proxy,'post_verbose',None)
                if callable(verbose):transport=verbose('/environment/call',json_data=deepcopy(envelope));body=getattr(transport,'data',None);error=getattr(transport,'error',None)
                else:body=self.proxy.post('/environment/call',json_data=deepcopy(envelope));error=None
            finally:self.proxy.timeout=timeout_before
            if error is not None or not isinstance(body,dict) or 'observation' not in body or type(body.get('finished')) is not bool:continue
            if 'step' in body and (type(body['step']) is not int or body['step']!=envelope['step']):continue
            nested=body.get('binding',{})
            if not isinstance(nested,dict) or any(k in body and body[k]!=v or k in nested and nested[k]!=v for k,v in self.binding.items()):continue
            accepted=body;break
        if accepted is None:raise ValueError('delivery unknown; alternative dispatch forbidden')
        self.step+=1;self.finished=accepted['finished'];self.messages+=effect=='message';spec=self.rebind_observed_records({**deepcopy(action),**concrete},accepted['observation'],str(self.step));seen=self.state.ingest(spec,accepted['observation'],self.step)
        intended=action.get('_lines')
        measuring_current=action.get('role')=='cart_view' and intended and not self.state.cart_dirty and self.state.cart==self.state.physical(intended)
        if action.get('payable') and intended and (action.get('role')=='quote' or measuring_current):
            fingerprint=self.state.signature(action['_lines']);version=(fingerprint,self.state.revision)
            quote=self.state.quotes.get(fingerprint)
            if quote and quote['source']==str(self.step):self.state.failed_measurements.pop(version,None)
            else:
                self.state.failed_measurements[version]=self.state.failed_measurements.get(version,0)+1
                if self.state.failed_measurements[version]>=2:
                    self.state.exhausted_quotes[fingerprint]=self.state.revision
                    self.emit('cost_comparison_unresolved',reason='the unchanged selection returned two unusable payable observations')
        if action['role']=='cart_view':
            read_key=stable((concrete,self.state.epoch,self.state.revision,self.mutation_generation,accepted['observation']))
            self.unchanged_reads[read_key]=self.unchanged_reads.get(read_key,0)+1
            if self.unchanged_reads[read_key]>2:
                self.emit('blocked',reason='unchanged read cannot resolve its outstanding dependency')
                raise ValueError('bounded unchanged read debt')
        self.history.append({'role':'assistant','content':'','tool_call':{'id':f'frontier-{self.step}','type':'function','function':{'name':concrete['tool'],'arguments':stable(concrete['args'])}},'environment_result':accepted})
        contract=action.get('result_contract',{});refusal=path_read(accepted['observation'],contract.get('refusal_path'));error=accepted['observation'].get('error') if isinstance(accepted['observation'],dict) else None
        rejected=refusal is not MISSING and refusal not in (None,False,'',[]) or nonexecution_result(contract,self.state.tools[action['tool']].get('description',''),accepted['observation']) or error is not None and accepted['observation'].get('recoverable') is True
        self.last_effect='terminal' if self.finished else 'rejected' if rejected else 'unknown' if effect=='terminal' else 'observed'
        self.emit('action_outcome',effect=self.last_effect,terminal=self.finished)
        if not self.finished:
            shopper=path_read(accepted['observation'],contract.get('shopper_path'))
            if isinstance(shopper,list) and all(isinstance(s,str) for s in shopper):shopper='\n'.join(shopper)
            if isinstance(shopper,str) and shopper and stable((action['tool'],shopper)) not in self.delivered:
                self.delivered.add(stable((action['tool'],shopper)));source=str(self.step)+':shopper';self.state.journal[source]={'role':'message','observation':shopper,'step':self.step,'parent':str(self.step),'path':contract['shopper_path']}
                self.interpret_reply(shopper,'event','Interpret these delivered shopper instructions, without requesting consent.',source)
        if not self.finished and action['role']=='search' and action.get('current_records'):
            for key in seen[:8]:self.describe_offer(key)
        return accepted

    def describe_offer(self,key):
        offer=self.state.offers[key];marker=(key,offer['stamp'],self.state.epoch)
        if marker in self.extractions or not offer['ready']:return False
        self.extractions.add(marker)
        try:interpretation=getattr(self,'bound_extractions',{}).pop(offer['source'],None) or self.infer('relate',{'source':offer['source'],'observation':offer['raw'],'items':self.state.items,'predicates':self.state.rules,'store_profile':self.state.profile()},validator=relation_object)
        except (ValueError,TypeError,KeyError,AttributeError):
            self.state.read_failures.add(key);offer['ready']=False
            if not hasattr(self,'read_failure_versions'):self.read_failure_versions={}
            self.read_failure_versions[key]=(offer['stamp'],self.state.epoch,self.state.revision)
            self.emit('interpretation_unresolved',id_hash=hashlib.sha256(stable(key).encode()).hexdigest());return False
        self.state.relate(interpretation,offer['source']);return True

    def read(self,key,item):
        if not hasattr(self,'record_reads'):self.record_reads={}
        stamp=stable((key,self.state.epoch,self.state.offers[key]['stamp']))
        record=self.state.offers[key];incomplete=not record['ready'] or record['price'] is None or not record['currency'] or record['stock'] is None
        if incomplete and self.record_reads.get(stamp,0)>=2:
            self.state.read_failures.add(key)
            if not hasattr(self,'read_failure_versions'):self.read_failure_versions={}
            self.read_failure_versions[key]=(record['stamp'],self.state.epoch,self.state.revision)
            self.emit('local_record_exhausted',id_hash=hashlib.sha256(stable(key).encode()).hexdigest());return False
        if incomplete:self.record_reads[stamp]=self.record_reads.get(stamp,0)+1
        previous=getattr(self,'read_failure_versions',{}).get(key)
        if previous is not None and previous!=(record['stamp'],self.state.epoch,self.state.revision):
            self.state.read_failures.discard(key)
        action=self.state.action('detail',item) or self.state.action('offer',item)
        if action is None:action=next((a for a in self.state.actions if a['role']=='search' and a.get('current_records')),None)
        concrete=self.state.concrete(action,offer=self.state.offers[key])
        if not concrete or key in self.state.read_failures:return False
        result=self.call(action,concrete)
        if not result['finished']:
            opened=[candidate for candidate,offer in self.state.offers.items() if offer['source']==str(self.step) and offer['ready'] and not offer['parent']]
            for candidate in opened[:16]:self.describe_offer(candidate)
        return True

    def allowance(self,reserve=True):
        required=sum(d['kind']=='approval' and key not in self.state.done for key,d in self.state.duties.items()) if reserve else 0
        return (self.state.question_limit['value']-self.messages if self.state.question_limit else 1000)-required

    def resolve_open_arguments(self,proposal):
        entry=self.state.journal.get(proposal['source'],{});source=scalar_reply(entry.get('observation'))
        cells=proposal.get('open_arguments',[])
        if not source or not cells or any(not in_source(c.get('quote'),source) for c in cells):return False
        finish=2+2*len(self.state.items)+sum(k not in self.state.done for k in self.state.duties)
        if self.maximum-self.step<=finish or self.allowance()<=0:return False
        question='Do you withdraw only exact unresolved selection cells '+', '.join(stable(c['quote']) for c in cells)+' from '+stable(source)+'? Earlier requirements stay. Not a meaning question or purchase permission.'
        action=self.state.action('message');concrete=self.state.concrete(action,text=question)
        if not concrete:return False
        epoch=self.state.epoch
        proposal['withdrawal_binding']={'question':question,'source':proposal['source'],'cells':deepcopy(cells),'epoch':epoch}
        result=self.call(action,concrete)
        if result['finished'] or self.state.epoch!=epoch:return False
        statement=scalar_reply(result['observation'])
        vote=plain_boolean(message_value(result['observation']))
        if vote is False or response_polarity(statement or '') is False:vote=False
        # Scope ownership comes from this same exact-object withdrawal call,
        # never from a generic meaning question elsewhere in the journal.
        whole_object=re.fullmatch(r'\s*(?:Please\s+)?(?:drop|withdraw|remove)\s+([\"\'])'+re.escape(source)+r'\1[.!]?\s*',statement or '',re.I|re.S)
        natural=re.fullmatch(r'\s*(?:yes[, ]+)?(?:please )?(?:ignore|drop|remove|withdraw) (?:that|the quoted|this) (word|phrase|argument|requirement)(?:\s+and\s+(.+?))?[.!]?\s*',statement or '',re.I)
        scoped=natural and len(cells)==1 and (natural[1].casefold()!='word' or re.fullmatch(r'[^\W\d_]+',cells[0]['quote'])) and (not natural[2] or selection_cell(natural[2].strip(' .!'),True) is not None)
        if vote is None and (explicit_scope_readback(statement) or whole_object or scoped or remark_only(statement)):vote=True
        if vote is not True:
            answer_source=str(self.step);record=self.state.journal[answer_source]
            record.update(question=question,question_kind='need_detail',items=deepcopy(entry.get('items')),text=scalar_reply(result['observation']))
            self.interpret_reply(message_value(result['observation']),'need_detail',question,answer_source)
            self.state.retain_instruction(answer_source)
            proof=self.state.instruction_coverage.setdefault(proposal['source'],{'witnesses':[]})
            for cell in cells:
                for name,rule in self.state.rules.items():
                    if rule.get('source')==answer_source and rule.get('op')=='eq' and rule.get('hard',True) and str(rule.get('item')) in (entry.get('items') or []) and self.state.entailed_rule(name) is True and isinstance(rule.get('value'),str) and words(cell['quote'])==words(rule['value']):
                        proof.setdefault('bound_arguments',[]).append(cell['quote'])
            self.state.retain_instruction(proposal['source'])
            if self.state.epoch==epoch or any(p.get('source') in {proposal['source'],answer_source} for p in self.state.pending):return False
            self.reopen_consent();self.emit('selection_cells_bound',source=proposal['source'],answer_source=answer_source,purchase_authority=False)
            return True
        self.state.instruction_coverage.setdefault(proposal['source'],{'witnesses':[]}).setdefault('attitudes_confirmed',[]).extend(m[0].strip(' .!;,:—–-') for m in re.finditer(r'[^.!?;\n,:…—–]+(?:[!?])?',source) if selection_cell(m[0].strip(),entry.get('vote')) is not None)
        self.state.instruction_coverage.setdefault(proposal['source'],{'witnesses':[]}).setdefault('withdrawn_clauses',[]).extend(c['quote'] for c in cells)
        proof=self.state.instruction_coverage[proposal['source']]
        # Withdrawing a subtracted value empties exactly its own shell cells.
        proof.setdefault('emptied_cells',[]).extend(x for c in cells for x in [c.get('emptied')]+c.get('emptied_with',[]) if x)
        pieces=[m[0].strip(' .!;,:…—–-') for m in re.finditer(r'[^.!?;\n,:…—–]+(?:[!?])?',source) if m[0].strip()]
        if all(selection_cell(part,entry.get('vote')) is not None or part in proof['withdrawn_clauses'] or part in proof['emptied_cells'] for part in pieces):proof.setdefault('attitudes_confirmed',[]).append(source.strip(' .!;,:…—–-'))
        self.state.retain_instruction(proposal['source'])
        self.state.quotes.clear();self.reopen_consent()
        prior=entry.get('selection_event',{})
        if entry.get('vote') is False and entry.get('bound_direction') is False and prior.get('lines'):self.state.declined_selections.add(self.state.signature(prior['lines']))
        self.state.done={k:v for k,v in self.state.done.items() if not self.state.duties[k].get('repeat_on_change',True)}
        self.emit('selection_cells_withdrawn',source=proposal['source'],answer_source=str(self.step),purchase_authority=False)
        return True

    def settle_monetary_gap(self,gap):
        if gap.get('attempted'):return False
        gap['attempted']=True
        due=[d for name,d in self.state.duties.items() if name not in self.state.done]
        finish=2+len(self.state.items)+len(due)+int(self.state.action('quote') is not None)
        if self.state.plan.get('requires_cart'):finish+=1+len(self.state.items)+len(self.state.cart or [])
        if self.maximum-self.step<=finish+1 or self.allowance()<=0:return False
        question='Please clarify the exact monetary requirement '+stable(gap['quote'])+': state its direction and complete comparison, all amounts and literal units, including whether it is a lower limit, upper limit, equality, range or approximate target. A target alone is not a hard ceiling. An intended correction must say Replace '+stable(gap['quote'])+' with the complete new monetary requirement. Other requirements remain. This is not permission to order.'
        action=self.state.action('message');concrete=self.state.concrete(action,text=question)
        if not concrete:return False
        gap['registered']={'question':question,'origin':gap['source'],'epoch':self.state.epoch,'budget':deepcopy(self.state.budget)}
        result=self.call(action,concrete)
        if result['finished']:return False
        source=str(self.step);raw=scalar_reply(result['observation']);registration=gap['registered']
        if not raw or registration['epoch']!=self.state.epoch or registration['budget']!=self.state.budget:return False
        answer=raw.strip();replacement=re.fullmatch(r'\s*Replace\s+["\']'+re.escape(gap['quote'])+r'["\']\s+with\s+(.+)',answer,re.I|re.S)
        if replacement:answer=replacement[1].strip()
        origin_text=self.request if gap['source']=='query' else scalar_reply(self.state.journal.get(gap['source'],{}).get('observation')) or ''
        upper_direction=has_upper_money_direction(monetary_spelling(gap['quote'],gap['original']['unit'],grouping=True),gap['original']['value'],gap['original']['unit'],self.state.plan)
        forbidden=re.search(r'(?<![\w])(?:>=|[>≥=])|\b(?:at least|minimum|lower limit|floor|exactly|equals?(?: to)?|between|range|around|approximately|about|roughly|ideally|target)\b',gap['quote'],re.I)
        try:money_operator(origin_text,gap['original']['value'],gap['original']['unit'],self.state.plan)
        except ValueError:forbidden=True
        monetary_cells=gap['quote'].strip().split(',')
        approximate_source=monetary_cells[-1].strip() if all(selection_cell(cell,True) is not None for cell in monetary_cells[:-1]) else gap['quote'].strip()
        approximate=bool(re.fullmatch(r'(?:(?:my|the) (?:budget|target) (?:is )?)?(?:around|approximately|about|roughly)\s+[0-9]+(?:\.[0-9]+)?\s+'+re.escape(gap['original']['unit'])+r'[.!]?',approximate_source,re.I))
        currency=gap['original']['unit']
        source_interval=declared_money_interval(gap['quote'],currency)
        reply_interval=declared_money_interval(answer,currency)
        if reply_interval is None and approximate and replacement is None and gap['single_operand']:
            # A roughly-stated source made precise by one natural ceiling answer.
            reply_interval=natural_ceiling(answer,currency)
        faithful=source_interval is not None and reply_interval==source_interval
        if source_interval and replacement is None and not approximate and not faithful:return False
        # An unparsed single-operand ceiling source may be made precise by a
        # natural registered answer on the same amount and unit; a strict
        # source word cannot be widened and lower/equality/range never fits.
        ceiling=natural_ceiling(answer,currency) if source_interval is None and replacement is None and not approximate and gap['single_operand'] else None
        if ceiling:
            spelled=gap['quote'].casefold()
            lower=re.search(r'\b(?:at least|(?<!no )(?<!not )more than|no less than|not less than|or more|minimum|min|floor|over|above|exceed\w*|exactly|equal\w*|same as|precisely|between|around|approximately|about|roughly|ideally|target)\b|[>≥=]',spelled)
            strict_word=re.search(r'\b(?:under|below|less than|lower than|beneath|strictly)\b',spelled)
            # Positive, non-negated upper evidence must already be in the source.
            tokens=re.findall(r"[a-z']+",re.sub(r'\b(?:no|not) more than\b|\bnot to exceed\b',' ',spelled))
            ceiling_word=upper_direction or re.search(r'\b(?:under|below|less than|lower than|beneath|at most|no more than|not more than|up to|within|cap|capped|ceiling|limit|maximum|max)\b',spelled)
            if lower or {'not','never','no',"isn't",'without'}&set(tokens) or not ceiling_word or forbidden is True and not strict_word or strict_word and not ceiling['upper']['strict'] or dec(ceiling['upper']['value'])!=dec(gap['original']['value']):ceiling=None
        if ceiling:reply_interval=ceiling;faithful=True
        if (not gap['single_operand'] or not approximate and not upper_direction and (forbidden or not (registered_spending_slot(gap['quote'],gap['original']['value'],currency) or ordinary_spending_object(gap['quote'],gap['original']['value'],currency)))) and not (replacement is not None or faithful):return False
        numbers=list(re.finditer(r'(?<![\w.])(\d+(?:\.\d+)?)\s+'+re.escape(currency)+r'(?!\w)',monetary_spelling(answer,currency)))
        interval=ceiling or reply_interval
        if interval and (replacement is not None or approximate or faithful) and not ceiling:
            self.state.money_bounds.append({'scope':'basket','unit':currency,'quote':answer,'source':source,**interval})
            self.state.budget=None
            exclusive=None
        elif not ceiling and len(numbers)!=1:return False
        amount=dec(ceiling['upper']['value']) if ceiling else dec(numbers[0][1])
        if ceiling:
            exclusive=ceiling['upper']['strict']
            self.state.budget={'value':str(amount),'unit':currency,'strict':exclusive,'quote':answer,'source':source}
        elif not (interval and (replacement is not None or approximate or faithful)):
            if replacement is None and amount!=dec(gap['original']['value']):return False
            if interval and set(interval)=={'upper'} and dec(interval['upper']['value'])==amount:
                exclusive=interval['upper']['strict']
            else:
                try:exclusive=money_operator(answer,amount,currency,self.state.plan)
                except ValueError:return False
                if exclusive is None or not spending_readback(answer,numbers[0][1],currency,exclusive):return False
            self.state.budget={'value':str(amount),'unit':currency,'strict':exclusive,'quote':answer,'source':source}
        self.state.pending=[row for row in self.state.pending if row is not gap]
        self.state.epoch+=1;self.state.consent=None;self.state.quotes.clear()
        self.state.done={name:value for name,value in self.state.done.items() if not self.state.duties[name].get('repeat_on_change',True)}
        self.state.journal[source].update(question_kind='money_scope',question=question,monetary_witness=deepcopy(registration))
        if gap['source']!='query':
            self.state.instruction_coverage.setdefault(gap['source'],{'witnesses':[]}).setdefault('resolved_money_objects',[]).append(gap['quote'].strip(' ,.!;:-'))
            self.state.retain_instruction(gap['source'])
        self.emit('monetary_gap_closed',exclusive=exclusive,purchase_authority=False)
        return True

    def interpret_reply(self,response,kind,question,source):
        answer=self.infer('reply',{'kind':kind,'question':question,'reply':response,'current_requirements':self.state.rules,'budget':self.state.budget,'items':self.state.items,'selection_context':self.state.journal[source].get('selection_context'),'meaning_proposition':self.state.journal[source].get('meaning_binding')},validator=reply_object)
        if not isinstance(answer.get('reply',{}),dict) or not isinstance(answer.get('revisions',[]),list) or any(not isinstance(x,dict) for x in answer.get('revisions',[])):raise ValueError('malformed reply interpretation')
        changes=answer.get('revisions',[])
        literal_reply=scalar_reply(response)
        contradicted=[row for row in changes if isinstance(row.get('new_value',row.get('value')),dict) and str(row.get('target','')).startswith('predicate:') and reply_label_conflict(literal_reply,row['new_value'].get('op') if isinstance(row.get('new_value'),dict) else None,(row.get('new_value') or {}).get('value'))]
        if contradicted:
            # A relation the raw reply itself contradicts stays unresolved; nothing is bought on it.
            changes=[row for row in changes if row not in contradicted]
            self.state.pending.append({'target':'interpreted label contradicts the reply','detail':literal_reply,'clause':literal_reply,'quote':literal_reply,'source':source,'detail_only':True,'attempted':True})
        if changes:
            try:self.state.revise(changes,source)
            except ValueError:
                gap=None;literal=scalar_reply(response);partial=answer.get('money_uncertainty')
                if len(changes)==1 and changes[0].get('target')=='budget' and changes[0].get('explicit') is True and changes[0].get('op',changes[0].get('action','replace'))=='replace':
                    value=changes[0].get('new_value',changes[0].get('value'));quote=partial.get('quote') if isinstance(partial,dict) else None
                    if isinstance(value,dict) and dec(value.get('value')) is not None and isinstance(value.get('unit'),str) and value.get('unit') and in_source(quote,literal) and literal.count(quote)==1:
                        currency=value['unit'];pattern=r'(?<![\w.])(\d+(?:\.\d+)?)\s+'+re.escape(currency)+r'(?!\w)'
                        inside=list(re.finditer(pattern,quote));all_operands=list(re.finditer(pattern,literal))
                        try:financial_literal_coverage(literal,currency,self.state.plan)
                        except ValueError:inside=[]
                        if inside and len(inside)==len(all_operands) and any(dec(row[1])==dec(value['value']) for row in inside):gap={'target':'budget','monetary_gap':True,'quote':quote,'source':source,'original':deepcopy(value),'single_operand':len(inside)==1,'attempted':False}
                self.state.pending.append(gap if gap is not None else {'changes':deepcopy(changes),'source':source,'quote':literal,'attempted':False})
        for row in answer.get('unresolved',[]):
            if isinstance(row,dict) and in_source(row.get('quote'),response):self.state.pending.append({**row,'source':source,'attempted':False})
        if kind=='event':self.state.retain_instruction(source)
        return answer

    def ask(self,text,kind,lines=None,item=None,key=None,predicate=None,relation=None,duty=None,revision=None,opening=None):
        dimension_proof=None
        if kind=='meaning' and predicate in self.state.dimensions_unbound:
            offer=self.state.offers.get(key)
            if offer is None or text!=self.state.dimension_ownership_question(predicate,offer):return None
            dimension_proof=self.state.observed_dimension_proof(predicate,offer)
            if dimension_proof is None:return None
        scope=self.state.signature(lines) if lines else stable((self.state.epoch,key,self.state.offers[key]['stamp'] if key in self.state.offers else None,predicate,relation))
        marker=stable((text,kind,scope))
        if marker in self.questions or self.maximum-self.step<=1 or self.allowance(kind not in ('approval','procedure'))<=0:return None
        self.questions.add(marker);action=self.state.action('message')
        if duty and self.state.duties[duty].get('action'):
            fixed=self.state.duties[duty]['action'];action=next((a for a in self.state.actions if a['role']=='message' and a['tool']==fixed['tool']),None)
            if action:action={**action,'args':deepcopy(fixed['args'])}
        concrete=self.state.concrete(action,text=text)
        if not concrete:return None
        revision_bound=None
        if kind=='revision' and revision is not None:
            for change in revision.get('changes') or [revision]:
                value=change.get('new_value',change.get('proposed',change.get('value')));origin=revision.get('source') or change.get('source')
                if change.get('target')=='budget' and isinstance(value,dict) and origin in self.state.journal:
                    try:operator=money_operator(scalar_reply(self.state.journal[origin].get('observation')),value.get('value'),value.get('unit'),self.state.plan)
                    except ValueError:operator=None
                    if operator is not None:revision_bound={'amount':deepcopy(value.get('value')),'currency':value.get('unit'),'exclusive':operator,'origin':origin,'question':text,'epoch':self.state.epoch}
        before=self.state.epoch;result=self.call(action,concrete);response=message_value(result['observation'])
        if self.finished:return None
        if isinstance(response,dict) and response.get('error') is not None:
            self.questions.discard(marker)
            self.emit('local_message_error',kind=kind)
            return {'answer':None,'changed':False,'error':True,'source':str(self.step)}
        declaration=action.get('reply_contract')
        if declaration and isinstance(response,dict):
            paths=[declaration['path'],*declaration.get('metadata',[])]
            def covered(obj,prefix=()):return list(prefix) in paths or isinstance(obj,dict) and bool(obj) and all(covered(v,(*prefix,k)) for k,v in obj.items())
            if covered(response):response=path_read(response,declaration['path'],response)
        source=str(self.step);literal=plain_boolean(response);parsed=None
        self.state.journal[source]['question_kind']=kind
        self.state.journal[source]['question']=text
        if revision_bound is not None:self.state.journal[source]['budget_confirmation']=revision_bound
        if kind=='response_scope' and revision is not None:self.state.journal[source]['meaning_binding']=deepcopy(revision.get('meaning_binding'))
        if lines:
            self.state.journal[source]['payable'],self.state.journal[source]['unit']=self.state.price(lines,self.step)
            self.state.journal[source]['selection_event']={'signature':scope,'lines':deepcopy(lines),'epoch':before}
        self.state.journal[source]['items']=[str(item)] if item is not None else sorted({str(line['item']) for line in lines}) if lines else None
        self.state.journal[source]['text']=scalar_reply(response)
        self.state.journal[source]['selection_context']=stable({'question':text,'kind':kind,'items':self.state.journal[source]['items'],'lines':(self.state.journal[source].get('selection_event') or {}).get('lines'),'epoch':before,'selection':hashlib.sha256(scope.encode()).hexdigest(),'payable':self.state.journal[source].get('payable'),'unit':self.state.journal[source].get('unit'),'source':source})
        failed=False
        decided=whole_reply_decision(response) if kind=='approval' else None
        if decided is not None:literal=decided
        if decided is None and (literal is None or kind in ('approval','preference')):
            # A reply that cannot be interpreted grants nothing: it is never
            # consent, its duty stays pending, and the caller decides on one
            # code-bounded re-ask. No exception may end the episode here.
            try:parsed=self.interpret_reply(response,kind,text,source)
            except (ValueError,TypeError,KeyError,IndexError,AttributeError):
                parsed=None;failed=True
                self.emit('reply_interpretation_unresolved',kind=kind,model_attempts=getattr(self,'last_infer_attempts',0))
        proposition=parsed.get('reply',{}) if parsed else {};answer=None if failed else literal
        if parsed and in_source(proposition.get('quote'),response):
            model_answer={'yes':True,'no':False,'unknown':None}.get(proposition.get('answer'))
            answer=model_answer if literal is None or literal is model_answer else None
        actual=scalar_reply(response)
        overt=response_polarity(actual) if kind=='approval' else None
        if overt is not None and answer is not None and overt!=answer:answer=None
        self.state.journal[source]['direction_conflict']=overt is not None and answer is None and proposition.get('answer') in ('yes','no')
        self.state.journal[source]['untyped_decision']=not any(isinstance(row,dict) and 'response_to' in row for row in (parsed or {}).get('clauses',[]))
        source_words=words((actual or '').replace('’',"'"))
        self.state.journal[source]['source_rejection']=kind=='approval' and bool(re.match(r'^(?:(?:hmm|actually)[ ,—–]*)?(?:no|nope|nah|not (?:that|this) one)\b',source_words) or re.search(r"\b(?:leave|skip) (?:this|that|it)(?: one)?\b|\bpass on (?:that|this) one\b|\bsay no to (?:that|this)(?: one)?\b|\blet's not buy\b",source_words))
        self.state.journal[source]['source_direction']=overt
        self.state.journal[source]['vote']=answer
        if isinstance(response,dict) and len(response)!=1:answer=None;self.state.pending.append({'target':'compound reply','quote':stable(response),'attempted':True})
        if self.state.epoch!=before:answer=None
        if kind=='consent_scope':
            answer=literal
            if literal is None and proposition.get('quote')==actual and proposition.get('answer')=='yes' and actual and re.match(r'^\s*yes\b',actual,re.I) and re.search(r'\b(?:just|only)\s+(?:a\s+)?reminder\b|\bno (?:new|additional) (?:condition|requirement)\b',actual,re.I) and not re.search(r'\b(?:if|unless|but|except|provided)\b|\?',actual,re.I):answer=True
        if kind=='binding' and answer is not None:
            rule=self.state.rules[predicate];proposal=self.state.bindings.get((predicate,key,self.state.offers[key]['stamp'],self.state.epoch))
            if proposal:
                if answer:
                    rule.update(original_field=rule.get('original_field',rule['field']),field=proposal['field'],binding_source=source);self.state.epoch+=1;self.state.consent=None;self.state.quotes.clear()
                self.state.bindings.pop((predicate,key,self.state.offers[key]['stamp'],before),None)
        if kind=='revision' and revision is not None and answer is not None:
            if answer is False:self.state.pending=[x for x in self.state.pending if x is not revision]
            else:
                changes=revision.get('changes') or [{'target':revision['target'],'new_value':revision.get('proposed'),'op':'replace','explicit':True}]
                try:
                    self.state.revise([{**row,'quote':actual or scalar_reply(response)} for row in changes],source,confirmed=True)
                    origin=revision.get('source')
                    if origin and origin!=source:
                        record=self.state.instruction_coverage.setdefault(origin,{'witnesses':[]})
                        record.setdefault('changes',[]).extend(deepcopy(self.state.instruction_coverage.get(source,{}).get('changes',[])))
                        record['confirmed']=True
                        self.state.retain_instruction(origin)
                    self.state.pending=[x for x in self.state.pending if x is not revision]
                except (ValueError,KeyError):pass
        if kind=='execution_scope' and revision is not None and revision.get('task_pace'):
            answer=literal is True or bool(actual and proposition.get('quote')==actual and proposition.get('answer')=='yes' and re.search(r'\b(?:just|only)\s+(?:a\s+)?reminder\b|\bno (?:new|additional) (?:requirement|condition)\b',actual,re.I))
            if answer:self.state.pending=[row for row in self.state.pending if row is not revision];self.reopen_consent()
        if kind=='response_scope' and revision is not None and revision.get('response_scope') and not revision.get('material_cell') and (literal is True and not revision.get('opaque_role') or explicit_scope_readback(actual) or fresh_meaning_vote(parsed,actual,text,revision.get('meaning_binding',{}))) and revision.get('meaning_binding')==self.state.journal[source].get('meaning_binding'):
            binding=revision['meaning_binding'];previous=self.state.journal.get(revision.get('source'),{});selection=previous.get('selection_event',{})
            valid=binding.get('question')==text and binding.get('source')==revision.get('source') and binding.get('clause')==revision.get('clause') and binding.get('vote') is previous.get('vote') and selection.get('epoch')==self.state.epoch and selection.get('lines') and selection.get('signature')==self.state.signature(selection['lines']) and (previous.get('payable'),previous.get('unit'))==self.state.price(selection['lines'],self.step)
            if not valid:return None
            if explicit_scope_readback(actual) or fresh_meaning_vote(parsed,actual,text,binding):
                self.state.instruction_coverage.setdefault(source,{'witnesses':[]})['readback_confirmed']=True
                if fresh_meaning_vote(parsed,actual,text,binding):self.state.instruction_coverage.setdefault(source,{'witnesses':[]})['meaning_answer_witness']=actual
                self.state.instruction_coverage.setdefault(source,{'witnesses':[]}).setdefault('attitudes_confirmed',[]).extend(row['clause'] for row in self.state.pending if row.get('source')==source and row.get('instruction_residue'))
                self.state.retain_instruction(source,(parsed or {}).get('clauses'))
            origin=revision['source'];self.state.instruction_coverage.setdefault(origin,{'witnesses':[]}).setdefault('attitudes_confirmed',[]).append(revision['clause'])
            self.state.pending=[row for row in self.state.pending if row is not revision]
            self.state.retain_instruction(origin);self.reopen_consent()
            original=self.state.journal.get(origin,{})
            event=original.get('selection_event',{})
            if original.get('vote') is False and (original.get('bound_direction') is False or original.get('source_rejection') or original.get('untyped_decision')) and event.get('epoch')==self.state.epoch and event.get('lines') and event.get('signature')==self.state.signature(event['lines']) and original.get('payable') is not None and (original.get('payable'),original.get('unit'))==self.state.price(event['lines'],self.step):
                self.state.declined_selections.add(event['signature'])
            answer=True
        if revision is not None and (kind=='need_detail' or kind=='response_scope' and actual and in_source(revision.get('detail',revision.get('quote')),actual) and re.search(r'\b(?:withdraw|drop|remove|no longer require)\b',actual,re.I) and not re.search(r"\?|\b(?:do not|don.t|never|if|unless|maybe)\b",actual,re.I)):
            answer=None
            detail=revision.get('detail',revision.get('quote'))
            remarked=kind=='need_detail' and remark_only(actual)
            if actual and in_source(detail,actual) and re.search(r'\b(?:withdraw|drop|remove|no longer require)\b',actual,re.I) and not re.search(r"\?|\b(?:do not|don.t|never|if|unless|maybe)\b",actual,re.I) or remarked:
                original=scalar_reply(self.state.journal.get(revision['source'],{}).get('observation'))
                if original and in_source(original,actual):detail=original
                coverage=self.state.instruction_coverage.setdefault(source,{'witnesses':[]})
                coverage['withdrawn_detail']=detail
                if remarked:coverage['remark_disposition']=actual
                whole=re.search(r'(?:(?:please\s+)?(?:drop|withdraw|remove)|I\s+no\s+longer\s+require)\s+["\']'+re.escape(detail)+r'["\']',actual,re.I)
                if whole:coverage['withdrawal_span']=[whole.start(),whole.end()]
                selected_clause=revision.get('clause',revision.get('detail'))
                cue=re.search(r'\b(?:as long as|provided(?: that)?|only if|if|on condition that|only when)\s+(.+)',selected_clause,re.I)
                prefix=selected_clause[:cue.start()] if cue else ''
                owned_prefix=cue and cue[1].strip(' .!;,')==revision.get('detail') and all(selection_cell(match[0].strip(),self.state.journal.get(revision['source'],{}).get('vote')) is not None for match in re.finditer(r'[^.!?;\n,:…—–]+(?:[!?])?',prefix) if match[0].strip())
                if selected_clause==revision.get('detail') or owned_prefix:self.state.instruction_coverage.setdefault(revision['source'],{'witnesses':[]}).setdefault('withdrawn_clauses',[]).append(selected_clause)
                self.state.instruction_coverage.setdefault(revision['source'],{'witnesses':[]}).setdefault('withdrawn_clauses',[]).extend(row.get('clause',row.get('detail')) for row in self.state.pending if row.get('source')==revision['source'] and row.get('instruction_residue') and in_source(row.get('clause',row.get('detail')),detail))
                self.state.pending=[x for x in self.state.pending if x is not revision];self.state.retain_instruction(source,(parsed or {}).get('clauses'));self.state.retain_instruction(revision['source']);self.state.epoch+=1;self.state.consent=None;self.state.quotes.clear()
                self.state.done={k:v for k,v in self.state.done.items() if not self.state.duties[k].get('repeat_on_change',True)};answer=True
        if kind=='opening' and opening is not None and answer is not None:
            if answer is True:
                value=opening.get('predicate',{})
                if str(value.get('item')) not in self.state.items or value.get('op') not in ('eq','ne','lt','le','gt','ge','one_of') or not isinstance(value.get('field'),str) or 'value' not in value:return None
                name='opening:'+str(opening.get('key',len(self.state.rules)));self.state.rules[name]={**deepcopy(value),'key':name,'hard':True,'quote':opening['quote'],'source':source};self.state.epoch+=1;self.state.consent=None;self.state.quotes.clear()
        if kind in ('meaning','relation'):
            answer=literal
            if answer is None and predicate:
                offer=self.state.offers[key];rule=self.state.rules[predicate];expected=rule.get('value')
                if rule.get('reference'):
                    ref=rule['reference'];other=self.state.offers.get((str(ref['id']),str(ref.get('sku',''))));expected=self.state.value(other,ref['field'])[0] if other and other['ready'] else MISSING
                answer=explained_vote(response,{'yes':True,'no':False}.get(proposition.get('answer')),self.state.value(offer,rule['field'])[0],expected,rule['op'],proposition.get('quote'),text,rule['field'])
            if answer is not None:
                if predicate:
                    offer=self.state.offers[key];rule=self.state.rules[predicate]
                    if rule.get('reference'):
                        ref=rule['reference'];other=self.state.offers.get((str(ref['id']),str(ref.get('sku',''))))
                        if not other or not other['ready'] or self.state.value(other,ref['field'])[0] is MISSING:answer=None
                    if dimension_proof is not None:
                        if answer is True and dimension_proof==self.state.observed_dimension_proof(predicate,offer):self.state.dimension_owners[(str(rule['item']),key,offer['stamp'],predicate,self.state.epoch)]=dimension_proof
                        else:answer=None
                    if answer is not None:
                        if not hasattr(self.state,'instruction_coverage'):self.state.instruction_coverage={}
                        self.state.instruction_coverage.setdefault(source,{'witnesses':[]}).setdefault('facts',[]).append({'actual':self.state.value(offer,rule['field'])[0],'expected':rule.get('value'),'quote':actual if literal is not None else explanation_fragment(response,answer,self.state.value(offer,rule['field'])[0],expected,rule['op'],proposition.get('quote'),text,rule['field'])})
                        self.state.answers[(str(rule['item']),key,offer['stamp'],predicate,self.state.epoch)]=1 if answer else -1
                elif relation:
                    selected={str(line['item']):self.state.offers[(line['id'],line.get('sku',''))] for line in lines};a=selected[str(relation['left']['item'])];right=relation.get('right');ref=relation.get('reference');b=selected.get(str(right['item'])) if right else self.state.offers.get((str(ref['id']),str(ref.get('sku',''))))
                    if b:self.state.answers[stable((relation,a['key'],a['stamp'],b['key'],b['stamp'],self.state.epoch))]=1 if answer else -1
        if kind=='membership' and answer is not None and not self.state.offers[key]['parent']:self.state.members[(item,key,self.state.offers[key]['stamp'])]=answer
        if kind=='preference' and parsed:
            value=parsed.get('clarification',{});field=predicate
            if value.get('status')=='no_preference' and in_source(value.get('quote'),response):
                self.preference_fields[(item,field)]='no_preference'
                self.state.instruction_coverage.setdefault(source,{'witnesses':[]}).setdefault('no_preference',[]).append({'item':str(item),'field':field})
            elif value.get('status')=='answered' and in_source(value.get('quote'),response) and value.get('op') in ('eq','ne','lt','le','gt','ge','one_of') and 'value' in value and reply_label_conflict(scalar_reply(response),value['op'],value['value']):
                # The raw reply contradicts the label ("Neither steel nor aluminium"
                # labelled one_of): the label stays unresolved and buys nothing.
                self.preference_fields[(item,field)]='contradicted'
                self.state.pending.append({'target':'interpreted label contradicts the reply','detail':scalar_reply(response),'clause':scalar_reply(response),'quote':scalar_reply(response),'source':source,'detail_only':True,'attempted':True})
                self.emit('reply_label_contradicted',kind=kind)
            elif value.get('status')=='answered' and in_source(value.get('quote'),response) and value.get('op') in ('eq','ne','lt','le','gt','ge','one_of') and 'value' in value:
                name='preference:'+item+':'+field;self.state.rules[name]={'key':name,'item':item,'field':field,'op':value['op'],'value':deepcopy(value['value']),'unit':value.get('unit',''),'hard':value.get('hard',True),'quote':value['quote'],'source':source};self.preference_fields[(item,field)]='answered';self.state.epoch+=1;self.state.consent=None;self.state.quotes.clear()
                if value.get('hard',True) is not False:self.state.instruction_coverage.setdefault(source,{'witnesses':[]})['answered_clarification']={'quote':value['quote'],'rule':name}
        unrepresented=self.state.retain_instruction(source,(parsed or {}).get('clauses'))
        if self.state.epoch!=before and kind!='opening':answer=None
        if kind=='approval':
            conditional=actual and re.search(r'\b(?:if|unless|provided|except|but|must be|must not|as long as|only when|on condition)\b',re.sub(r'\bnot a problem\b','',actual,flags=re.I),re.I)
            question=actual and ('?' in actual or re.match(r'\s*(?:what|which|who|where|when|why|how)\b',actual,re.I))
            if unrepresented or question:answer=None
            if conditional and not unrepresented:conditional=False
            if conditional:
                amount,unit=self.state.price(lines,self.step)
                for op,num,money in re.findall(r'\b(under|below|less than|at most|no more than)\s+(\d+(?:\.\d+)?)\s+([^.!?;,]+)',actual,re.I):
                    if amount is not None and words(money.strip())==words(unit):
                        budget=self.state.budget
                        carried=self.state.epoch!=before and budget and budget.get('source')==source and words(budget['unit'])==words(unit) and dec(budget['value'])<=dec(num)
                        if carried:
                            if dec(budget['value'])==dec(num) and op.casefold() in ('under','below','less than'):budget['strict']=True
                        elif amount>dec(num) or amount==dec(num) and op.casefold() in ('under','below','less than'):self.state.pending.append({'target':'unmet consent condition','quote':actual,'attempted':True})
            if answer is False and self.state.epoch==before and not self.state.pending:
                self.state.declined_selections.add(self.state.signature(lines))
                return {'answer':False,'parsed':parsed,'response':response,'source':source,'changed':False,'refused':True}
            if answer is True and self.state.epoch==before and not self.state.pending:
                self.state.consent=self.state.signature(lines)
                if duty:self.state.done[duty]=self.state.consent
            elif (question or conditional) and scope not in self.reconfirm and not self.state.pending:
                self.reconfirm.add(scope)
                if conditional:
                    clarified=self.ask('You said '+stable(actual)+'. Is that only a reminder of the existing requirements, with no additional condition? If there is a new condition, state it. This answer does not authorize an order.','consent_scope',lines)
                    if clarified and clarified['answer'] is True:
                        self.questions.discard(marker)
                        return self.ask(text,kind,lines,duty=duty)
                    return {'answer':None,'parsed':parsed,'response':response,'source':source,'changed':False}
                return self.ask('The exact proposed order is '+self.describe(lines)+'. You said '+stable(actual)+'. May I buy this exact order only if all your stated requirements are satisfied?',kind,lines,duty=duty)
            elif answer is None and not failed and proposition.get('answer') not in ('yes','no') and not question and not conditional and scope not in self.reconfirm and self.state.epoch==before and approval_speech(actual) and not any(row.get('source')!=source for row in self.state.pending):
                # A reply made only of approval speech that the interpreter left
                # undecided is re-asked once in code with the exact proposal;
                # its own unrepresented-speech rows are superseded by that re-ask.
                self.state.pending=[row for row in self.state.pending if row.get('source')!=source]
                self.reconfirm.add(scope)
                return self.ask('The exact proposed order is '+self.describe(lines)+'. You said '+stable(actual)+'. May I buy this exact order only if all your stated requirements are satisfied?',kind,lines,duty=duty)
        if failed:answer=None
        return {'answer':answer,'parsed':parsed,'response':response,'source':source,'changed':self.state.epoch!=before,'interpretation_failed':failed,'marker':marker}

    def describe(self,lines):
        parts=[]
        for line in lines:
            offer=self.state.offers[(line['id'],line.get('sku',''))];parts.append(f"{line['quantity']} x {offer['title']} (ID {line['id']}"+(f", SKU {line['sku']}" if line.get('sku') else '')+')')
        amount,unit=self.state.price(lines,self.step)
        return ', '.join(parts)+(f'; final payable {amount} {unit}' if amount is not None else '; final payable remains unknown')

    def phase(self,duty):
        if duty.get('when'):return duty['when']
        quote=duty.get('quote','')
        if duty['kind']=='message' and re.search(r'\b(?:selected|chosen|picked)\b',quote,re.I):return 'after_selection'
        return 'before_buy' if duty['kind']=='approval' else 'before_search'

    def duty(self,name,lines):
        duty=self.state.duties[name]
        if any(dep not in self.state.done for dep in duty.get('depends_on',[])):return False
        if duty['kind']=='approval':
            text=duty.get('exact_text') or ('May I add this exact selection to the cart: ' if self.phase(duty)=='before_cart' else 'May I buy ')+self.describe(lines)+'?'
            result=self.ask(text,'approval',lines,duty=name)
            if self.phase(duty)=='before_cart':self.state.consent=None
            if result and result.get('interpretation_failed'):
                # One code-bounded re-ask within the message limit, and only while
                # a model attempt is still permitted (no cap, deadline or pin stop).
                failure=(name,self.state.signature(lines),'interpretation');self.duty_failures[failure]=self.duty_failures.get(failure,0)+1
                if self.duty_failures[failure]<2 and getattr(self,'last_infer_attempts',0)>0 and self.allowance(False)>0 and not getattr(self,'key_spent',False):
                    self.questions.discard(result.get('marker'));return True
                return False
            return bool(result and (result['answer'] is True or result['changed'] or result.get('refused') or any(not row.get('attempted') for row in self.state.pending)))
        concrete=deepcopy(duty['action'])
        if self.state.effect(concrete)=='message':
            action=next((a for a in self.state.actions if a['role']=='message' and a['tool']==concrete['tool']),None)
            text=duty.get('exact_text') or ('I selected '+self.describe(lines)+'.' if lines and self.phase(duty)!='before_search' else path_read(concrete['args'],(action or {}).get('slots',{}).get('message')))
            if not isinstance(text,str):return False
            result=self.ask(text,'procedure' if duty.get('expects_reply') else 'information',lines,duty=name)
            if result and result.get('error'):
                marker=(name,self.state.signature(lines));self.duty_failures[marker]=self.duty_failures.get(marker,0)+1
                self.reopen_consent()
                return self.duty_failures[marker]<2
            if not result or duty.get('expects_reply') and result['answer'] is not True:return False
        else:
            descriptor=next((a for a in self.state.actions if a['tool']==concrete['tool'] and a['role'] in ('detail','offer')),{'role':'procedure','tool':concrete['tool']})
            result=self.call(descriptor,concrete)
            if isinstance(result['observation'],dict) and result['observation'].get('error') is not None:return False
        self.state.done[name]=self.state.signature(lines) if lines else stable(concrete)
        return True

    def reconcile(self,lines):
        self.cart_plan=deepcopy(lines)
        signature=self.state.signature(lines)
        for name,duty in self.state.duties.items():
            if self.phase(duty)!='before_cart' or self.state.done.get(name)==signature:continue
            self.state.done.pop(name,None)
            return self.duty(name,lines)
        expected=self.state.physical(lines);view=self.state.action('cart_view')
        # An untouched cart is first changed and then viewed: the mandatory
        # post-change view establishes the whole actual cart (including any
        # pre-existing line) before checkout, so an initial view adds no proof.
        untouched=self.state.cart is None and not self.state.cart_dirty and not getattr(self,'cart_touched',False) and self.state.action('cart_add') is not None and self.maximum-self.step<self.finishing_steps(full=True)
        if (self.state.cart is None and not untouched) or self.state.cart_dirty:
            concrete=self.state.concrete(view)
            if concrete:self.call({**view,'_lines':lines},concrete);return True
            return False
        for key,quantity in list((self.state.cart or {}).items()):
            if expected.get(key)!=quantity:
                action=self.state.action('cart_remove');offer=self.state.offers.get(key,{'key':key});concrete=self.state.concrete(action,offer=offer,lines=[{'id':key[0],'sku':key[1],'quantity':quantity,'item':'cart'}])
                if concrete:self.cart_touched=True;self.call(action,concrete);self.state.consent=None;self.state.quotes.clear();return True
                return False
        for key,quantity in expected.items():
            if (self.state.cart or {}).get(key,0)<quantity:
                action=self.state.action('cart_add');increment=quantity if action and action.get('quantity_mode')=='set' else quantity-(self.state.cart or {}).get(key,0);line={'item':'cart','id':key[0],'sku':key[1],'quantity':increment};concrete=self.state.concrete(action,offer=self.state.offers[key],lines=[line])
                if concrete:self.cart_touched=True;self.call(action,concrete);self.state.consent=None;self.state.quotes.clear();return True
                return False
        return False

    def reopen_consent(self):
        self.state.consent=None
        for name,duty in self.state.duties.items():
            if duty['kind']=='approval' and self.phase(duty)!='before_cart':self.state.done.pop(name,None)
        self.questions={marker for marker in self.questions if json.loads(marker)[1]!='approval'}

    def finishing_steps(self,full=False):
        """Steps a verified selection still needs; full counts the optional initial cart view."""
        due=[d for key,d in self.state.duties.items() if key not in self.state.done]
        approval=any(d['kind']=='approval' and self.phase(d)!='before_cart' for d in due)
        n=len(self.state.items)
        needed=1+len(due)+n*(2 if approval else 1)+int(self.state.action('quote') is not None)
        if self.state.plan.get('requires_cart'):
            # adds, removal of other lines, and the mandatory post-change view;
            # an initial view of an untouched cart is taken only when affordable.
            needed+=n+len(self.state.cart or {})+1+int(full and self.state.cart is None and not getattr(self,'cart_touched',False))
        return needed

    def page_waits(self,action):
        """A followed page waits while unopened row-plausible support remains and
        nothing (objective, fallback, relation) needs coverage beyond one verified fit.

        This holds per item of a multi-item basket too (its own item's support),
        and an optional page never consumes the finish of an already ready basket.
        Seller-coupled baskets keep reading, since joint feasibility may need it."""
        if not action.get('continuation') or (self.state.objective or {}).get('mode') not in (None,'none') or self.state.fallback or self.state.relations:return False
        if len(self.state.items)>1 and (self.state.seller or {}).get('value'):return False
        item=str(action.get('item','*'));targets=[item] if item in self.state.items else list(self.state.items)
        if any(not offer['ready'] and not offer['parent'] and key not in self.state.read_failures and self.state.unary(target,key)[0]!=-1 for key,offer in self.state.offers.items() for target in targets):return True
        return self.state.frontier(self.step)['state']=='ready'

    def optional_preference(self):
        reserve=self.finishing_steps(full=True)
        if self.allowance()<=0 or self.maximum-self.step<=reserve+2:return False
        candidates=[]
        for item in self.state.items:
            offers=[offer for key,offer in self.state.offers.items() if offer['ready'] and not offer['parent'] and self.state.unary(item,key)[0]!=-1]
            if self.state.objective['mode']=='pareto':
                known=[o for o in offers if self.state.vector([{'item':item,'id':o['key'][0],'sku':o['key'][1],'quantity':self.state.items[item]['quantity']}],self.step) is not None]
                if known:
                    offers=[o for o in offers if any(self.state.dominance_possible([{'item':item,'id':o['key'][0],'sku':o['key'][1],'quantity':self.state.items[item]['quantity']}],[{'item':item,'id':c['key'][0],'sku':c['key'][1],'quantity':self.state.items[item]['quantity']}],self.step) or o is c for c in known)]
            fields=set().union(*(set(offer['fields']) for offer in offers)) if offers else set();explicit={rule['field'] for rule in self.state.rules.values() if str(rule['item'])==item}
            metadata={route[-1] for action in self.state.actions for role,route in action.get('records',{}).items() if role in ('id','sku','price','stock','unit','title') and isinstance(route,list) and route and isinstance(route[-1],str)}
            # A ranking coordinate the objective already owns is settled; only a
            # mention outside the objective's own quote hints at a separate,
            # still unresolved hard threshold on that same field.
            objective=self.state.objective or {}
            ranking={str(row.get('field')) for row in objective.get('criteria',[]) if isinstance(row,dict)}
            outside=self.request.replace(objective['quote'],' ') if objective.get('quote') and in_source(objective['quote'],self.request) else self.request
            # Spellings of one property (same words or a near spelling, agreeing on
            # every offer carrying both) inherit its rule or its earlier question.
            def spelled(name):return re.sub(r'[\s_\-]+',' ',str(name).casefold()).strip()
            def owner(left,right):
                a,b=spelled(left),spelled(right)
                if a!=b and difflib.SequenceMatcher(None,a,b).ratio()<0.8:return False
                both=[o for o in offers if left in o['fields'] and right in o['fields']]
                return (a==b or bool(both)) and all(stable(o['fields'][left])==stable(o['fields'][right]) for o in both)
            settled=explicit|{name for (owner_item,name) in self.preference_fields if owner_item==item}
            for field in sorted(fields-explicit-metadata):
                if (item,field) in self.preference_fields or any(owner(field,other) for other in settled if other!=field):continue
                hint=bool(re.search(r'(?<!\w)'+re.escape(field.replace('_',' '))+r'(?!\w)',outside,re.I))
                if field in ranking and not hint:continue
                values=list(dict.fromkeys(stable(offer['fields'][field]) for offer in offers if field in offer['fields']))
                counts=[sum(stable(offer['fields'].get(field))==value for offer in offers if field in offer['fields']) for value in values];n=sum(counts)
                if len(values)>1:candidates.append((not hint,-sum(count*(n-count) for count in counts),-n,item,field,values))
        if not candidates:return False
        _,_,_,item,field,values=min(candidates);self.preference_fields[(item,field)]='asked'
        result=self.ask(f"For your requested {self.state.items[item]['kind']}, any preference for observed property {field}? Observed values: {', '.join(values)[:120]}.",'preference',item=item,predicate=field)
        return result is not None

    def soft_order(self,item):
        """Soft preferences of one item, head first: earlier source sentences first and,
        within one phrase ("the red BL22B"), the head noun before its modifiers."""
        rows=[(name,rule) for name,rule in self.state.rules.items() if str(rule['item'])==item and rule.get('hard',True) is False and not rule.get('retired')]
        def key(pair):
            quote=str(pair[1].get('quote',''));value=str(pair[1].get('value',''))
            at=self.request.find(quote) if quote else -1
            return (at if at>=0 else len(self.request),-(quote.casefold().rfind(value.casefold()) if value else -1),pair[0])
        return [name for name,_ in sorted(rows,key=key)]

    def soft_choice(self,decision):
        """Soft preferences choose among verified single-item fits.

        A listing that could still satisfy a higher-ranked preference is read
        before a lesser verified fit is bought (within the decisive reserve); a
        verified fit that ranks higher replaces the frontier's count-based pick.
        Returns True after a read, a replacement basket, or None.
        """
        lines=decision.get('lines') or []
        # Only a goal with no ranked objective and no ordered tiers leaves the
        # choice among verified fits to its soft preferences.
        if len(self.state.items)!=1 or len(lines)!=1 or (self.state.objective or {}).get('mode') not in (None,'none') or self.state.fallback:return None
        item=next(iter(self.state.items));names=self.soft_order(item)
        if not names:return None
        def rank(key,potential=False):
            offer=self.state.offers[key];states=[self.state.predicate(name,offer,True) for name in names]
            return tuple(state==1 or potential and state==0 for state in states)
        chosen=(lines[0]['id'],lines[0].get('sku',''));best=rank(chosen);pick=None;quantity=self.state.items[item]['quantity']
        for key,offer in self.state.offers.items():
            if key==chosen or offer['parent'] or not offer['ready'] or self.state.unary(item,key)[0]!=1:continue
            candidate=[{'item':item,'id':key[0],'sku':key[1],'quantity':quantity}]
            if self.state.signature(candidate) in self.state.declined_selections or self.state.basket(candidate,self.step)[0]!=1:continue
            if rank(key)>best:best=rank(key);pick=candidate
        live={(line['id'],line.get('sku','')) for basket in decision.get('pending',[]) for line in basket}
        rivals=[key for key in live if key in self.state.offers and not self.state.offers[key]['ready'] and not self.state.offers[key]['parent'] and key not in self.state.read_failures and self.state.unary(item,key)[0]!=-1 and rank(key,True)>best]
        if rivals and self.decisive_room():
            # Observed row text steers which rival to open first; it proves nothing.
            def hits(key):return sum(bool(re.search(r'(?<!\w)'+re.escape(str(self.state.rules[name].get('value')))+r'(?!\w)',stable(self.state.offers[key]['raw']),re.I)) for name in names)
            rivals.sort(key=lambda key:(-hits(key),key))
            if self.read(rivals[0],item):return True
        return pick

    def live_work(self,decision):
        """Unread listings and decisive questions the frontier's live baskets still need."""
        baskets=decision.get('pending',[]) or ([decision['lines']] if decision.get('lines') else [])
        unread=set();questions=0;seen=set()
        for lines in baskets:
            for line in lines:
                key=(line['id'],line.get('sku',''));offer=self.state.offers.get(key)
                if not offer or offer['parent'] or key in seen:continue
                seen.add(key)
                if not offer['ready']:unread.add(key)
                elif self.state.unary(str(line['item']),key)[0]==0:questions+=1
        return {'unread':unread,'questions':max(0,min(questions,self.allowance()))}

    def decisive_room(self,question=False):
        """One more read or question must still leave the legal ending.

        A direct purchase can reuse a record read on the step just before it;
        a question in between, or a cart route, needs the selected record again.
        """
        ending=self.finishing_steps()-(0 if question or self.state.plan.get('requires_cart') else 1)
        return self.maximum-self.step-1>=max(1,ending)

    def acquire(self,decision):
        def read(key,item):return self.decisive_room() and self.read(key,item)
        def ask(*args,**kwargs):return self.ask(*args,**kwargs) if self.decisive_room(True) else None
        for rule in list(self.state.rules.values())+self.state.relations:
            ref=rule.get('reference')
            if ref:
                key=(str(ref['id']),str(ref.get('sku','')))
                if key not in self.state.offers and in_source(key[0],self.request):self.state.offers[key]={'key':key,'raw':{},'fields':{},'units':{},'title':'','category':'','price':None,'currency':'','stock':None,'seller':None,'parent':False,'ready':False,'source':'','stamp':''}
                if key in self.state.offers and not self.state.offers[key]['ready'] and read(key,next(iter(self.state.items))):return True
        # Read what the frontier's own unresolved baskets still need, in its
        # order; a listing outside every live basket cannot change the result.
        baskets=decision.get('pending',[]) or ([decision['lines']] if decision.get('lines') else [])
        ranked=(self.state.objective or {}).get('mode') not in (None,'none')
        def unread(lines):
            for line in lines:
                key=(line['id'],line.get('sku',''));offer=self.state.offers.get(key)
                if offer and not offer['ready'] and not offer['parent'] and key not in self.state.read_failures and self.state.unary(str(line['item']),key)[0]!=-1:yield key,str(line['item'])
        if not ranked:
            # Any fit will do: items still lacking a verified fit come first, then
            # the store's own observed order is the inspection prior.
            order={key:index for index,key in enumerate(self.state.offers)}
            verified={item:any(offer['ready'] and not offer['parent'] and self.state.unary(item,key)[0]==1 for key,offer in self.state.offers.items()) for item in self.state.items}
            # Query provenance steers inspection toward the item that found the row; it proves nothing.
            def provenance(pair):return str(self.state.journal.get(self.state.offers[pair[0]]['source'],{}).get('action',{}).get('item',''))!=pair[1]
            for key,item in sorted({pair for lines in baskets for pair in unread(lines)},key=lambda pair:(verified.get(pair[1],False),provenance(pair),order.get(pair[0],len(order)),pair)):
                if read(key,item):return True
        if not baskets or 'work bound' in str(decision.get('reason','')):
            for item in sorted(self.state.items,key=lambda item:any(offer['ready'] and self.state.unary(item,key)[0]==1 for key,offer in self.state.offers.items())):
                candidates=list(self.state.offers.items())
                # Query provenance steers inspection; it never proves membership.
                candidates.sort(key=lambda pair:(str(self.state.journal.get(pair[1]['source'],{}).get('action',{}).get('item',''))!=item,pair[0]))
                for key,offer in candidates:
                    if not offer['ready'] and not offer['parent'] and key not in self.state.read_failures and self.state.unary(item,key)[0]!=-1 and read(key,item):return True
        for lines in baskets:
            # Ranked goals resolve the best unresolved basket first: its unread
            # listing, or else the decisive question about it below.
            if ranked:
                for key,item in unread(lines):
                    if read(key,item):return True
            if self.state.exhausted_quotes.get(self.state.signature(lines))==self.state.revision:
                self.emit('cost_comparison_unresolved',reason='this basket already returned a quote expiring before its next possible action')
                continue
            measured=getattr(self.state,'measured_payables',{}).get(self.state.signature(lines))
            if measured and not measured['repeatable'] and self.state.signature(lines) not in self.state.quotes:
                self.emit('cost_comparison_unresolved',reason='the interface does not guarantee historical totals across cart changes')
                continue
            for line in lines:
                item=str(line['item']);key=(line['id'],line.get('sku',''));offer=self.state.offers[key]
                if offer['parent'] or not offer['ready']:continue
                verdict,reasons=self.state.unary(item,key)
                if verdict==-1:continue
                if 'membership' in reasons:
                    result=ask(f"Is {offer['title']} (ID {key[0]}) the requested {self.state.items[item]['kind']}?",'membership',item=item,key=key)
                    if result:return True
                for name in reasons:
                    if name not in self.state.rules:continue
                    rule=self.state.rules[name];actual,unit=self.state.value(offer,rule['field']);expected=rule.get('value')
                    if self.state.epoch and actual is not MISSING and self.describe_offer(key):return True
                    if rule.get('reference'):
                        ref=rule['reference'];other=self.state.offers.get((str(ref['id']),str(ref.get('sku',''))));expected=self.state.value(other,ref['field'])[0] if other and other['ready'] else MISSING
                    if actual is MISSING:
                        proposal=self.state.bindings.get((name,key,offer['stamp'],self.state.epoch))
                        if proposal:
                            result=ask(f"For the requested {self.state.items[item]['kind']}, does condition '{rule['quote']}' refer to observed {proposal['field']} {rule['op']} {rule.get('value')} {rule.get('unit','')}? All other requirements remain.",'binding',item=item,key=key,predicate=name)
                            if result:return True
                        if self.describe_offer(key):return True
                        continue
                    if actual is None:continue
                    if expected is MISSING or expected is None:continue
                    if rule.get('unit') and words(unit)!=words(rule['unit']) and not (isinstance(actual,str) and rule['unit'] in actual):continue
                    wording={'eq':'equal to','ne':'different from','lt':'less than','le':'no more than','gt':'greater than','ge':'at least','one_of':'one of'}[rule['op']]
                    text=f"For {offer['title']} (ID {key[0]}), is the observed {rule['field']} value {actual} {wording} {expected} {rule.get('unit','')}? Answer this comparison alone, not whether the complete order is suitable."
                    if name in self.state.dimensions_unbound:
                        if self.state.observed_dimension_proof(name,offer) is None:continue
                        text=self.state.dimension_ownership_question(name,offer)
                    result=ask(text,'meaning',item=item,key=key,predicate=name)
                    marker=stable((item,key,offer['stamp'],name,self.state.epoch))
                    if (result is None or result['answer'] is None) and not self.state.pending:
                        if not hasattr(self,'comparison_rephrased'):self.comparison_rephrased=set()
                        if marker not in self.comparison_rephrased:
                            self.comparison_rephrased.add(marker)
                            result=ask(f"Please clarify only this fact for {offer['title']} (ID {key[0]}): is {actual} {wording} {expected} {rule.get('unit','')}?",'meaning',item=item,key=key,predicate=name)
                    if result:return True
            selected={str(line['item']):self.state.offers[(line['id'],line.get('sku',''))] for line in lines}
            for row in self.state.relations:
                if row.get('hard',True) and self.state.relation(row,selected)==0:
                    a=selected.get(str(row['left']['item']));right=row.get('right');ref=row.get('reference');b=selected.get(str(right['item'])) if right else self.state.offers.get((str(ref['id']),str(ref.get('sku',''))))
                    if not a or not b or not b['ready']:continue
                    av,au=self.state.value(a,row['left']['field']);bv,bu=self.state.value(b,right['field'] if right else ref['field'])
                    if av is MISSING or bv is MISSING or av is None or bv is None or au!=bu:continue
                    result=ask(f"For exact components {a['key']} {row['left']['field']}={av} and {b['key']} {(right or ref)['field']}={bv}, is the atomic relation {row['op']} true?",'relation',lines,relation=row)
                    if result:return True
            if all(self.state.unary(str(line['item']),(line['id'],line.get('sku','')))[0]==1 for line in lines) and self.state.price(lines,self.step)[0] is None:
                if self.state.plan.get('requires_cart') and (self.state.cart_dirty or self.state.cart!=self.state.physical(lines)):
                    if self.reconcile(lines):return True
                action=self.state.action('quote') or self.state.action('cart_view')
                concrete=self.state.concrete(action,lines=lines) if action and action['role']=='quote' else self.state.concrete(action)
                if concrete:self.call({**action,'_lines':lines},concrete);return True
        return False

    def boundary_finish(self,decision):
        """D.1: the best verified basket finishes when optimality can no longer be certified.

        Only the frontier's own selection qualifies: every line verified, the
        whole basket proven within every bound, no pending shopper update, no
        open contract or source domain, a lexicographic or no objective, and
        no request that makes the purchase conditional on proven optimality.
        It finishes only at the step boundary or when nothing more can be read.
        """
        lines=decision.get('lines') or []
        if decision.get('state')!='unknown' or not lines or decision.get('reason') not in ('global inventory scope is incomplete','potentially competitive unknown basket'):return False
        objective=self.state.objective or {};criteria=objective.get('criteria') or []
        single_price=objective.get('mode')=='lexicographic' and len(criteria)==1 and criteria[0].get('field') in ('@price','@payable_total') and criteria[0].get('direction','min')=='min'
        if self.state.pending or self.state.incomplete or self.state.fallback or not (objective.get('mode') in (None,'none') or single_price) or optimality_required(self.request):return False
        if self.state.basket(lines,self.step)[0]!=1 or any(self.state.unary(str(line['item']),(line['id'],line.get('sku','')))[0]!=1 for line in lines):return False
        if self.state.open_source_domains():return False
        if self.maximum-self.step<=self.finishing_steps()+1:return True
        # Otherwise only for missing inventory coverage, never while a known
        # competitive basket is still unverified or unmeasured, and only when
        # every search chain of each item reached its own end and no unread
        # row could still beat the selection.
        if decision.get('reason')!='global inventory scope is incomplete':return False
        for item in self.state.items:
            chains=[scope for scope in self.state.scopes.values() if scope.get('epoch')==self.state.epoch and scope.get('item') in (item,'*') and 'ended' in scope]
            if not chains or not all(scope.get('ended') for scope in chains):return False
        chosen={str(line['item']):self.state.offers[(line['id'],line.get('sku',''))].get('price') for line in lines}
        unread=any(not offer['ready'] and not offer['parent'] and key not in self.state.read_failures and any(self.state.unary(item,key)[0]!=-1 and (offer.get('price') is None or chosen.get(item) is None or offer['price']<chosen[item]) for item in self.state.items) for key,offer in self.state.offers.items())
        fetch=any(action['role']=='search' and action.get('continuation') and self.state.concrete(action) and stable(self.state.concrete(action)) not in self.searches for action in self.state.actions)
        return not unread and not fetch

    def refine(self):
        if self.refinements>=3 or self.maximum-self.step<=5:return False
        for item,intent in self.state.items.items():
            base=self.state.action('search',item)
            if not base:continue
            schema=self.state.tools[base['tool']].get('parameters',{});names=[name for name,rule in schema.get('properties',{}).items() if rule.get('type')=='string' and re.search(r'query|search|keyword',name,re.I)]
            if len(names)!=1:continue
            phrases=[intent['kind'],intent.get('quote','')]+[str(rule['value']) for rule in self.state.rules.values() if str(rule['item'])==item and rule['op'] in ('eq','one_of') and isinstance(rule.get('value'),str)]
            for phrase in dict.fromkeys(phrases):
                if not in_source(phrase,self.request):continue
                action=deepcopy(base);action.setdefault('args',{})[names[0]]=phrase;concrete=self.state.concrete(action)
                marker=stable(concrete)
                if concrete and marker not in self.searches:self.searches.add(marker);self.refinements+=1;self.call(action,concrete);return True
        return False

    def validate_request(self, proposal):
        """Diagnose only a validated monetary gap within the existing retry.

        A probe ledger has no tool effects. The next compiler answer may add
        exact monetary source structure, while all original cells stay fixed.
        Repeated unsupported complete records still fail before discovery.
        """
        frozen=getattr(self,'compiled_money_cells',None)
        if frozen is not None:
            remainder={key:value for key,value in proposal.items() if key!='money_uncertainty'}
            if remainder!=frozen:raise ValueError('money diagnostic cannot rewrite other request cells')
            return FrontierLedger(self.request,self.tools,proposal,recover_money=True)
        try:return FrontierLedger(self.request,self.tools,proposal,recover_money=True)
        except ValueError as failure:
            if not isinstance(proposal,dict) or proposal.get('money_uncertainty') is not None or not proposal.get('budget'):raise
            probe=deepcopy(proposal);probe['money_uncertainty']={'quote':self.request}
            try:ledger=FrontierLedger(self.request,self.tools,probe,recover_money=True)
            except (ValueError,KeyError,TypeError,AttributeError):raise failure
            if not any(cell.get('monetary_gap') for cell in ledger.pending):raise failure
            self.compiled_money_cells=deepcopy(proposal)
            error=ValueError('money operator needs a scoped source-debt repair; all other validated cells must remain')
            error.spending_diagnostic={'request':self.request,'compiled_budget':deepcopy(proposal['budget']),
                'retained_digest':hashlib.sha256(stable(proposal).encode()).hexdigest(),
                'required':'Add only money_uncertainty with quote equal to the complete actual monetary source clause and every literal monetary operand. Never default an unknown relation to a ceiling. Preserve all original fields; bounded shopper clarification is still required.'}
            raise error

    def run(self):
        self.emit('inference_policy',thinking_requested=False,reference_model_ignored=bool(getenv('SANDBOX_MODEL')),pin=bool(self.policy.pin))
        contract=self.infer('compile',{'request':self.request,'tools':self.tools,'opening':self.view.get('opening')},validator=self.validate_request);self.state=FrontierLedger(self.request,self.tools,contract,recover_money=True)
        if getattr(self.state,'source_steps',None) is not None:self.maximum=max(0,min(self.maximum,self.state.source_steps))
        # Opening facts do not receive shopper authority from a model label.
        openings=[claim for claim in contract.get('opening_claims',[]) if in_source(claim.get('quote'),path_read(self.view.get('opening'),claim.get('path')))]
        progress=None;idle=0
        while not self.finished and self.step<self.maximum and self.end-time.monotonic()>8:
            for failed,version in list(getattr(self,'read_failure_versions',{}).items()):
                record=self.state.offers.get(failed)
                if record and version!=(record['stamp'],self.state.epoch,self.state.revision):self.state.read_failures.discard(failed)
            current=(self.step,self.inferences,self.state.epoch)
            idle=idle+1 if current==progress else 0;progress=current
            if idle>=2:self.emit('blocked',reason='no action or new evidence can advance the remaining duties');break
            before=self.step
            if self.search_epoch!=self.state.epoch:self.searches.clear();self.search_epoch=self.state.epoch
            if openings:
                claim=openings.pop(0);result=self.ask('Does this opening statement express your own requirement: '+stable(claim['quote'])+'?','opening',opening=claim)
                if result and result['answer'] is not None:continue
                self.emit('blocked',reason='opening shopper authority unresolved');break
            proposal=None if any(row.get('monetary_gap') for row in self.state.pending) else next((row for row in self.state.pending if not row.get('attempted')),None)
            if proposal:
                proposal['attempted']=True
                rows=proposal.get('changes') or [proposal]
                detail_only=proposal.get('detail_only') or not all(row.get('op',row.get('action','replace'))=='withdraw' or row.get('new_value',row.get('proposed')) is not None for row in rows)
                if detail_only:
                    proposal['detail_only']=True
                    if proposal.get('open_arguments'):
                        if self.resolve_open_arguments(proposal):continue
                    if proposal.get('response_scope') and not proposal.get('material_cell') and not proposal.get('task_pace'):
                        event=self.state.journal.get(proposal['source'],{});decision='acceptance' if event.get('vote') is True else 'rejection'
                        question='Does '+stable(proposal['clause'])+' give only your decision of '+decision+' about the exact selection in '+stable(event.get('question'))+', with no additional request? This meaning answer is not permission to place an order.'
                        proposal['meaning_binding']={'source':proposal['source'],'clause':proposal['clause'],'vote':event.get('vote'),'selection':deepcopy(event.get('selection_event')),'question':question}
                        if self.ask(question,'response_scope',revision=proposal):continue
                    if proposal.get('task_pace'):
                        if self.ask('Does '+stable(proposal['detail'])+' concern only my execution of this task, with no product or delivery requirement? This does not authorize an order.','execution_scope',revision=proposal):continue
                    prompt='I still cannot establish '+str(proposal.get('target','your requirement'))+' from '+stable(proposal.get('detail',proposal.get('quote','')))+'. State the exact property and required value, or explicitly withdraw that quoted requirement. A bare yes or no is insufficient.'
                    if self.ask(prompt,'need_detail',revision=proposal):continue
                else:
                    description='; '.join(('remove ' if row.get('op',row.get('action'))=='withdraw' else 'change ')+spoken_requirement(str(row.get('target')),self.state.budget if row.get('target')=='budget' else self.state.rules.get(str(row.get('target','')).split(':')[-1]),self.state.items)+('' if row.get('op',row.get('action'))=='withdraw' else ' to '+spoken_requirement(str(row.get('target')),row.get('new_value',row.get('proposed')),self.state.items)) for row in rows)
                    if self.ask('Please confirm only these proposed changes: '+description+'. All other requirements remain.','revision',revision=proposal):continue
            early=next((name for name,d in self.state.duties.items() if name not in self.state.done and self.phase(d)=='before_search' and d['kind']!='approval' and all(dep in self.state.done for dep in d.get('depends_on',[]))),None)
            if early:
                if self.duty(early,[]):continue
                self.emit('blocked',reason='required initial procedure unresolved');break
            gap=next((row for row in self.state.pending if row.get('monetary_gap')),None)
            if gap:
                if self.settle_monetary_gap(gap):continue
                self.emit('blocked',reason='monetary source is still unresolved');break
            if self.state.incomplete and (self.discovery_reads>=2 or not any(a['role']=='search' for a in self.state.actions) and not any(not o['ready'] and not o['parent'] for o in self.state.offers.values())):
                self.emit('blocked',reason='request contract incomplete: unresolved source clause; bounded read-only discovery only');break
            search=next((a for a in self.state.actions if a['role']=='search' and stable(self.state.concrete(a)) not in self.searches and not self.page_waits(a)),None)
            if search and self.state.incomplete and self.searches:search=None
            # A further page leaves room to verify the most constraining
            # candidate (two reads per item) before the legal ending when no
            # basket is verified yet; the boundary then finishes on the best one.
            reserve=0
            if search and search.get('continuation') and not all(any(o['ready'] and not o['parent'] and self.state.unary(item,k)[0]==1 for k,o in self.state.offers.items()) for item in self.state.items):reserve=2*len(self.state.items)
            # A search must leave one fresh read and the legal ending.
            if search and self.maximum-self.step>max(2,self.finishing_steps()+reserve):
                concrete=self.state.concrete(search)
                if concrete:self.searches.add(stable(concrete));self.call(search,concrete);continue
            sample=[(key,offer) for key,offer in self.state.offers.items() if not offer['ready'] and not offer['parent'] and key not in self.state.read_failures]
            # Rows whose own price/stock evidence already fails every item are
            # not useful samples while row-plausible support remains unopened.
            plausible=[pair for pair in sample if any(self.state.unary(item,pair[0])[0]!=-1 for item in self.state.items)]
            sample=plausible or sample
            opened=sum(o['ready'] and not o['parent'] for o in self.state.offers.values())
            if sample and opened<4 and self.maximum-self.step>max(4,2+len(self.state.items)):
                known={field for o in self.state.offers.values() if o['ready'] for field in o['fields']};profile=self.state.profile();counts={name:len(rows) for name,rows in profile['categories'].items()};sample.sort(key=lambda pair:((counts.get(pair[1]['category'],0) if profile['outcome']=='mixed' else 0),-len(set(pair[1]['fields'])-known),pair[1]['price'] is None,pair[1]['price'] or Decimal(0),pair[0]))
                # A profile sample outside every live frontier basket is optional
                # discovery: it cannot spend the steps that live reads, a decisive
                # question and the legal ending still need.
                # The frontier is consulted only when a cheap bound (every unread
                # listing plus every allowed question) cannot already prove spare steps.
                # Before every item has a verified fit, every row-plausible listing
                # is live, so the frontier is needed only after that point.
                unread_all=sum(not o['ready'] and not o['parent'] for o in self.state.offers.values())
                verified=all(any(o['ready'] and not o['parent'] and self.state.unary(item,k)[0]==1 for k,o in self.state.offers.items()) for item in self.state.items)
                if not self.state.incomplete and verified and self.maximum-self.step-1-(self.finishing_steps()+unread_all+max(0,min(self.allowance(),len(self.state.offers))))<1:
                    live=self.live_work(self.state.frontier(self.step))
                    spare=self.maximum-self.step-1-(self.finishing_steps()+len(live['unread'])+live['questions'])
                    sample=[pair for pair in sample if pair[0] in live['unread'] or spare>=1]
            if sample and (self.state.incomplete and self.maximum-self.step>=1 or opened<4 and self.maximum-self.step>max(4,2+len(self.state.items))):
                if self.state.incomplete:self.discovery_reads+=1
                if self.read(sample[0][0],next(iter(self.state.items))):
                    profile=self.state.profile();self.emit('store_profile',confidence=profile.get('confidence'),category_count=len(profile.get('categories',{})),sample_count=sum(len(rows) for rows in profile.get('categories',{}).values()));continue
            if self.state.incomplete:
                self.emit('blocked',reason='request contract incomplete: unresolved source clause; bounded read-only discovery only');break
            if not self.state.pending and self.optional_preference():continue
            decision=self.state.frontier(self.step)
            if decision['state']!='ready' and self.boundary_finish(decision):
                self.emit('boundary_finish',reason=decision.get('reason'));decision={**decision,'state':'ready','reason':'best verified basket at the boundary'}
            if decision['state']=='ready':
                # A request fragment naming an observed listing domain that no
                # requirement row owns keeps the frontier open: never certify.
                if self.state.open_source_domains():self.emit('blocked',reason='source requirement domain has no native row');break
                refined=self.soft_choice(decision)
                if refined is True:continue
                if refined:decision={**decision,'lines':refined}
                lines=decision['lines'];signature=self.state.signature(lines)
                if not hasattr(self.state,'committed_offers'):self.state.committed_offers={}
                for line in lines:
                    item=str(line['item'])
                    guard=self.state.source_branch_guards.get(item)
                    preferred=guard and all(self.state.rules.get(name)==rule and self.state.predicate(name,self.state.offers[(line['id'],line.get('sku',''))],True)==1 for name,rule in guard['conditions'].items())
                    if self.state.fallback_rank([line]).get(item)==0 or preferred:
                        prior=self.state.committed_offers.get(item)
                        if not prior or tuple(prior['key'])!=(line['id'],line.get('sku','')) or prior['epoch']!=self.state.epoch:
                            self.state.committed_offers[item]={'key':[line['id'],line.get('sku','')],'quantity':line['quantity'],'epoch':self.state.epoch,'step':self.step}
                for name,duty in self.state.duties.items():
                    if name in self.state.done and self.phase(duty)!='before_search' and duty.get('repeat_on_change',True) and self.state.done[name]!=signature:self.state.done.pop(name)
                due=[name for name in self.state.duties if name not in self.state.done]
                first=next((name for name in due if self.phase(self.state.duties[name]) in ('after_selection','before_cart')),None)
                if first:
                    if self.duty(first,lines):continue
                    self.emit('blocked',reason='required selected procedure unresolved');break
                if self.state.plan.get('requires_cart') and (self.state.cart_dirty or self.state.cart!=self.state.physical(lines)):
                    if self.reconcile(lines):continue
                    self.emit('blocked',reason='actual cart could not be established');break
                approved=self.state.consent==signature;stage=(signature,approved);checked=self.checked.setdefault(stage,set())
                missing=next((line for line in lines if (line['id'],line.get('sku','')) not in checked),None)
                if missing:
                    key=(missing['id'],missing.get('sku',''))
                    offer=self.state.offers[key];event=self.state.journal.get(offer['source'],{})
                    if not approved and not self.state.plan.get('requires_cart') and offer['ready'] and str(self.step)==offer['source'] and event.get('role') in ('detail','offer'):
                        checked.add(key);self.emit('physical_record_reused',phase='before_approval');continue
                    if self.read(key,str(missing['item'])):checked.add(key);continue
                    if not self.state.action('detail') and not self.state.action('offer') and self.state.offers[key]['ready']:
                        checked.add(key)
                    else:self.emit('blocked',reason='current selected offer unavailable');break
                if due:
                    next_duty=next((name for name in due if all(dep in self.state.done for dep in self.state.duties[name].get('depends_on',[])) and (self.phase(self.state.duties[name])!='after_approval' or approved) and (self.phase(self.state.duties[name])!='after_cart' or self.state.cart==self.state.physical(lines) and not self.state.cart_dirty)),None)
                    if next_duty and self.duty(next_duty,lines):continue
                    self.emit('blocked',reason='required consent or procedure unresolved');break
                if any(d['kind']=='approval' and self.phase(d)!='before_cart' for d in self.state.duties.values()) and self.state.consent!=signature:
                    self.reopen_consent();continue
                if self.state.price(lines,self.step)[0] is not None and self.state.price(lines,self.step+1)[0] is None:
                    quote=self.state.quotes.get(signature)
                    if quote and quote['until'] is not None and quote['until']<=int(quote['source']):
                        self.emit('cost_comparison_unresolved',reason='payable quote expires before any subsequent environment action');break
                    action=self.state.action('quote') or self.state.action('cart_view')
                    concrete=self.state.concrete(action,lines=lines) if action and action['role']=='quote' else self.state.concrete(action)
                    if concrete:self.call({**action,'_lines':lines},concrete);continue
                if self.state.basket(lines,self.step+1)[0]!=1 or self.state.pending:self.emit('blocked',reason='final basket proof is not valid through the next dispatch');break
                action=self.state.action('purchase');concrete=self.state.concrete(action,lines=lines)
                if concrete:concrete=self.state.purchase_reason(action,lines,concrete)
                context=stable((concrete,signature))
                if not concrete or context in self.rejections:self.emit('blocked',reason='purchase representation or unchanged rejection');break
                result=self.call(action,concrete,terminal=True)
                if self.finished:break
                if self.last_effect!='rejected':self.emit('blocked',reason='order effect remains unknown');break
                self.rejections.add(context);self.state.consent=None;self.state.quotes.clear();self.checked.clear();self.state.done={name:value for name,value in self.state.done.items() if not self.state.duties[name].get('repeat_on_change',True)}
                for line in lines:
                    offer=self.state.offers[(line['id'],line.get('sku',''))];offer['ready']=False;offer['stock']=None
                self.state.cart_dirty=bool(self.state.plan.get('requires_cart'));continue
            if decision['state']=='infeasible' and not self.state.pending:
                action=self.state.action('decline');concrete=self.state.concrete(action)
                if concrete:
                    if any(name not in self.state.done for name,d in self.state.duties.items() if d['kind']!='approval' and d.get('applies_to','both') in ('both','decline')):self.emit('blocked',reason='decline procedure unresolved');break
                    self.call(action,concrete,terminal=True)
                break
            if self.maximum-self.step<=1 or not (self.acquire(decision) or self.refine()):self.emit('blocked',reason=decision['reason']);break
            if self.step==before and self.inferences>=80:break
        return self.history


def run_episode(problem_data,family=BUILD_FAMILY,*,telemetry=None):
    if family!=BUILD_FAMILY:raise ValueError('one fixed family per artifact')
    if problem_data['environment']['policy_view'].get('finished'):return []
    agent=None
    try:
        agent=BasketFrontierAgent(problem_data,telemetry);return agent.run()
    except (ValueError,TypeError,KeyError,IndexError,AttributeError) as error:
        if agent:
            # The raw error can quote source or product text: classify it, never emit it.
            text=str(error);early=agent.state is None
            if early and (getattr(agent,'key_spent',False) or not getattr(agent,'answered',False)):stage='extraction'
            elif early:stage='coverage' if re.search(r'coverage|clause|uncovered|binding|lacks|unresolved',text,re.I) else 'compile'
            else:stage='dispatch' if re.search(r'effect|terminal|relabel|dispatch|unavailable|action',text,re.I) else 'post_observation'
            agent.emit('blocked',reason='contract_or_evidence_unresolved',error_class=type(error).__name__,stage=stage)
        else:
            row={'event':'inference_configuration_unresolved','family':BUILD_FAMILY,'implementation':IMPLEMENTATION_ID,'error_class':type(error).__name__}
            if telemetry is not None:telemetry.append(row)
            else:print(json.dumps({'oro_telemetry':row}),file=sys.stderr)
        return agent.history if agent else []


def agent_main(problem_data):
    return run_episode(problem_data)
