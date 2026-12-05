from pathlib import Path
p=Path('implementations/mixed_adaptive/agent.py')
s=p.read_text()
s=s.replace("predicate=bool(words&{'like','to','with','for','will','would','is','are','be','do'})", "predicate=bool(words&{'like','to','with','for','will','would','is','are','be','do','go','sounds','sound'})")
s=s.replace("if not deictic and not action and not predicate and len(words)>1 and (field is None or len(chunks)>1 and index>0):return True\n            if field is None and not deictic and not action and len(chunks)>1 and index>0:return True", "if not deictic and not action and not predicate and len(words)>1 and not re.fullmatch(r'(?:sure|okay|ok|yes|no) (?:thing|then|please)',piece) and (field is None or len(chunks)>1 and index>0):return True")
s=s.replace("if field is None:\n            material=set()", "if field is None:\n            if _property_disposition(normalized,'') or re.search(r'\\b(?:preference|picky|matter|fussed)\\b',normalized):return True\n            material=set()")
s=s.replace("if actual is None and re.match(r\"(?:it|this|that)(?:'s| is| has| supports| offers| includes)\\b\",normalized):return True", "if actual is None and re.match(r\"(?:it|this|that)(?:'s| is| has| supports| offers| includes)\\b\",normalized) and not re.search(r\"\\b(?:do|work|works|fine|good|great|plan)\\b\",normalized):return True")
# A property label does not consume independent fragments, even when the value
# occurs elsewhere in this part. Runtime atomizes sentence/conjunction scopes.
s=s.replace("if no_preference and re.search(r'[.;!?][ ]*\\w',part['quote'].strip().rstrip('.!?')):return False", """for clause in _statement_parts(part['quote']):
                words=set(_words(clause))
                contains=any(re.search(r'(?<!\\w)'+re.escape(str(value))+r'(?!\\w)',clause,re.I) for value in values)
                if contains:
                    continue
                if _property_rationale(clause) or _bound_speech_act(clause)=='context':continue
                if re.match(r'^(?:they|those|these)\\b',clause,re.I):return False
                if not words&{'i','im','am','no','not','either','any','whatever','anything','is','does','doesnt','dont','mind','matter','preference','picky'}:return False
                observed=set().union(*(set(_words(key)) for product in self.profile.opened for key in product.attributes))
                other=(words&observed)-set(_words(question.field))-{'type','kind'}
                if other:return False""")
# Explicit bad semantic records cannot fall through to raw legacy discharge.
s=s.replace("if not vote_claims and record.get('proposition') is None and self.model_property_reply(source_id,record,text,patch):", "if not vote_claims and record.get('proposition') is None and self.model_property_reply(source_id,record,text,patch):")
s=s.replace("if not vote_claims or len(set(vote_claims))!=1 or meaning is None or meaning['vote']!=vote_claims[0]:\n                continue", "if not vote_claims or len(set(vote_claims))!=1 or meaning is None or meaning['vote']!=vote_claims[0]:\n                if any(part.get('meaning') is not None for part in parts):self.reply_semantic_unknowns[source_id]=text\n                continue")
p.write_text(s)

