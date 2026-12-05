"""Apply native R11 source-argument and monetary-scope repairs (development tool)."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]

def replace(text,old,new):
    assert text.count(old)==1,(old[:90],text.count(old))
    return text.replace(old,new)

p=ROOT/'implementations/multi_optimizer/agent.py';s=p.read_text()
s=replace(s,"IMPLEMENTATION_ID = 'multi_optimizer.constraint_table.v14'","IMPLEMENTATION_ID = 'multi_optimizer.constraint_table.v15'")
s=replace(s,'def opaque_response_head(clause):', '''def unowned_selection_arguments(clause,ledger):
    """Retain open command objects and every unowned sibling of a closed act.

    Unknown introductory words have no independently proven social/property
    role. They therefore require informative evidence or actual withdrawal;
    a meaning-only answer cannot silently consume them.
    """
    if type(ledger.get('answer')) is not bool:return []
    cells=proposal_source_units(clause)
    roles=[proposal_unit_role(raw,ledger['answer']) for _,raw in cells]
    purchase=r'(?:buy|order|purchase|acquire|obtain|get|take|pick|choose|select)'
    closed=any(role and re.search(r'\\b'+purchase+r'\\b',raw,re.I) for (_,raw),role in zip(cells,roles))
    result=[]
    for (offset,raw),role in zip(cells,roles):
        if role is not None:continue
        fragment=raw.strip(' .!;,:—–-')
        if not fragment:continue
        # A non-deictic command object remains unowned even if its model row
        # calls the whole command an approval. No product vocabulary is used.
        open_object=re.search(r'\\b'+purchase+r'\\s+\\S',fragment,re.I)
        nominal=re.search(r'\\bones?\\b',fragment,re.I)
        if closed or open_object or nominal:
            start=clause.find(fragment,offset)
            result.append({'quote':fragment,'span':[start,start+len(fragment)]})
    return result


def opaque_response_head(clause):''')
old="'material_dependency':source_obligation(clause,ledger,accounting,self.offers.values()),"
s=replace(s,old,"'argument_scope':unowned_selection_arguments(clause,ledger) if not source_obligation(clause,ledger,accounting,self.offers.values()) else [],'material_dependency':source_obligation(clause,ledger,accounting,self.offers.values()) or bool(unowned_selection_arguments(clause,ledger)),")
s=replace(s,"                revision['detail_only']=True\n                if revision.get('reply_scope')", "                revision['detail_only']=True\n                if revision.get('argument_scope'):\n                    return self.withdraw_unowned_arguments(revision)\n                if revision.get('reply_scope')")
s=replace(s,'    def choose_acquisition(self):', '''    def withdraw_unowned_arguments(self,revision):
        """One actual scoped withdrawal question, never a renamed meaning Yes."""
        origin=revision['source'];ledger=self.table.source_accounting.get(origin,{})
        original=reply_text(self.table.sources.get(origin));arguments=revision.get('argument_scope',[])
        if not original or not arguments:return False
        if any(not quoted(row.get('quote'),original) for row in arguments):return False
        reserve,_=self.reserve(optional_change=True)
        if self.maximum-self.step<=reserve+1:return False
        action=self.table.action('message')
        prompt='Do you withdraw only these unresolved additional selection arguments '+canonical([r['quote'] for r in arguments])+' from your reply '+canonical(original)+', retaining all prior requirements '+canonical({'items':self.table.items,'predicates':self.table.predicates,'budget':self.table.budget})+'? If any is required, state its exact property and value instead. This is a withdrawal question, not a meaning question or purchase permission.'
        concrete=self.table.instantiate(action,text=prompt)
        if not concrete:return False
        epoch=self.table.request_revision
        revision['withdrawal_registration']={'question':prompt,'origin':origin,'arguments':deepcopy(arguments),'revision':epoch}
        result=self.call(action,concrete)
        if result['finished'] or self.table.request_revision!=epoch:return False
        literal=self.simple_answer(result['observation'])
        if literal is not True:return False
        ledger.setdefault('withdrawn_clauses',[]).extend(row['quote'] for row in arguments)
        self.table.retain_source_conditions(origin)
        self.table.request_revision+=1;self.table.approved=None;self.table.quotes.clear()
        self.table.completed={k:v for k,v in self.table.completed.items() if not self.table.duties[k].get('repeat_on_change',True)}
        self.proposal_replies={k:v for k,v in self.proposal_replies.items() if json.loads(k)[0] not in {'approval','combined'}}
        self.emit('source_arguments_withdrawn',source=origin,answer_source=str(self.step),purchase_authority=False)
        return True

    def choose_acquisition(self):''')
# Denial owns the complete comparison, including its lexical predicate.
s=s.replace("(?:do not|don't|never|not)\\s+(?:(?:spend|pay|go|going)\\s+)?", "(?:do not|don't|cannot|can't|will not|won't|should not|shouldn't|never|not)\\s+(?:(?:spend|pay|cost|go|going)\\s+)?")
s=replace(s,"        before=text[:term.start()];after=text[term.end():]", "        before=text[:term.start()];after=text[term.end():]\n        before=re.sub(r'\\bnothing\\s+(?=(?:over|above)\\s*$)','not ',before,flags=re.I)")
# Fresh same-operand readback may resolve a genuinely unknown relation, but
# cannot erase any known non-upper mathematical relation or original sibling.
s=replace(s,"        if (not upper or not debt['single_operand']) and not corrected:return False", "        prohibited=re.search(r'(?<![\\w])(?:>=|[>≥=])|\\b(?:at least|minimum|lower limit|floor|exactly|equal to|between|range|around|approximately|about)\\b',debt['source_text'],re.I)\n        try:bound_strictness(debt['source_text'],debt['budget']['value'],debt['budget']['unit'],self.table.contract)\n        except ValueError:prohibited=True\n        if (not debt['single_operand'] or prohibited and not upper) and not corrected:return False")
p.write_text(s)

p=ROOT/'implementations/multi_optimizer/alternate.py';s=p.read_text()
s=replace(s,"IMPLEMENTATION_ID = 'multi_optimizer.basket_frontier.v12'","IMPLEMENTATION_ID = 'multi_optimizer.basket_frontier.v13'")
s=replace(s,'def unknown_selection_head(part):', '''def open_selection_cells(part,event):
    """Return exact still-unowned object/prefix cells beside a selection act."""
    if type(event.get('vote')) is not bool:return []
    cells=[m for m in re.finditer(r'[^.!?;\\n,—–]+(?:[!?])?',part) if m[0].strip()]
    frames=[selection_cell(m[0].strip(),event['vote']) for m in cells]
    verbs=r'(?:buy|order|purchase|acquire|obtain|get|take|pick|choose|select)'
    anchored=any(frame and re.search(r'\\b'+verbs+r'\\b',m[0],re.I) for m,frame in zip(cells,frames))
    unbound=[]
    for match,frame in zip(cells,frames):
        if frame is not None:continue
        text=match[0].strip(' .!;,:—–-')
        if not text:continue
        if anchored or re.search(r'\\b'+verbs+r' +\\S',text,re.I) or re.search(r'\\bones?\\b',text,re.I):
            start=part.find(text,match.start());unbound.append({'quote':text,'range':[start,start+len(text)]})
    return unbound


def unknown_selection_head(part):''')
s=replace(s,"'material_cell':material_instruction(part,entry,dispositions,self.offers.values()),", "'open_arguments':open_selection_cells(part,entry) if not material_instruction(part,entry,dispositions,self.offers.values()) else [],'material_cell':material_instruction(part,entry,dispositions,self.offers.values()) or bool(open_selection_cells(part,entry)),")
s=replace(s,"                    proposal['detail_only']=True\n                    if proposal.get('response_scope')", "                    proposal['detail_only']=True\n                    if proposal.get('open_arguments'):\n                        if self.resolve_open_arguments(proposal):continue\n                    if proposal.get('response_scope')")
s=replace(s,'    def settle_monetary_gap(self,gap):', '''    def resolve_open_arguments(self,proposal):
        entry=self.state.journal.get(proposal['source'],{});source=scalar_reply(entry.get('observation'))
        cells=proposal.get('open_arguments',[])
        if not source or not cells or any(not in_source(c.get('quote'),source) for c in cells):return False
        finish=2+2*len(self.state.items)+sum(k not in self.state.done for k in self.state.duties)
        if self.maximum-self.step<=finish or self.allowance()<=0:return False
        question='Do you withdraw these exact unresolved selection cells '+stable([c['quote'] for c in cells])+' from '+stable(source)+', preserving all earlier requirements '+stable({'items':self.state.items,'rules':self.state.rules,'budget':self.state.budget})+'? If one is required, state its exact property and value. This explicitly asks for withdrawal, not the meaning of your approval. It is not consent to order.'
        action=self.state.action('message');concrete=self.state.concrete(action,text=question)
        if not concrete:return False
        epoch=self.state.epoch
        proposal['withdrawal_binding']={'question':question,'source':proposal['source'],'cells':deepcopy(cells),'epoch':epoch}
        result=self.call(action,concrete)
        if result['finished'] or self.state.epoch!=epoch or plain_boolean(result['observation']) is not True:return False
        self.state.instruction_coverage.setdefault(proposal['source'],{'witnesses':[]}).setdefault('withdrawn_clauses',[]).extend(c['quote'] for c in cells)
        self.state.retain_instruction(proposal['source'])
        self.state.epoch+=1;self.state.quotes.clear();self.reopen_consent()
        self.state.done={k:v for k,v in self.state.done.items() if not self.state.duties[k].get('repeat_on_change',True)}
        self.emit('selection_cells_withdrawn',source=proposal['source'],answer_source=str(self.step),purchase_authority=False)
        return True

    def settle_monetary_gap(self,gap):''')
s=s.replace("(?:not|never|do not|don't)\\s+(?:(?:spend|pay|going|go)\\s+)?", "(?:not|never|do not|don't|cannot|can't|will not|won't|should not|shouldn't)\\s+(?:(?:spend|pay|cost|going|go)\\s+)?")
s=replace(s,"        prefix=statement[:operand.start()];suffix=statement[operand.end():]", "        prefix=statement[:operand.start()];suffix=statement[operand.end():]\n        prefix=re.sub(r'\\bnothing +(?=(?:over|above) *$)','not ',prefix,flags=re.I)")
s=replace(s,"        if (not upper_direction or not gap['single_operand']) and replacement is None:return False", "        forbidden=re.search(r'(?<![\\w])(?:>=|[>≥=])|\\b(?:at least|minimum|lower limit|floor|exactly|equal to|between|range|around|approximately|about)\\b',origin_text,re.I)\n        try:money_operator(origin_text,gap['original']['value'],gap['original']['unit'],self.state.plan)\n        except ValueError:forbidden=True\n        if (not gap['single_operand'] or forbidden and not upper_direction) and replacement is None:return False")
p.write_text(s)
