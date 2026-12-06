"""Finite R13 native source edits; run once, retained as exact edit provenance."""
from pathlib import Path
x=Path('implementations/mixed_adaptive/agent.py');a=x.read_text()
y=Path('implementations/mixed_adaptive/alternate.py');b=y.read_text()
a=a.replace('mixed_adaptive.orchestrator.v16','mixed_adaptive.orchestrator.v17');b=b.replace('mixed_adaptive.transaction_workflow.v14','mixed_adaptive.transaction_workflow.v15')
a=a.replace("key=_stable((source_id,text,quote,value,unit))\n            span=[text.index(quote)+offset for offset in parsed[0]['span']]", "span=[text.index(quote)+offset for offset in parsed[0]['span']]\n            key=_stable((source_id,text,span,value,unit))")
a=a.replace("self.money_uncertainties.setdefault(key,{'source_id':source_id", "if key in self.money_uncertainties:\n                existing=self.money_uncertainties[key]\n                existing['approximate_target']=existing.get('approximate_target',False) or approximate\n                if approximate:existing['quote']=quote\n                continue\n            self.money_uncertainties.setdefault(key,{'source_id':source_id")
b=b.replace("identifier=encoded((source,text,quote,amount,currency))\n            interval=[text.index(quote)+offset for offset in possibilities[0]['range']]", "interval=[text.index(quote)+offset for offset in possibilities[0]['range']]\n            identifier=encoded((source,text,interval,amount,currency))")
b=b.replace("self.financial_unknown.setdefault(identifier,{'source':source", "if identifier in self.financial_unknown:\n                previous=self.financial_unknown[identifier]\n                previous['approximate_target']=previous.get('approximate_target',False) or bool(approximate)\n                if approximate:previous['quote']=quote\n                continue\n            self.financial_unknown.setdefault(identifier,{'source':source")
# Event identity belongs to the event, never to the action that carried it.
old="""            event_id = _first(event, _ID_KEYS - {'sku'})
            key = (str(event_id), str(event.get('sku', ''))) if event_id is not None else action_key
            if label in {'stockout', 'out_of_stock', 'unavailable'} and key:
                affected.add(key)
                stockouts.add(key)
                self.stockout_quantities[key] = _stock_fact(event.get('in_stock_after', False))
"""
new="""            target=event.get('target',event)
            event_id=_first(target,_ID_KEYS-{'sku'}) if isinstance(target,dict) else None
            event_sku=_first(target,{'sku','variant id','variant identifier'}) if isinstance(target,dict) else None
            keys={(str(event_id),str(event_sku))} if event_id is not None and event_sku is not None else {key for key in self.engine.candidates if key[0]==str(event_id)} if event_id is not None else set()
            key=(str(event_id),str(event_sku or '')) if event_id is not None else None
            if label in {'stockout', 'out_of_stock', 'unavailable'}:
                if not keys:
                    self.engine.note_event();self.event_floor=max(self.event_floor,step);self.process_dirty=True
                affected.update(keys);stockouts.update(keys)
                for target_key in keys:self.stockout_quantities[target_key]=_stock_fact(event.get('in_stock_after',False))
"""
assert old in a;a=a.replace(old,new)
# An unopened search row remains a competitor, even with no engine candidate.
needle="""                for key in self.active_keys(line.item):
                    hard = self.semantic_assessment"""
replace="""                represented={key[0] for key in self.engine.candidates}
                for product in self.profile.products.values():
                    if product.identifier in represented or self.decision_evidence().member(self,(product.identifier,''),line.item)=='nonmember':continue
                    def refuted(tier):
                        for identifier in tier['conditions']:
                            rule=self.requirements.get(str(identifier),{});field=rule.get('field')
                            observed=product.title if field=='@title' else product.attributes.get(field)
                            if observed is not None and self.engine._compare(observed,rule.get('value'),rule.get('op','eq'),'',rule.get('unit','')) is False:return True
                        return False
                    if not all(refuted(tier) for tier in tiers[:index]):unknown.append('unopened earlier fallback competitor: '+product.identifier)
                for key in self.active_keys(line.item):
                    hard = self.semantic_assessment"""
assert needle in a;a=a.replace(needle,replace)
# Current observed cart is not a cache from which unrelated lines can disappear.
needle="""        lines = self.terminal_lines(args, role)
        if not self.strict_payable_allowed(lines):"""
replace="""        lines = self.terminal_lines(args, role)
        if self.cart and not self.cart_dirty and self.engine._line_scope(lines)!=self.engine._line_scope(self.cart):
            return False,'terminal lines must reconcile the complete actual cart'
        if not self.strict_payable_allowed(lines):"""
