from pathlib import Path
for name in ['agent','alternate']:
 p=Path('implementations/multi_optimizer')/(name+'.py');s=p.read_text();m=name=='agent'
 # A type label and aligned span are insufficient: the actual complete quote
 # must describe loss of this selected offer, not catalog-wide absence.
 helper=r'''
def LOSS_VALID(trigger,source):
    if trigger is None:return True
    if not isinstance(trigger,dict) or trigger.get('kind')!='selected_offer_loss' or trigger.get('from_tier')!=0 or trigger.get('to_tier')!=1:return False
    phrase=trigger.get('quote')
    if not QUOTED(phrase,source):return False
    return bool(re.fullmatch(r'If\s+(?:the\s+)?(?:selected|chosen|committed)\s+(?:offer|variant|SKU|item)\s+(?:is|becomes)\s+(?:unavailable|out of stock)\s*,?\s*(?:then\s+)?(?:buy|use|choose|take)\s+the\s+(?:next|second|alternative)\s+(?:tier|option|variant|offer)\s+instead[.!]?',phrase,re.I))

'''.replace('LOSS_VALID','selected_loss_declaration' if m else 'offer_loss_source').replace('QUOTED','quoted' if m else 'in_source')
 pos=s.index('class CandidateTable:' if m else 'class FrontierLedger:');s=s[:pos]+helper+s[pos:]
 if m:
  # Existing native fallback validates all tiers before this insertion.
  needle="            self.fallbacks[item]="
  idx=s.index(needle);s=s[:idx]+"            if not selected_loss_declaration(fallback.get('trigger'),self.query):raise ValueError('fallback trigger lacks selected-offer source authority')\n"+s[idx:]
  method='    def fallback_rank(self,lines):'
  body='''    def selected_loss_allows(self,item,rank):
        fallback=self.fallbacks.get(item,{})
        if rank!=1 or not fallback.get('trigger') or self.objective['mode']!='none':return False
        event=getattr(self,'selected_offer_events',{}).get(item)
        if not event or event['request_revision']!=self.request_revision:return False
        offer=self.offers.get(tuple(event['key']))
        if not offer or not offer.opened or offer.step<=event['step']:return False
        availability=self.stock_value(offer)
        return availability is False or number(availability) is not None and number(availability)<event['quantity']

'''
  s=s.replace(method,body+method,1)
  s=s.replace("if lower and not all(self.complete_scope(item) for item in self.items):", "if lower and not all(self.complete_scope(item) or self.selected_loss_allows(item,ranks.get(item)) for item in self.items):",1)
  needle="                lines=decision['lines']\n                self.synchronize_duties(lines)"
  extra="""                lines=decision['lines']
                if not hasattr(self.table,'selected_offer_events'):self.table.selected_offer_events={}
                for line in lines:
                    item=str(line['item'])
                    if self.table.fallback_rank([line]).get(item)==0:
                        prior=self.table.selected_offer_events.get(item)
                        if not prior or tuple(prior['key'])!=(line['id'],line.get('sku','')) or prior['request_revision']!=self.table.request_revision:
                            self.table.selected_offer_events[item]={'key':[line['id'],line.get('sku','')],'quantity':line['quantity'],'request_revision':self.table.request_revision,'step':self.step}
                self.synchronize_duties(lines)"""
  s=s.replace(needle,extra,1)
  # Native terminal representation inserts the grounded value before validation.
  old="        result={'tool':action['tool'],'args':args}\n        return result if self.valid_action(result) else None"
  new="        result={'tool':action['tool'],'args':args}\n        if action.get('role')=='purchase' and lines is not None:result=self.justified_purchase(action,result,lines)\n        return result if result and self.valid_action(result) else None"
  s=s.replace(old,new,1)
  s=s.replace("_COMPILE += ","_COMPILE += \"Optional fallbacks.trigger={kind:selected_offer_loss,quote,from_tier:0,to_tier:1} only represents a complete explicit selected/chosen-offer-loss contingency; ordinary global preferences retain completeness proof. Never use a trigger label to reinterpret catalog-wide absence. "+'"\n_COMPILE += ',1)
 else:
  idx=s.index("            self.fallback[item]=deepcopy(fallback)")
  s=s[:idx]+"            if not offer_loss_source(fallback.get('trigger'),self.request):raise ValueError('selected-offer fallback is not explicitly sourced')\n"+s[idx:]
  method='    def fallback_rank(self,lines):'
  body='''    def offer_loss_ready(self,item,tier):
        rule=self.fallback.get(item,{})
        if tier!=1 or not rule.get('trigger') or self.objective['mode']!='none':return False
        selected=getattr(self,'committed_offers',{}).get(item)
        if not selected or selected['epoch']!=self.epoch:return False
        record=self.offers.get(tuple(selected['key']))
        if not record or not record['ready'] or int(record['source'])<=selected['step']:return False
        available,_=self.value(record,'@stock')
        return available is False or dec(available) is not None and dec(available)<selected['quantity']

'''
  s=s.replace(method,body+method,1)
  s=s.replace("if not all(self.complete(item) for item in self.items):return {'state':'unknown','lines':frontier[0][0],'pending':unknown,'reason':'preferred tiers lack complete coverage'}", "if not all(self.complete(item) or self.offer_loss_ready(item,ranks.get(item)) for item in self.items):return {'state':'unknown','lines':frontier[0][0],'pending':unknown,'reason':'preferred tiers lack complete coverage'}",1)
  needle="                lines=decision['lines'];signature=self.state.signature(lines)"
  extra="""                lines=decision['lines'];signature=self.state.signature(lines)
                if not hasattr(self.state,'committed_offers'):self.state.committed_offers={}
                for line in lines:
                    item=str(line['item'])
                    if self.state.fallback_rank([line]).get(item)==0:
                        prior=self.state.committed_offers.get(item)
                        if not prior or tuple(prior['key'])!=(line['id'],line.get('sku','')) or prior['epoch']!=self.state.epoch:
                            self.state.committed_offers[item]={'key':[line['id'],line.get('sku','')],'quantity':line['quantity'],'epoch':self.state.epoch,'step':self.step}"""
  s=s.replace(needle,extra,1)
  old="        result={'tool':action['tool'],'args':args}\n        return result if self.valid(result) else None"
  new="        result={'tool':action['tool'],'args':args}\n        if action.get('role')=='purchase' and lines is not None:result=self.purchase_reason(action,lines,result)\n        return result if result and self.valid(result) else None"
  s=s.replace(old,new,1)
  s=s.replace('COMPILE += ', 'COMPILE += "A fallback trigger:{kind:selected_offer_loss,quote,from_tier:0,to_tier:1} needs an explicit complete selected/chosen-offer contingency. Do not convert a global preference into a selected offer condition; ordinary tiers retain exhaustive proof. "\nCOMPILE += ',1)
 p.write_text(s)
