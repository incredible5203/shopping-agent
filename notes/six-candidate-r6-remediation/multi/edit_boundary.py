from pathlib import Path
R=Path(__file__).resolve().parents[3]
p=R/'implementations/multi_optimizer/agent.py'
s=p.read_text();s=s.replace("multi_optimizer.constraint_table.v8","multi_optimizer.constraint_table.v9")
s=s.replace("not quoted(str(value),quote)","not re.search(r'(?<!\\w)'+re.escape(str(value))+r'(?!\\w)',quote,re.I)",1)
s=s.replace("quote,question=''):\n    \"\"\"Own one atomic", "quote,question='',field=''):\n    \"\"\"Own one atomic",1)
s=s.replace("subject in {'it','that','this'} or local_short", "subject in {'it','that','this'} or local_short or field and subject in {'that '+normalized(field.replace('_',' ')),'this '+normalized(field.replace('_',' '))} and normalized(field.replace('_',' ')) in normalized(question)",1)
s=s.replace("def fact_reply(value,proposed,actual,expected,operator,quote,question=''):","def fact_reply(value,proposed,actual,expected,operator,quote,question='',field=''):")
s=s.replace("fact_span(value,proposed,actual,expected,operator,quote,question)","fact_span(value,proposed,actual,expected,operator,quote,question,field)")
s=s.replace("predicate['op'],reply.get('quote'),text)","predicate['op'],reply.get('quote'),text,predicate['field'])")
s=s.replace("not (?:this|that) one)","not (?:this|that)(?: one)?)")
s=s.replace("pass on (?:this|that) one|not (?:this|that) one)","pass(?: on (?:this|that)(?: one)?)?|not (?:this|that)(?: one)?)")
# A distinct handoff: source-grounded typed events are not decoded by the legacy courtesy grammar.
pos=s.index('\ndef local_stance(')
s=s[:pos]+'''
def bound_proposal_event(quote,vote,ledger,claims,values):
    """Consume an already question-bound model act, then audit its source footprint.

    This is not a second language interpreter: the model owns the act. The
    controller owns the target, independent source clauses and material facts.
    Extra witness fields are fallible extraction claims, never global coverage.
    """
    if type(vote) is not bool or not isinstance(quote,str) or not quote.strip():return None
    target=ledger.get('response_target')
    witnesses=[r.get('ownership') for r in claims if isinstance(r,dict) and r.get('quote')==quote and 'ownership' in r]
    for witness in witnesses:
        if not isinstance(witness,dict) or witness.get('target')!=target or witness.get('actor')!='shopper' or witness.get('object')!='current_proposal' or witness.get('decision')!=('approve' if vote else 'refuse') or witness.get('residual')!=[] or witness.get('dependencies')!=[]:return None
        if witness.get('span')!=[ledger['text'].find(quote),ledger['text'].find(quote)+len(quote)]:return None
    fragments=[p.strip(' .!;:—–-') for p in re.split(r'[.!?;\\n,—–]|\\b(?:but|also|and)\\b',quote,flags=re.I) if p.strip(' .!;:—–-')]
    for fragment in fragments:
        t=normalized(fragment.replace('’',"'"))
        t=re.sub(r"\\b(i|that|it)'m\\b",r'\\1 am',t)
        t=re.sub(r"\\b(i|we)'ll\\b",r'\\1 will',t)
        t=re.sub(r"\\b(it|that|this)'s\\b",r'\\1 is',t)
        if re.search(r'[^a-z0-9 \\'-]',t) or re.search(r'\\d|\\?|\\b(?:if|unless|provided|assuming|must|should|need|require|want|include|deliver|ship|arrive|wrap|ensure|without|within|under|over|before|after)\\b',t):return None
        if re.search(r"\\b(?:repaint|paint|discard|destroy|cancel|return|exchange)\\b",t):return None
        # A value/property assertion keeps its independent material ownership,
        # even if a dishonest complete record calls the whole reply an answer.
        for value in values:
            if value and re.search(r'(?<!\\w)'+re.escape(value)+r'(?!\\w)',t,re.I):return None
        direction=speech_vote(fragment)
        if direction is not None and direction is not vote:return None
        # Unknown nominal tails and ungrounded imperatives do not inherit an act.
        anchor=re.search(r"\\b(?:i|me|my|we|us|you|your|it|them|this|that|proceed|purchase|buy|order|plan|selection|proposal)\\b",t)
        particle=re.fullmatch(r'(?:yes|yeah|yep|yup|no|nah|nope|okay|ok|alright|sure|certainly|absolutely|right|fine|great|perfect|please|thanks|thank you|of course|hmm)(?: thing)?',t)
        if not anchor and not particle:return None
        if re.match(r'^(?:a|an|the|with)\\b',t):return None
        # A model cannot turn an unfamiliar physical/personal attribute into
        # permission just by supplying a complete record. These ambiguous
        # assertions require a genuine explicit permission clause separately.
        if re.fullmatch(r'(?:this|that|it) [a-z]+(?: [a-z]+ly)? me(?: [a-z]+ly)?',t) and proposal_orientation(t) is None:return None
        if re.search(r'\\bi am [a-z]+(?: with| about)\\b',t) and proposal_orientation(t) is None:return None
        if re.search(r'\\b(?:it|that|this)(?: one)? is (?:a|an|the)\\b',t) and not re.search(r'\\b(?:plan|selection|proposal|one i)\\b',t):return None
    return {'role':'model_proposal_act','decision':vote,'target':deepcopy(target),'clauses':fragments,'ownership':deepcopy(witnesses)}

''' +s[pos:]
s=s.replace("parts=proposal_parts(quote)\n            if parts is None", "values=[str(v) for offer in self.offers.values() for f,v in offer.values.items() if not f.startswith('@') and isinstance(v,str)]\n            parts=bound_proposal_event(quote,ledger['answer'],ledger,accounting or [],values)\n            if parts is None")
s=s.replace(" or any(part.get('decision',ledger['answer']) is not ledger['answer'] for part in parts)","")
start=s.index("            if role in {'approval','combined'}:\n                for proposal in accounting or []:",s.index('def retain_source_conditions'))
end=s.index("            for preference in ledger.get('no_preference',[]):",start)
s=s[:start]+s[end:]
s=s.replace("        context['items']=[str(item)]", "        context['text']=reply_text(result['observation'])\n        context['items']=[str(item)]",1)
s=s.replace("        response=result['observation']\n        declaration=", "        context['response_target']=canonical({'question':text,'kind':kind,'items':context['items'],'proposal':context.get('proposal_witness'),'payable':context.get('payable'),'unit':context.get('unit'),'source':source})\n        response=result['observation']\n        declaration=",1)
s=s.replace("'clarification':clarification},validator=interpretation_valid)","'clarification':clarification,'response_target':context['response_target']},validator=interpretation_valid)",1)
s=s.replace("_INTERPRET += ''' Source accounting:","_INTERPRET += ''' Optional ownership on an answer clause is {target:the supplied response_target verbatim,span:[exact start,end],actor:shopper,object:current_proposal,decision:approve|refuse,dependencies:[],residual:[]}. Report substantive dependencies and residuals explicitly instead of claiming empty arrays. It certifies extraction scope only, not truth; never invent consent. Source accounting:")
p.write_text(s)
p=R/'implementations/multi_optimizer/alternate.py';s=p.read_text().replace('multi_optimizer.basket_frontier.v6','multi_optimizer.basket_frontier.v7')
s=s.replace("not in_source(str(wanted),fragment)","not re.search(r'(?<!\\w)'+re.escape(str(wanted))+r'(?!\\w)',fragment,re.I)",1)
s=s.replace("def explanation_fragment(response,vote,observed,wanted,op,source_quote,question=''):","def explanation_fragment(response,vote,observed,wanted,op,source_quote,question='',field=''):")
s=s.replace("name in ('it','this','that') or shortened", "name in ('it','this','that') or shortened or field and name in ('that '+words(field.replace('_',' ')),'this '+words(field.replace('_',' '))) and words(field.replace('_',' ')) in words(question)",1)
s=s.replace("def explained_vote(response,vote,observed,wanted,op,source_quote,question=''):","def explained_vote(response,vote,observed,wanted,op,source_quote,question='',field=''):")
s=s.replace("explanation_fragment(response,vote,observed,wanted,op,source_quote,question)","explanation_fragment(response,vote,observed,wanted,op,source_quote,question,field)")
s=s.replace("rule['op'],proposition.get('quote'),text)","rule['op'],proposition.get('quote'),text,rule['field'])")
pos=s.index('\ndef response_attitude(')
s=s[:pos]+'''
def scoped_selection_record(literal,decision,entry,records,attributes):
    """Transfer a model decision into a journal event without a courtesy parser.

    Minimal spans retain separate ownership. A runtime context or model claim
    cannot settle a new material condition, unknown token or contrary direction.
    """
    if not isinstance(literal,str) or type(decision) is not bool:return None
    certificates=[r['semantic_event'] for r in records if isinstance(r,dict) and r.get('quote')==literal and 'semantic_event' in r]
    for certificate in certificates:
        if not isinstance(certificate,dict) or certificate.get('context')!=entry.get('selection_context') or certificate.get('speaker')!='shopper' or certificate.get('subject')!='selection' or certificate.get('direction')!=('accept' if decision else 'reject') or certificate.get('depends_on')!=[] or certificate.get('unaccounted')!=[]:return None
        start=entry['text'].find(literal)
        if certificate.get('range')!=[start,start+len(literal)]:return None
    components=[part.strip(' .!;:—–-') for part in re.split(r'[.!?;\\n,—–]|\\b(?:also|and|but)\\b',literal,flags=re.I) if part.strip(' .!;:—–-')]
    for part in components:
        source=words(part.replace('’',"'"))
        source=re.sub(r"\\bi'm\\b",'i am',source)
        source=re.sub(r"\\b(i|we)'ll\\b",r'\\1 will',source)
        source=re.sub(r"\\b(this|that|it)'s\\b",r'\\1 is',source)
        if re.search(r"[^a-z0-9 '-]",source) or re.search(r'\\d|\\?|\\b(?:unless|if|assuming|provided|require|need|must|should|want|include|ensure|deliver|arrive|ship|wrap|without|before|after|within|under|over)\\b',source):return None
        if re.search(r'\\b(?:discard|destroy|repaint|paint|exchange|return|cancel)\\b',source):return None
        if any(value and re.search(r'(?<!\\w)'+re.escape(value)+r'(?!\\w)',source,re.I) for value in attributes):return None
        polarity=response_polarity(part)
        if polarity is not None and polarity!=decision:return None
        refers=re.search(r'\\b(?:i|my|me|we|us|you|your|this|that|it|them|buy|order|purchase|proceed|plan|selection|proposal)\\b',source)
        token=re.fullmatch(r'(?:no|nah|nope|yes|yep|yeah|yup|ok|okay|alright|sure|absolutely|certainly|right|fine|great|perfect|please|thanks|thank you|of course|hmm)(?: thing)?',source)
        if not refers and not token:return None
        if re.match(r'^(?:an?|the|with)\\b',source):return None
        if re.fullmatch(r'(?:it|this|that) [a-z]+(?: [a-z]+ly)? me(?: [a-z]+ly)?',source) and selection_sign(source) is None:return None
        if re.search(r'\\bi am [a-z]+(?: with| about)\\b',source) and selection_sign(source) is None:return None
        if re.search(r'\\b(?:this|that|it)(?: one)? is (?:an?|the)\\b',source) and not re.search(r'\\b(?:proposal|selection|plan|one i)\\b',source):return None
    return {'role':'interpreted_selection','orientation':decision,'context':deepcopy(entry.get('selection_context')),'components':components,'certificates':deepcopy(certificates)}

''' +s[pos:]
s=s.replace("expression=selection_expression(literal)\n            if expression is None", "attributes=[str(v) for offer in self.offers.values() for f,v in offer['fields'].items() if not f.startswith('@') and isinstance(v,str)]\n            expression=scoped_selection_record(literal,entry['vote'],entry,dispositions or [],attributes)\n            if expression is None")
start=s.index("            if phase=='approval':\n                for disposition in dispositions or []:",s.index('def retain_instruction'))
end=s.index("            for neutral in report.get('no_preference',[]):",start);s=s[:start]+s[end:]
s=s.replace("'items':self.state.items},validator=reply_object)","'items':self.state.items,'selection_context':self.state.journal[source].get('selection_context')},validator=reply_object)",1)
s=s.replace("        if literal is None or kind in ('approval','preference'):","        self.state.journal[source]['text']=scalar_reply(response)\n        self.state.journal[source]['selection_context']=stable({'question':text,'kind':kind,'items':self.state.journal[source]['items'],'selection':self.state.journal[source].get('selection_event'),'payable':self.state.journal[source].get('payable'),'unit':self.state.journal[source].get('unit'),'source':source})\n        if literal is None or kind in ('approval','preference'):",1)
s=s.replace("REPLY += ''' Include clauses:","REPLY += ''' Optional semantic_event on a response row is {context:the supplied selection_context verbatim,range:[exact start,end],speaker:shopper,subject:selection,direction:accept|reject,depends_on:[],unaccounted:[]}. Keep every real dependency or residual explicit; this is a fallible scope witness, not permission to hide conditions. Include clauses:")
p.write_text(s)
