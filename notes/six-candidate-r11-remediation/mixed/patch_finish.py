from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
p=ROOT/'implementations/mixed_adaptive/agent.py';s=p.read_text()
s=s.replace("op is eq/ne/lt/le/gt/ge/one_of.","op is eq/ne/lt/le/gt/ge/one_of/contains/not_contains.")
s=s.replace("exact Python character offsets", "mechanical Python character offsets (derived by the runtime for unique quotes)")
# Avoid treating a nondelivered shopper message as a repeatable evidence question.
a="        if kind == 'message':\n            if procedure_id and any(key not in self.money_answers"
b="        if kind == 'message':\n            if any(row.get('kind')=='message_delivery' and _stable((row.get('tool'),row.get('args')))==signature for row in self.sources.values()):return False,'this exact message already returned no actual shopper reply; choose other justified work'\n            if procedure_id and any(key not in self.money_answers"
assert a in s;s=s.replace(a,b)
# Describe precisely what an absent optional patch and replacement role array mean.
pos=s.index('\nclass InferenceModelPolicy:')
s=s[:pos]+"\n_PLANNER += '\\nAuthoritative patch envelope: omitted keys retain prior committed values. roles is a COMPLETE replacement array, not a delta; re-send all still-valid tool roles when changing it. Never omit requirements or duties to repair another field. expected_quantities, candidate_items and record_bindings are objects and cannot be null; null nested binding paths mean unbound, never proof. Null optional variant/cart/cost/coverage objects are treated as omission and cannot erase established rules. For observed membership use exact source-backed category/kind equality with all requested qualifiers, a supplied authority certificate, or a fresh scoped shopper answer; title words/profile labels alone are insufficient. Shopper delivery/error metadata is not a new shopper condition. A registered argument-withdrawal question names the exact retained source units; Yes withdraws only those units and never grants purchase permission. For a registered financial debt, state a complete precise relation over the same literal operands/unit; different amounts/units or withdrawal of established bounds require explicit correction authority. Keep all residual clauses separate.'\n"+s[pos:]
p.write_text(s)
p=ROOT/'implementations/mixed_adaptive/alternate.py';s=p.read_text()
s=s.replace("            if row.get('step',-1)>=self.cart_offer_floors.get(key,0):continue", "            if row.get('step',-1)>=self.cart_offer_floors.get(key,0):continue\n            stock=row.get('stock');needed=sum(part['quantity'] for part in lines if (part['id'],part.get('sku',''))==key)\n            if stock is False or type(stock) is int and stock<needed:continue")
# Register post-cart proof as a mandatory reserve, and classify legacy optional work
# by actual dependencies rather than trusting optional:false.
a="        if effect in {'discover','inspect','offer'} and action.get('optional') and self.limit-self.step <= self.reserve()['steps']:"
b="""        remaining=self.limit-self.step
        if effect in {'discover','inspect','offer'} and remaining<=self.reserve()['steps'] and not action.get('optional'):
            actual_duty=self.duty_binding(action,interface)
            identifier=locate(args,interface.get('slots',{}).get('id'))
            sku=locate(args,interface.get('slots',{}).get('sku'),'')
            key=(str(identifier),str(sku or '')) if identifier is not None else None
            current=self.actual_cart or []
            scope=[line for line in current if key is not None and (line['id'],line.get('sku',''))==key]
            # Existing inspect bindings may encode only result paths. Their
            # actually delivered same-call read remains exact evidence of ID.
            if key is None:
                for line in current:
                    row=self.listings.get((line['id'],line.get('sku','')),{})
                    if self.documents.get(row.get('source'),{}).get('action',{}).get('args')==args:scope.append(line)
            required_offer=scope and (not self.cart_offer_current(scope) or self.approved is not None and any(self.listings[(line['id'],line.get('sku',''))]['step']<=self.approved['step'] for line in scope))
            required_offer=required_offer or scope and self.goals.get('requires_quote') and self.payable(current) is None
            if not (actual_duty and actual_duty.get('required',True) or required_offer):raise ContractError('unbound exploration consumes actual finishing reserve')
        if effect in {'discover','inspect','offer'} and action.get('optional') and self.limit-self.step <= self.reserve()['steps']:"""
assert a in s;s=s.replace(a,b)
# Preserve original reserve semantics for required read paths. Optional menu still
# validates on clones and performs ordinary live safety afterwards.
pos=s.index('\nclass TransactionWorkflow:')
s=s[:pos]+"\nINSTRUCTIONS += '\\nCurrent envelope: omitted goals are retained; re-emitting numerically identical finite goals is an echo, but actual changed goals need sourced updates. interfaces is a complete replacement array. read.category may bind the actual product category for exact requested-kind membership with all qualifiers preserved; profile labels/title substrings are not identity proof. Cart read paths may bind cart_price, cart_stock and cart_currency only to actually returned CURRENT fields, never price_at_add. Every cart mutation requires current exact SKU/quantity stock and payable proof before approval/purchase even without an approval duty; include the real supported read if unresolved. Delivery acknowledgement/error metadata is not shopper consent or a condition. For argument uncertainty, preserve exact units until an informative source decision or registered exact withdrawal, independently of any meaning-only vote. A precise same-operand/unit financial relation answers its registered question; existing lower/equality conditions and conservative plan caps remain. Use answer pieces for the actual observed property, including value selection tied to that item; own every extra clause separately.'\n"+s[pos:]
p.write_text(s)
