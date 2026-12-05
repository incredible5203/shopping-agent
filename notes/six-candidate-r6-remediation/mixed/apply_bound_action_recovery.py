from pathlib import Path
p=Path('implementations/mixed_adaptive/agent.py');s=p.read_text()
s=s.replace('self.reply_semantic_unknowns = {}','self.reply_semantic_unknowns = {}\n        self.reply_action_ambiguities = {}')
s=s.replace("attached=index>0 and re.match(r'^go (?:ahead|on)(?: then)?\\s*,',normalized) and not re.search(r'[.!?;]',normalized)\n                if not attached:return True", "self.reply_semantic_unknowns[source_id]=_shopper_text(self.sources.get(source_id,{}).get('value'))\n                self.reply_action_ambiguities[source_id]=deepcopy(self.sources.get(source_id,{}).get('reply_scope'))\n                return True")
needle="text='Please clarify your reply '+json.dumps(record['text'])+'. State whether it answers my exact prior question or adds a requirement, and give the complete requirement if any. A bare Yes does not resolve its meaning.'"
replace=needle+'''
                scope=self.reply_action_ambiguities.get(source_id)
                if scope and scope==self.delivered_reply_scope(source_id):
                    original=self.sources[source_id]
                    text='Did '+json.dumps(record['text'])+' mean only permission for this exact proposal: '+str(next((value for value in original.get('args',{}).values() if isinstance(value,str)),''))+'? Yes confirms that meaning, with no added request in that reply. All other requirements stay.'
'''
assert needle in s;s=s.replace(needle,replace)
needle="name,args,_=action\n                    self.work.insert(0,{'kind':'question','required':True,'tool_name':name,'args':args,'benefit':11})"
replace="name,args,_=action\n                    if scope and scope==self.delivered_reply_scope(source_id):self.reply_condition_questions[_stable((name,args))]={'source_id':source_id,'registered_step':self.current_step,'semantic':True,'scope':deepcopy(scope)}\n                    self.work.insert(0,{'kind':'question','required':True,'tool_name':name,'args':args,'benefit':11})"
assert needle in s;s=s.replace(needle,replace)
s=s.replace("if polarity is True:\n                    self.pending_reply_conditions.pop(withdrawal['source_id'],None)","if polarity is True and (not withdrawal.get('semantic') or withdrawal.get('scope')==self.delivered_reply_scope(withdrawal['source_id'])):\n                    self.reply_semantic_unknowns.pop(withdrawal['source_id'],None)\n                    self.reply_action_ambiguities.pop(withdrawal['source_id'],None)\n                    self.pending_reply_conditions.pop(withdrawal['source_id'],None)")
p.write_text(s)
p=Path('implementations/mixed_adaptive/alternate.py');s=p.read_text()
s=s.replace('self.response_unknown = {}','self.response_unknown = {}\n        self.action_ambiguities = {}')
s=s.replace("attached=clause!=clauses[0] and re.match(r'^go (?:ahead|on)(?: then)?\\s*,',text) and not re.search(r'[.!?;]',text)\n                if not attached:return False", "self.response_unknown[source]=self.documents.get(source,{}).get('value')\n                self.action_ambiguities[source]=copy.deepcopy(self.documents.get(source,{}).get('response_proposition'))\n                return False")
needle="try:self.assign(action['args'],path,'Please clarify your reply '+encoded(text)+'. State whether it answers my exact prior question or adds a requirement; give the complete requirement if any. A bare Yes does not resolve its meaning.')"
replace="""scope=self.action_ambiguities.get(source);document=self.documents.get(source,{})
                wording='Please clarify your reply '+encoded(text)+'. State whether it answers my exact prior question or adds a requirement; give the complete requirement if any. A bare Yes does not resolve its meaning.'
                if scope and document.get('proposition_stamp')==self.basket_stamp(document.get('action',{}).get('lines',[])):
                    wording='Did '+encoded(text)+' mean only permission for this exact proposal: '+str(locate(document.get('action',{}).get('args',{}),path))+'? Yes confirms that meaning, with no added request in that reply. All other requirements stay.'
                    action['question'].update(kind='semantic_action',proposition=copy.deepcopy(scope),stamp=document['proposition_stamp'])
                try:self.assign(action['args'],path,wording)"""
assert needle in s;s=s.replace(needle,replace)
needle="if question.get('kind')=='condition_withdrawal' and answer is True:"
insert="""if question.get('kind')=='semantic_action':
                original=str(question.get('source'));document=self.documents.get(original,{})
                if answer is True and question.get('proposition')==document.get('response_proposition') and question.get('stamp')==document.get('proposition_stamp')==self.basket_stamp(document.get('action',{}).get('lines',[])):
                    self.response_unknown.pop(original,None);self.action_ambiguities.pop(original,None)
                    self.pending.pop(original,None);self.resolved_sources.add(original)
                self.resolved_sources.add(source)
            """+needle
assert needle in s;s=s.replace(needle,insert)
p.write_text(s)
