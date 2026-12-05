from pathlib import Path
for name in ['agent','alternate']:
 p=Path('implementations/multi_optimizer')/(name+'.py');s=p.read_text();m=name=='agent'
 if m:
  s=s.replace("(?:lets|allows|enables) you to? ?)","(?:lets|allows|enables) you (?:to )?)")
  s=s.replace("        if literal is False or speech_vote(actual_reply or '') is False:return False", "        if literal is False or speech_vote(actual_reply or '') is False:literal=False",1)
  s=s.replace("        ledger.setdefault('withdrawn_clauses',[]).extend(row['quote'] for row in arguments)","        ledger.setdefault('scoped_stances',[]).extend(raw.strip(' .!;,:—–-') for _,raw in proposal_source_units(original) if proposal_unit_role(raw,ledger.get('answer')) is not None)\n        ledger.setdefault('withdrawn_clauses',[]).extend(row['quote'] for row in arguments)",1)
  # Registration revision changes consent only. Existing query result coverage
  # and source semantics remain valid when no actual product requirement changed.
  needle="        self.table.request_revision+=1;self.table.approved=None;self.table.quotes.clear()\n        self.table.completed={k:v for k,v in self.table.completed.items() if not self.table.duties[k].get('repeat_on_change',True)}\n        self.proposal_replies="
  repl="        self.table.approved=None;self.table.quotes.clear()\n        self.table.completed={k:v for k,v in self.table.completed.items() if not self.table.duties[k].get('repeat_on_change',True)}\n        self.proposal_replies="
  s=s.replace(needle,repl,1)
  # avoid only the demonstrated consecutive physical read; never post-approval,
  # post-cart or a read separated by another world action.
  needle="                if to_refresh:\n                    key=to_refresh[:2]\n                    if self.available_detail"
  repl="""                if to_refresh:
                    key=to_refresh[:2]
                    offer=self.table.offers[key]
                    last=self.table.action_log[-1] if self.table.action_log else {}
                    if not approval_done and not self.table.contract.get('requires_cart') and offer.opened and offer.source==last.get('source') and last.get('role') in {'detail','offer'} and last.get('request_revision')==self.table.request_revision:
                        checked.add(key)
                        self.emit('current_physical_certificate_reused',phase='before_approval')
                        continue
                    if self.available_detail"""
  s=s.replace(needle,repl,1)
 else:
  s=s.replace("        if vote is False or response_polarity(statement or '') is False:return False", "        if vote is False or response_polarity(statement or '') is False:vote=False",1)
  s=s.replace("        self.state.instruction_coverage.setdefault(proposal['source'],{'witnesses':[]}).setdefault('withdrawn_clauses',[]).extend(c['quote'] for c in cells)","        self.state.instruction_coverage.setdefault(proposal['source'],{'witnesses':[]}).setdefault('attitudes_confirmed',[]).extend(m[0].strip(' .!;,:—–-') for m in re.finditer(r'[^.!?;\\n,—–]+(?:[!?])?',source) if selection_cell(m[0].strip(),entry.get('vote')) is not None)\n        self.state.instruction_coverage.setdefault(proposal['source'],{'witnesses':[]}).setdefault('withdrawn_clauses',[]).extend(c['quote'] for c in cells)",1)
  s=s.replace("        self.state.epoch+=1;self.state.quotes.clear();self.reopen_consent()\n        prior=entry", "        self.state.quotes.clear();self.reopen_consent()\n        prior=entry",1)
  needle="                if missing:\n                    key=(missing['id'],missing.get('sku',''))\n                    if self.read"
  repl="""                if missing:
                    key=(missing['id'],missing.get('sku',''))
                    offer=self.state.offers[key];event=self.state.journal.get(offer['source'],{})
                    if not approved and not self.state.plan.get('requires_cart') and offer['ready'] and str(self.step)==offer['source'] and event.get('role') in ('detail','offer'):
                        checked.add(key);self.emit('physical_record_reused',phase='before_approval');continue
                    if self.read"""
  s=s.replace(needle,repl,1)
  # No-progress ownership includes cart mutation generation: two identical
  # readbacks cannot keep paying for a missing variant coordinate forever.
  needle="        envelope={**self.binding,'step':self.step+1"
  extra="""        if not hasattr(self,'unchanged_reads'):self.unchanged_reads={};self.mutation_generation=0
        if action['role'] in ('cart_add','cart_remove'):self.mutation_generation+=1
"""
  s=s.replace(needle,extra+needle,1)
  needle="        self.history.append({'role':'assistant'"
  extra="""        if action['role'] in ('cart_view','detail','offer'):
            read_key=stable((concrete,self.state.epoch,self.state.revision,self.mutation_generation,accepted['observation']))
            self.unchanged_reads[read_key]=self.unchanged_reads.get(read_key,0)+1
            if self.unchanged_reads[read_key]>2:
                self.emit('blocked',reason='unchanged read cannot resolve its outstanding dependency')
                raise ValueError('bounded unchanged read debt')
"""
  s=s.replace(needle,extra+needle,1)
  s=s.replace("self.state.read_failures.add(key);offer['ready']=False", "self.state.read_failures.add(key);offer['ready']=False\n            if not hasattr(self,'read_failure_versions'):self.read_failure_versions={}\n            self.read_failure_versions[key]=(offer['stamp'],self.state.epoch,self.state.revision)",1)
  # Relevant evidence/request revisions reopen interpretation only locally.
  needle="        action=self.state.action('detail',item) or self.state.action('offer',item)"
  extra="""        previous=getattr(self,'read_failure_versions',{}).get(key)
        if previous is not None and previous!=(record['stamp'],self.state.epoch,self.state.revision):
            self.state.read_failures.discard(key)
"""
  s=s.replace(needle,extra+needle,1)
  marker='class BasketFrontierAgent:'
  s=s.replace(marker,'''COMPILE += "\\nFor independently sourced price floors, equality or total ranges, use money_bounds:[{scope:basket|item,item:exact item key when item,unit:literal unit,quote:complete exact relation,lower:{value,strict:boolean},upper:{value,strict:boolean}}], omitting absent bounds. Never disguise a lower bound as budget or a basket total as a per-item predicate. Approximate targets require money_uncertainty and a registered clarification; retain all independent hard bounds.\\n"\n\n'''+marker,1)
 p.write_text(s)
