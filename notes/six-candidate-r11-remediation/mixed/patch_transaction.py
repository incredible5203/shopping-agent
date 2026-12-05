"""Native transaction observation/freshness work; no optional-policy method edits."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];p=ROOT/'implementations/mixed_adaptive/alternate.py';s=p.read_text()
def replace(a,b):
 global s
 assert a in s,a[:90]
 s=s.replace(a,b)
replace("        self.profile_resample = 0", "        self.profile_resample = 0\n        self.cart_offer_floors = {}")
replace("        staged.reconcile_sources()\n        self.__dict__.update(staged.__dict__)", "        staged.reconcile_sources()\n        staged.reconcile_interpretation_debts()\n        self.__dict__.update(staged.__dict__)")
# Actual category semantics are a supplied read binding, never a title-word route.
replace("            answers.append(confirmation[1] if confirmation and confirmation[0] in {self.membership_stamp(key),self.listing_stamp(key)} else None)", "            category=product.get('category');intent=self.goals['items'][item]\n            qualifiers=intent.get('qualifiers',{})\n            category_match=isinstance(category,str) and category.casefold().strip()==intent['kind'].casefold().strip() and isinstance(qualifiers,dict) and all(product.get('attributes',{}).get(field)==value for field,value in qualifiers.items())\n            answers.append(confirmation[1] if confirmation and confirmation[0] in {self.membership_stamp(key),self.listing_stamp(key)} else True if category_match else None)")
replace("'raw':copy.deepcopy(raw)}", "'raw':copy.deepcopy(raw),'category':observed_field('category')}")
# Membership must retain category dependency when no shopper certificate exists.
replace("for name in ('attributes','title','price','stock','currency','seller','opened')", "for name in ('attributes','title','price','stock','currency','seller','opened','category')")
replace("return encoded({'identity':tuple(key),'title':record.get('title'),'attributes':record.get('attributes')})", "return encoded({'identity':tuple(key),'title':record.get('title'),'attributes':record.get('attributes'),'category':record.get('category')})")
helper='''    def cart_offer_current(self, lines):
        return all(self.listings.get((line['id'],line.get('sku','')),{}).get('step',-1)>=self.cart_offer_floors.get((line['id'],line.get('sku','')),0) for line in lines)

    def recover_current_offer(self, proposed):
        """Mandatory exact offer debt, including worlds without an approval duty."""
        if self.accepted_order or self.unknown_order:return proposed
        lines=self.actual_cart or []
        for line in lines:
            key=(line['id'],line.get('sku',''));row=self.listings.get(key,{})
            if row.get('step',-1)>=self.cart_offer_floors.get(key,0):continue
            source=self.documents.get(row.get('source'),{});prior=source.get('action')
            if isinstance(prior,dict):
                try:
                    interface=self.interface(prior['tool'],prior['args'])
                    if interface['effect'] in {'inspect','offer'}:
                        action=copy.deepcopy(prior);action.pop('question',None);action['optional']=False
                        self.safety(action);return action
                except (ContractError,ValueError,TypeError,KeyError,IndexError):pass
            for interface in self.interfaces:
                slots=interface.get('slots',{})
                if interface['effect'] not in {'inspect','offer'} or not slots.get('id'):continue
                action={'tool':interface['tool'],'args':copy.deepcopy(interface.get('when',{})),'optional':False}
                try:
                    self.assign(action['args'],slots['id'],key[0])
                    if slots.get('sku'):self.assign(action['args'],slots['sku'],key[1])
                    self.safety(action);return action
                except (ContractError,ValueError,TypeError,KeyError,IndexError):continue
        return proposed

    def reconcile_interpretation_debts(self):
        for source,debt in list(self.pending.items()):
            if debt.get('kind')!='interpretation':continue
            key=tuple(debt.get('key',[]));row=self.listings.get(key,{})
            if len(key)==2 and row.get('opened') and row.get('step',-1)>debt.get('step',self.step):self.pending.pop(source,None)

    def cart_result_offers(self, action, interface, data, source):
        """Use actually observed current row fields or retain an offer read debt.

        Field paths come from real observation bindings. Historical price_at_add
        never refreshes current payable. Unknown target/event scope invalidates
        conservatively and cannot assert a price or stock fact.
        """
        if not isinstance(data,dict):return
        effect=interface['effect'];read=interface.get('read',{})
        if effect in {'cart_insert','cart_remove'}:
            for line in self.actual_cart or []:self.cart_offer_floors[(line['id'],line.get('sku',''))]=self.step
        if effect in {'cart_insert','cart_remove','cart_read'}:
            rows=locate(data,read.get('cart_lines'))
            for actual in rows if isinstance(rows,list) else []:
                if not isinstance(actual,dict):continue
                identifier=locate(actual,read.get('id'));sku=locate(actual,read.get('sku'),'')
                if identifier is None:continue
                key=(str(identifier),str(sku or ''));listing=self.listings.get(key)
                if listing is None:continue
                prior=self.documents.get(listing.get('source'),{}).get('action',{})
                try:binding=self.interface(prior.get('tool'),prior.get('args',{})).get('read',{})
                except ContractError:binding={}
                bound_stock=read.get('cart_stock') or binding.get('variant_stock',binding.get('stock'))
                bound_currency=read.get('cart_currency') or binding.get('variant_currency',binding.get('currency'))
                stock=stock_amount(locate(actual,bound_stock))
                currency=locate(actual,bound_currency)
                price_path=read.get('cart_price')
                if price_path is None:
                    old_path=binding.get('variant_price',binding.get('price'))
                    if isinstance(old_path,list) and len(old_path)==1 and isinstance(old_path[0],str):price_path=['current_'+old_path[0]]
                price=scoped_number(locate(actual,price_path),str(currency or ''))
                if stock is not None:listing['stock']=stock
                if price is not None and price>=0 and isinstance(currency,str) and currency:
                    listing['price']=price;listing['currency']=currency
                if stock is not None and price is not None and price>=0 and currency:
                    listing['step']=self.step
        event=data.get('market_event',data.get('event'))
        if isinstance(event,dict) and any(field in event for field in ('new_price','in_stock_after')):
            target=event.get('target',{})
            identifier=target.get('product_id',target.get('id')) if isinstance(target,dict) else None
            sku=target.get('sku') if isinstance(target,dict) else None
            if identifier is None:identifier=event.get('id',locate(action['args'],interface.get('slots',{}).get('id')))
            if sku is None:sku=event.get('sku',locate(action['args'],interface.get('slots',{}).get('sku')))
            for key,listing in self.listings.items():
                if identifier is not None and key[0]!=str(identifier) or sku is not None and key[1]!=str(sku):continue
                self.cart_offer_floors[key]=self.step
                stock=stock_amount(event.get('in_stock_after'));price=scoped_number(event.get('new_price'),str(event.get('currency','')))
                if stock is not None:listing['stock']=stock
                if price is not None and price>=0 and event.get('currency'):
                    listing['price']=price;listing['currency']=event['currency']
                # A partial event changes known facts but does not refresh the
                # unreported coordinates. Re-read before any next commitment.
                if stock is not None and price is not None and event.get('currency'):listing['step']=self.step
            self.approved=None;self.offer_quotes.clear()

'''
replace('    def response_recovery(self, proposed):',helper+'    def response_recovery(self, proposed):')
replace("    def response_recovery(self, proposed):\n        for source,obligation", "    def response_recovery(self, proposed):\n        refreshed=self.recover_current_offer(proposed)\n        if encoded(refreshed)!=encoded(proposed):return refreshed\n        for source,obligation")
replace("        if effect == 'purchase':\n            lines = self.action_lines(action,interface)", "        if effect == 'purchase':\n            lines = self.action_lines(action,interface)\n            if not self.cart_offer_current(lines):raise ContractError('selected exact SKU needs current stock and price after cart mutation')")
replace("                    if not lines or preview.feasible(lines,require_cart=self.goals.get('requires_cart',False)) is not True:raise ContractError('approval requires a verified exact feasible proposal')", "                    if not lines or not self.cart_offer_current(lines) or preview.feasible(lines,require_cart=self.goals.get('requires_cart',False)) is not True:raise ContractError('approval requires a verified exact feasible proposal')")
# Append actual source dependency/read accounting BEFORE the interpretation bound.
replace("        interpretable=bounded_tree(data)", """        if interface['effect']=='ask':
            payload=reply_envelope(data)
            if payload is None:
                self.step+=1;self.questions+=1
                source='s'+str(self.step)
                self.documents[source]={'role':'store','value':copy.deepcopy(data),'step':self.step,'action':copy.deepcopy(action),'effect':'message_delivery'}
                self.diagnostics.append('Message returned delivery/error metadata without an actual shopper reply.')
                return source
            data=payload
        interpretable=bounded_tree(data)""")
replace("            if not finished:self.pending['interpretation:'+str(self.step)]={'kind':'interpretation','material':True}", """            if not finished:
                key=(str(locate(action.get('args',{}),interface.get('slots',{}).get('id'),'')),str(locate(action.get('args',{}),interface.get('slots',{}).get('sku'),'') or ''))
                self.pending['interpretation:'+str(self.step)]={'kind':'interpretation','material':True,'key':key,'step':self.step}
                context=encoded((action['tool'],action['args'],self.revision,self.cart_epoch,self.approved,[(key,self.listing_stamp(key)) for key in sorted(self.listings)]))
                self.read_counts[context]=self.read_counts.get(context,0)+1""")
replace("        new_facts=encoded([(key,self.listing_stamp(key)) for key in sorted(self.listings)])", "        self.cart_result_offers(action,interface,data,source)\n        self.reconcile_interpretation_debts()\n        new_facts=encoded([(key,self.listing_stamp(key)) for key in sorted(self.listings)])")
# Keep a current exact offer debt in the real reserve without changing menu policy.
replace("        return {'steps':steps,'messages':messages}", "        steps+=sum(1 for line in self.actual_cart or [] if not self.cart_offer_current([line]))\n        return {'steps':steps,'messages':messages}")
p.write_text(s)
# Existing X0 supports supplied authority certificates; allow exact observed category
# evidence without substituting a profile label/title synonym for membership.
p=ROOT/'implementations/mixed_adaptive/agent.py';s=p.read_text()
replace("        entry = self.memberships.get((*key, item))", "        if isinstance(product.category,str) and product.category.casefold().strip()==intent['kind'].casefold().strip() and all(state.engine._field(key,field)[0]==value for field,value in intent.get('qualifiers',{}).items()):return 'member'\n        entry = self.memberships.get((*key, item))")
p.write_text(s)
