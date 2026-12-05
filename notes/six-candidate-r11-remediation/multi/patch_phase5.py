"""Preserve refusal direction and scoped informative exits; isolate env timeouts."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
def once(s,a,b):
    assert s.count(a)==1,(a[:70],s.count(a));return s.replace(a,b)
p=ROOT/'implementations/multi_optimizer/agent.py';s=p.read_text()
s=once(s,"        literal=self.simple_answer(result['observation'])\n        if literal is not True:return False", '''        literal=self.simple_answer(shopper_payload(result['observation']))
        if literal is False:return False
        if literal is not True:
            source=str(self.step);actual=reply_text(result['observation'])
            context=self.table.source_accounting.setdefault(source,{'covered':[],'clauses':[]})
            context.update(question=prompt,question_kind='need_detail',items=deepcopy(ledger.get('items')),text=actual)
            interpretation=self.infer('interpret',{'question':prompt,'kind':'need_detail','reply':shopper_payload(result['observation']),'items':self.table.items,'current_requirements':self.table.predicates,'budget':self.table.budget,'unowned_arguments':deepcopy(arguments)},validator=interpretation_valid)
            try:self.table.revise_transaction(interpretation.get('revisions',[]),source)
            except (ValueError,TypeError,KeyError):return False
            self.table.retain_source_conditions(source,interpretation.get('clauses'),'need_detail')
            self.table.retain_source_conditions(origin)
            if self.table.request_revision==epoch or any(row.get('source') in {origin,source} for row in self.table.pending):return False
            self.proposal_replies={k:v for k,v in self.proposal_replies.items() if json.loads(k)[0] not in {'approval','combined'}}
            self.emit('source_arguments_bound',source=origin,answer_source=source,purchase_authority=False)
            return True''')
s=once(s,"        self.table.retain_source_conditions(origin)\n        self.table.request_revision+=1;self.table.approved=None;self.table.quotes.clear()", "        self.table.retain_source_conditions(origin)\n        prior=ledger.get('proposal_witness',{})\n        if ledger.get('answer') is False and ledger.get('bound_direction') is False and prior.get('lines'):self.table.refused_selections.add(self.table.basket_key(prior['lines']))\n        self.table.request_revision+=1;self.table.approved=None;self.table.quotes.clear()")
# Source mathematical classes, never a courtesy/property sentence table.
s=s.replace('floor|exactly|equal to|between|range|around|approximately|about','floor|exactly|equals?(?: to)?|between|range|around|approximately|about|roughly|ideally|target')
s=s.replace(",debt['source_text'],re.I)",",debt['quote'],re.I)")
start=s.index('        for attempt in range(2):',s.index('    def call(self,action_spec'))
end=s.index('        if accepted is None:',start)
s=s[:start]+'''        dispatch_timeout=self.proxy.timeout
        for attempt in range(2):
            if self.deadline-time.monotonic()<=2:break
            pause=getattr(time,'sleep',None)
            if attempt and callable(pause) and self.deadline-time.monotonic()>3:pause(min(.05,max(0,self.deadline-time.monotonic()-3)))
            if self.deadline-time.monotonic()<=2:break
            self.proxy.timeout=min(20,max(.1,self.deadline-time.monotonic()-1))
            try:
                verbose=getattr(self.proxy,'post_verbose',None)
                if callable(verbose):
                    transport=verbose('/environment/call',json_data=deepcopy(envelope))
                    result=getattr(transport,'data',None);error=getattr(transport,'error',None)
                else:
                    result=self.proxy.post('/environment/call',json_data=deepcopy(envelope));error=None
            finally:self.proxy.timeout=dispatch_timeout
            if error is not None:continue
            if not isinstance(result,dict) or 'observation' not in result or type(result.get('finished')) is not bool:continue
            if 'step' in result and (type(result['step']) is not int or result['step']!=envelope['step']):continue
            nested=result.get('binding',{})
            if not isinstance(nested,dict) or any(k in result and result[k]!=v or k in nested and nested[k]!=v for k,v in self.binding.items()):continue
            accepted=result;break
'''+s[end:]
p.write_text(s)

p=ROOT/'implementations/multi_optimizer/alternate.py';s=p.read_text()
s=once(s,"        if result['finished'] or self.state.epoch!=epoch or plain_boolean(result['observation']) is not True:return False", '''        if result['finished'] or self.state.epoch!=epoch:return False
        vote=plain_boolean(message_value(result['observation']))
        if vote is False:return False
        if vote is not True:
            answer_source=str(self.step);record=self.state.journal[answer_source]
            record.update(question=question,question_kind='need_detail',items=deepcopy(entry.get('items')),text=scalar_reply(result['observation']))
            self.interpret_reply(message_value(result['observation']),'need_detail',question,answer_source)
            self.state.retain_instruction(answer_source)
            self.state.retain_instruction(proposal['source'])
            if self.state.epoch==epoch or any(p.get('source') in {proposal['source'],answer_source} for p in self.state.pending):return False
            self.reopen_consent();self.emit('selection_cells_bound',source=proposal['source'],answer_source=answer_source,purchase_authority=False)
            return True''')
s=once(s,"        self.state.epoch+=1;self.state.quotes.clear();self.reopen_consent()", "        self.state.epoch+=1;self.state.quotes.clear();self.reopen_consent()\n        prior=entry.get('selection_event',{})\n        if entry.get('vote') is False and entry.get('bound_direction') is False and prior.get('lines'):self.state.declined_selections.add(self.state.signature(prior['lines']))")
s=s.replace('floor|exactly|equal to|between|range|around|approximately|about','floor|exactly|equals?(?: to)?|between|range|around|approximately|about|roughly|ideally|target')
s=once(s,"        forbidden=re.search(r'(?<![\\w])(?:>=|[>≥=])|\\b(?:at least|minimum|lower limit|floor|exactly|equals?(?: to)?|between|range|around|approximately|about|roughly|ideally|target)\\b',origin_text,re.I)", "        forbidden=re.search(r'(?<![\\w])(?:>=|[>≥=])|\\b(?:at least|minimum|lower limit|floor|exactly|equals?(?: to)?|between|range|around|approximately|about|roughly|ideally|target)\\b',gap['quote'],re.I)")
start=s.index('        for attempt in range(2):',s.index('    def call(self,action,concrete'))
end=s.index('        if accepted is None:',start)
s=s[:start]+'''        timeout_before=self.proxy.timeout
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
'''+s[end:]
p.write_text(s)