p=Path('implementations/mixed_adaptive/alternate.py');s=p.read_text().replace('mixed_adaptive.transaction_workflow.v6','mixed_adaptive.transaction_workflow.v7')
s=s.replace('self.response_commitments = {}','self.response_commitments = {}\n        self.response_unknown = {}\n        self.semantic_reasks = set()')
a=s.index('        answers=[];journal=[];clauses=[]',s.index('    def response_meaning'))
b=s.index('\n    def commit_responses',a)
s=s[:a]+'''        if entry.get('unknown') is True or entry.get('residuals') or entry.get('residual_ranges'):return None
        journal=[];answers=[]
        for piece in sorted(entry['pieces'],key=lambda value:value['range']):
            role=piece['type'];literal=piece['text'];description=piece.get('meaning')
            if role not in {'yes','no','context'} or piece.get('unknown') is True or piece.get('residuals') or piece.get('residual_ranges'):return None
            if description is not None:
                if not isinstance(description,dict) or description.get('unknown') is True or description.get('residuals') or description.get('residual_ranges'):return None
                if description.get('role',role) not in {role,'transaction','discourse'} or description.get('proposition',offered)!=offered or description.get('conditional',False) is not False:return None
                if description.get('act','accept' if claim else 'reject')!=('accept' if claim else 'reject'):return None
            if not self.semantic_piece_safe(source,literal,claim):return None
            known=transaction_act(literal)
            if type(known) is bool and known is not claim:return None
            if role=='context':
                if known is None and not description:return None
            else:
                if (role=='yes') is not claim:return None
                answers.append(claim)
            journal.append({'range':piece['range'],'role':role,'meaning':'model_transaction' if role!='context' else 'model_discourse','vote':claim if role!='context' else None})
        return {'vote':claim,'journal':journal} if answers else None

    def semantic_piece_safe(self, source, literal, vote=None, property_field=None, choices=()):
        """Compile independent material scopes before trusting a scoped role.

        Typed meaning drives the decision; legacy transaction productions only
        detect contradictory polarity. Source syntax and observed attributes
        separately retain independent fragments and material requests.
        """
        text=' '.join(literal.casefold().replace('’',"'").split()).strip(' .,;!:')
        if not text:return False
        if property_field is None:
            if re.search(r"\\b(?:if|unless|provided|except|assuming|after|before|until|without|must|needs?|required|require|should|ensure|preference|picky|matter|fussed)\\b",text):return False
            if re.search(r'\\d|\\b(?:two|three|four|five|six|seven|eight|nine|ten)\\b',text) and self.response_outline(source,literal) is None:return False
            known=transaction_act(literal)
            if type(known) is bool and known is not vote:return False
            if vote is True and re.search(r"\\b(?:no|not|never|cannot|unhappy|dissatisfied|uncomfortable|displeased|refuse|reject|decline|skip)\\b|n't\\b",text) and known is not True:return False
            if known is None and re.match(r"(?:it|this|that)(?:'s| is| has| supports| offers| includes)\\b",text) and not re.search(r'\\b(?:do|work|works|fine|good|great|plan)\\b',text):return False
        material=r'\\b(?:arriv\\w*|deliver\\w*|ship\\w*|wrapp?\\w*|engrav\\w*|receipt|warranty|seller|include|attach|insurance|add|spare|repaint|paint|modify|customize|calibrate|install|configure|weatherproof|waterproof)\\b'
        if re.search(material,text):return False
        if property_field is not None:
            stripped=text
            for value in choices:stripped=re.sub(r'(?<!\\w)'+re.escape(str(value).casefold())+r'(?!\\w)','',stripped)
            stripped=re.sub(r"\\b(?:it must be|i (?:need|want|require)|make (?:it|this|that))\\b",'',stripped)
            if re.search(r'\\b(?:must|needs?|required|require|should|ensure|assuming|unless|provided|except)\\b',stripped):return False
        clauses=[value.strip(' ,:') for value in re.split(r'[.!?;](?!\\d)|[—–]|,\\s*',text) if value.strip(' ,:')]
        for clause in clauses:
            if property_field is not None and any(re.search(r'(?<!\\w)'+re.escape(str(value).casefold())+r'(?!\\w)',clause) for value in choices):
                if re.search(r'\\b(?:and|but|with)\\s+(?:an?|the|only)\\b',clause):return False
                continue
            known=transaction_act(clause)
            if known is not None:continue
            if property_field is not None and self.property_explanation(clause):continue
            if re.match(r'^(?:(?:and|but) )?(?:an? |only (?!it\\b|that\\b|this\\b)|with |without |the (?!order\\b|purchase\\b|transaction\\b))',clause):return False
            tokens=set(re.findall(r'[a-z0-9]+',clause))
            links={'i','me','my','we','us','you','it','this','that','they','those','these','buy','order','purchase','proceed','get','do','consent','approval','permission','approve','authorize','refuse','reject','decline','like','to','with','for','will','would','is','are','be','go','sounds','sound'}
            if property_field is None and len(tokens)>1 and not tokens&links and not re.fullmatch(r'(?:sure|okay|ok|yes|no) (?:thing|then|please)',clause):return False
        if property_field is None:
            attributes=set()
            for listing in self.listings.values():
                if listing.get('opened'):
                    for field,value in listing.get('attributes',{}).items():
                        attributes.update(re.findall(r'[a-z0-9]+',str(field).casefold()))
                        if isinstance(value,(str,int,float)):attributes.update(re.findall(r'[a-z0-9]+',str(value).casefold()))
            if (set(re.findall(r'[a-z0-9]+',text)) & attributes)-set('this that it one purchase order transaction selection selected proposed fine good'.split()):return False
        return True

    def property_explanation(self, text):
        tokens=text.split()
        if re.fullmatch(r"i(?:'m| am) trying to (?:save|conserve|reduce) [a-z]+(?: [a-z]+)?",text):return True
        return len(tokens) in {3,4} and tokens[0] in {'they','those','these'} and tokens[1] in {'last','work','perform','look','feel','run','fit','sound'} and (len(tokens)==3 or tokens[2].endswith('ly')) and (tokens[-1] in {'better','longer','less','more'} or tokens[-1].endswith('er'))

    def model_optional_response(self, source, entry, text):
        question=self.documents[source].get('action',{}).get('question',{})
        if question.get('kind')!='property' or entry.get('proposition') is not None:return False
        item=str(question.get('item'));field=question.get('field');pieces=entry['pieces']
        if any(piece['type'] not in {'answer','optional','context'} for piece in pieces):return False
        optional=any(piece['type']=='optional' for piece in pieces)
        rows=[row for row in self.goals.get('tests',{}).values() if row.get('source')==source and str(row.get('item'))==item and row.get('field')==field and row.get('op','eq') in {'eq','ne','not_contains'}]
        if optional and rows:return False
        if not optional and not rows:return False
        values=[row.get('value') for row in rows]
        if any(row.get('hard',True) is True for row in rows) and re.search(r'\\bif (?:you can|possible|available)\\b',text,re.I):return False
        if not all(re.search(r'(?<!\\w)'+re.escape(str(value))+r'(?!\\w)',text,re.I) for value in values):return False
        fields=set().union(*(set(re.findall(r'[a-z0-9]+',str(key).casefold())) for listing in self.listings.values() if listing.get('opened') for key in listing.get('attributes',{})))
        for piece in pieces:
            description=piece.get('meaning')
            if description is not None and (not isinstance(description,dict) or description.get('unknown') is True or description.get('residuals') or description.get('residual_ranges') or description.get('field',field)!=field or str(description.get('item',item))!=item):return False
            if not self.semantic_piece_safe(source,piece['text'],property_field=field,choices=values):return False
            for clause in re.split(r'[.!?;](?!\\d)|\\s+\\b(?:and|but)\\b\\s+',piece['text']):
                clause=clause.strip(' ,:').casefold().replace('’',"'")
                if not clause:continue
                if any(re.search(r'(?<!\\w)'+re.escape(str(value).casefold())+r'(?!\\w)',clause) for value in values):continue
                if self.property_explanation(clause) or transaction_act(clause)=='context':continue
                words=set(re.findall(r'[a-z0-9]+',clause))
                if re.match(r'^(?:they|those|these)\\b',clause):return False
                if not words&{'i','im','am','no','not','either','any','whatever','anything','is','does','doesnt','dont','mind','matter','preference','picky'}:return False
                if (words&fields)-set(re.findall(r'[a-z0-9]+',str(field).casefold()))-{'kind','type'}:return False
        return True
''' + s[b:]
s=s.replace("if not claims and entry.get('proposition') is None and self.optional_property_response(source,text):", "uncertain=entry.get('unknown') is True or bool(entry.get('residuals') or entry.get('residual_ranges')) or any(piece.get('unknown') is True or piece.get('residuals') or piece.get('residual_ranges') for piece in pieces)\n            if uncertain:\n                self.response_unknown[source]=text\n                continue\n            if not claims and entry.get('proposition') is None and self.model_optional_response(source,entry,text):")
s=s.replace("self.response_commitments[source]={'property':copy.deepcopy(action.get('question')),'call':copy.deepcopy(entry['call'])}\n                continue", "self.response_commitments[source]={'property':copy.deepcopy(action.get('question')),'call':copy.deepcopy(entry['call'])}\n                self.response_unknown.pop(source,None)\n                continue")
s=s.replace("if meaning is None or not claims or any(claim!=meaning['vote'] for claim in claims):continue", "if meaning is None or not claims or any(claim!=meaning['vote'] for claim in claims):\n                if any(piece.get('meaning') is not None for piece in pieces):self.response_unknown[source]=text\n                continue")
s=s.replace("actual=meaning['vote']\n            self.response_commitments", "actual=meaning['vote']\n            self.response_unknown.pop(source,None)\n            self.response_commitments")
s=s.replace("if document.get('confirmation') or sentence_vote(value) is not None", "if self.response_unknown.get(source)==value:\n                self.pending[source]={'kind':'semantic_unknown','material':True,'value':value,'reason':'The scoped model retains unresolved meaning.'}\n                continue\n            if document.get('confirmation') or sentence_vote(value) is not None")
# Clarification is a separate actual question without a withdrawal proposition;
# one attempt per original source, and its later Yes cannot discharge that root.
s=s.replace("if self.approved is not None:return proposed\n        for source,document", """if self.approved is not None:return proposed
        for source,text in self.response_unknown.items():
            if source not in self.pending or source in self.semantic_reasks:continue
            interface=next((row for row in self.interfaces if row.get('effect')=='ask'),None)
            if interface is not None:
                action=copy.deepcopy(proposed) if isinstance(proposed,dict) else {}
                # Build through the declared ask interface, preserving schemas.
                action={'tool':interface['tool'],'args':copy.deepcopy(interface.get('fixed',{})),'question':{'kind':'semantic_detail','source':source}}
                path=interface.get('message_path') or ['message']
                try:set_path(action['args'],path,'Please clarify your reply '+encoded(text)+'. State whether it answers my exact prior question or adds a requirement; give the complete requirement if any. A bare Yes does not resolve its meaning.')
                except (KeyError,TypeError):continue
                self.semantic_reasks.add(source)
                return action
        for source,document""")
p.write_text(s)