assert needle in a;a=a.replace(needle,replace)
# Null deltas omit a proposed update; they do not complete a pending duty.
a=a.replace("for optional in ('fallbacks','relations','choice_groups','criteria','procedures','clarification_candidates','clarification_results','evidence_questions','membership_evidence','search_exclusions','opening_claims'):","for optional in ('fallbacks','relations','choice_groups','criteria','procedures','clarification_candidates','clarification_results','evidence_questions','membership_evidence','search_exclusions','opening_claims','requirement_updates','unit_relations','cost_quotes','effect_reconciliations','drops','changes','completed_procedures','procedure_actions','binding_corrections','rule_updates','transactions','pending_revisions','value_resolutions'):")
# Cardinality is owned by mutation clauses, not return/display instructions.
start=a.index('        # Cardinality applies to the complete declaration',a.index('    def single_unit_operation'))
end=a.index('\n    def finish_only_contract',start)
a=a[:start]+'''        # Parse declaration clauses, retaining every possible mutation/cardinality.
        clauses=[part.strip() for part in re.split(r'[.;](?!\\d)',description) if part.strip()]
        if re.search(r'\\b(?:except|unless|depending)\\b',description,re.I):return False
        effect=[]
        for clause in clauses:
            if re.match(r'(?:returns?|read|use|inspect|verify|the order is placed|ends? nothing)\\b',clause,re.I):continue
            default=re.fullmatch(r'quantity defaults? to (\\d+)',clause,re.I)
            if default:
                if default[1]!='1':return False
                continue
            if re.fullmatch(r'each call adds (?:one|1) unit',clause,re.I):continue
            effect.append(clause)
        text=' '.join(effect)
        if re.search(r'\\b(?:two|three|four|five|several|multiple|many|all|each)\\s+(?:items?|products?|units?|variants?|listings?|skus?)\\b|\\b(?:[2-9]|[1-9]\\d+)\\s+(?:items?|products?|units?|variants?|listings?|skus?)\\b',text,re.I):return False
        text=re.sub(r'\\s*\\((?:one|1) unit per call\\)\\s*','',text,flags=re.I)
        noun=r'(?:item|listing|product|unit|variant|sku)'
        explicit=r'\\b(?:add|adds|buy|purchase|order)\\s+(?:exactly\\s+)?(?:one|1|a single)\\s+'+noun+r'\\b|\\b(?:place|submit)\\s+(?:an? |the )?order\\s+for\\s+(?:one|1|a single)\\s+'+noun+r'\\b|\\border (?:the|a) '+noun+r'\\s*\\(one unit\\)'
        singular=r'\\s*(?:add|adds|put|puts)\\s+(?:exactly\\s+)?(?:a|an|the|one|1|a single)\\s+(?:(?:chosen|selected|specific|specified)\\s+)?(?:product\\s+)?'+noun+r'\\s+(?:to|into|in)\\s+(?:(?:the|your|a)\\s+)?(?:shopping\\s+)?(?:cart|basket)\\s*[.!]?\\s*'
        return bool(re.search(explicit,text,re.I) or re.fullmatch(singular,text,re.I))
''' + a[end:]
# Actual refusal plus one source-owned observed value, with no residual.
for s,is_x0 in [(a,True),(b,False)]:pass
old=r"r'\s*no[, .—–]+i (?:need|require)(?: it)?(?: in| with)?\s+'"
new=r"r'\s*(?:no|nope)\b[, .—–]+(?:(?:i|we) (?:need|require|want)(?: it)?(?: in| with)?\s+|(?:it|this|that) (?:has|needs) to be\s+|keep\s+)?'"
a=a.replace(old,new).replace("+r'[.!]?\\s*',text,re.I):matches[field", "+r'(?: please)?[.!]?\\s*',text,re.I):matches[field")
b=b.replace(old,new).replace("+r'[.!]?\\s*',text,re.I):matches.append", "+r'(?: please)?[.!]?\\s*',text,re.I):matches.append")
# Full registered monetary range/answer frames. This does not parse source rules
# or supply consent; literal units and existing endpoint gates remain below.
for name,s,unit,marker in [('X0',a,"debt['unit']","        rows=[]\n        for fragment"),('X1',b,"debt['currency']","        rules=[]\n        for part")]:
 variable='text' if name=='X0' else 'data'
 prefix=f"""        answer={variable}.strip().rstrip('.!?').strip()
        literal=r'(?-i:'+re.escape({unit})+r')'
        number=r'(\\d+(?:\\.\\d+)?)'
        interval=re.fullmatch(r'(?:between|from)\\s+'+number+r'(?:\\s+'+literal+r')?\\s+(?:and|to)\\s+'+number+r'\\s+'+literal,answer,re.I) or re.fullmatch(number+r'\\s+to\\s+'+number+r'\\s+'+literal,answer,re.I)
        if interval:{variable}='at least '+interval[1]+' '+{unit}+' and at most '+interval[2]+' '+{unit}
        else:
            cap=re.fullmatch(r'(?:anything\\s+)?(up to\\s+\\d+(?:\\.\\d+)?\\s+'+literal+r')(?:\\s+is fine)?',answer,re.I)
            if cap:{variable}=cap[1]
"""
 assert marker in s;s=s.replace(marker,prefix+marker,1)
 if name=='X0':a=s
 else:b=s
b=b.replace('items:{ITEM:{quantity,kind,generic,qualifiers}},budget,currency', 'items:{ITEM:{quantity,kind,generic,qualifiers}},budget,budget_source,budget_quote,currency')
x.write_text(a);y.write_text(b)
