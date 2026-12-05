"""Apply owned MIXED source repairs; no generated/test/history edits."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
p=ROOT/'implementations/mixed_adaptive/agent.py';s=p.read_text()
def replace(a,b):
 global s
 assert a in s,a[:90]
 s=s.replace(a,b)
replace("IMPLEMENTATION_ID = 'mixed_adaptive.orchestrator.v14'","IMPLEMENTATION_ID = 'mixed_adaptive.orchestrator.v15'")
helper='''def _message_payload(value):
    """Separate delivery metadata from one actual reply; retain unknown siblings."""
    value=_decode(value)
    if not isinstance(value,dict):return value
    if value.get('error') not in (None,False,'',[]) or value.get('sent') is False:return None
    keys=[key for key in ('answer','reply','response','message','value','text','content','shopper') if key in value]
    if len(keys)!=1:return None if set(value)<= {'sent','questions_remaining','from'} else value
    metadata=set(value)-{keys[0]}
    valid=metadata<= {'sent','questions_remaining','from'} and ('sent' not in value or type(value['sent']) is bool) and ('questions_remaining' not in value or type(value['questions_remaining']) is int and value['questions_remaining']>=0) and ('from' not in value or value['from']=='shopper')
    return value[keys[0]] if valid else value

'''
replace('def _reply_value(value):',helper+'def _reply_value(value):')
replace("        patch, warnings = (dict(patch), [])\n", "        patch, warnings = (dict(patch), [])\n        for optional in ('variant_bindings','cost_policy','cart_projection','voucher','coverage_evidence','decline_evidence','coverage_evidence_by_item','decline_evidence_by_item','decline_scope'):\n            if patch.get(optional,False) is None:patch.pop(optional)\n")
for key in ('variant_bindings','cost_policy','cart_projection','voucher','coverage_evidence_by_item','decline_evidence_by_item'):
 s=s.replace("self.plan.get('"+key+"', {})", "(self.plan.get('"+key+"') or {})")
replace("                allowed, _ = state.guard(name, args, steps_left=max_steps - step)\n                if allowed:","                try:allowed, _ = state.guard(name, args, steps_left=max_steps - step)\n                except (ValueError,TypeError,KeyError,AttributeError,IndexError) as error:\n                    note('Planned action retained for bounded repair: '+str(error));allowed=False\n                if allowed:")
replace("        except (ValueError, KeyError, TypeError) as error:\n            invalid += 1", "        except (ValueError, KeyError, TypeError, AttributeError, IndexError) as error:\n            invalid += 1")
replace("                content = answer.get('content')\n                if not isinstance(content, str):", "                content = answer.get('content')\n                if isinstance(content,str):content=content.strip()\n                if not isinstance(content, str):")
replace("        if not replacement and not debt.get('approximate_target') and not debt.get('original_rules'):return False\n",'')
replace("        if not rows or len(rows)>2:return False\n        if not replacement:rows=deepcopy(debt.get('original_rules',[]))+rows", "        if not rows or len(rows)>2:return False\n        if not replacement and any(_decimal(row['value'])!=_decimal(debt['value']) or row['unit']!=debt['unit'] for row in rows):return False\n        if not replacement:rows=deepcopy(debt.get('original_rules',[]))+rows")
replace("            if nominal and later_predicate and not earlier_vote and not tokens&material:continue", "            if nominal and later_predicate and not earlier_vote and not tokens&material:\n                retained.append({'span':list(match.span()),'quote':match[0],'kind':'introductory_argument','direction':'unresolved'});continue")
replace("        for source_id, record in self.pending_reply_conditions.items():\n            if source_id in self.reply_semantic_unknowns:","""        for source_id, record in self.pending_reply_conditions.items():
            debt=self.reply_independent_obligations.get(source_id)
            if debt and any(unit['kind']=='introductory_argument' for unit in debt['units']):
                if any(row['source_id']==source_id for row in self.reply_condition_questions.values()):continue
                fragments=[unit['quote'].strip() for unit in debt['units']]
                text='Do you withdraw exactly these unresolved arguments '+json.dumps(fragments)+' from your reply '+json.dumps(record['text'])+'? Yes withdraws only those arguments; No keeps them, or state the intended property/value. All other requirements stay. This is not purchase approval.'
                action=self.message_action(text)
                if action is not None:
                    name,args,_=action
                    self.reply_condition_questions[_stable((name,args))]={'source_id':source_id,'registered_step':self.current_step,'argument_scope':self.semantic_role_scope(source_id),'argument_units':deepcopy(debt['units'])}
                    self.work.insert(0,{'kind':'question','required':True,'tool_name':name,'args':args,'benefit':11})
                continue
            if source_id in self.reply_semantic_unknowns:""")
replace("                valid=not withdrawal.get('semantic')", "                valid=not withdrawal.get('semantic')\n                if withdrawal.get('argument_units'):\n                    valid=withdrawal.get('argument_scope')==self.semantic_role_scope(original) and withdrawal['argument_units']==self.reply_independent_obligations.get(original,{}).get('units')")
replace("                    lead=r\"(?:please |kindly )?", "                    if re.fullmatch(r'(?:please )?go for '+value+r' (?:on |for )?(?:this|that)(?: one)?',part):answer_seen=True;matched=True;break\n                    lead=r\"(?:please |kindly )?")
replace("        if catalog.roles.get(name) == 'message':\n            kind = 'message'", """        if catalog.roles.get(name) == 'message':
            kind = 'message'
        if kind=='message':
            raw_delivery=observation;observation=_message_payload(observation)
            if observation is None:
                self.sources[str(step)]={'role':'environment','value':raw_delivery,'tool':name,'args':args,'kind':'message_delivery'}
                self.questions_used+=1
                self.normalize_result(raw_delivery,name,args,role,step,finished=finished)
                self.advisory_diagnostics.append('Message delivered no actual shopper reply; acknowledgement/error is not shopper authority.')
                return""")
# Quantity semantics are bound to an explicit singular object, not one exact sentence.
replace("\\badd a specific variant to the cart\\b", "\\b(?:add|put) (?:a |the |one |1 |a specific |the specified )variant (?:to|into) (?:the |your )?(?:shopping )?cart\\b|\\badds a product variant to the cart\\b")
p.write_text(s)
p=ROOT/'implementations/mixed_adaptive/alternate.py';s=p.read_text()
replace("IMPLEMENTATION_ID = 'mixed_adaptive.transaction_workflow.v12'","IMPLEMENTATION_ID = 'mixed_adaptive.transaction_workflow.v13'")
replace("    if isinstance(value,str) and (len(value) < rule.get('minLength',0) or len(value) > rule.get('maxLength',10000000) or 'pattern' in rule and re.search(rule['pattern'],value) is None):\n        return False", "    if isinstance(value,str):\n        if len(value)<rule.get('minLength',0) or len(value)>rule.get('maxLength',10000000):return False\n        if 'pattern' in rule:\n            try:matched=re.search(rule['pattern'],value)\n            except (re.error,TypeError):return False\n            if matched is None:return False")
helper='''def reply_envelope(data):
    """A delivery result is shopper authority only when actual reply text exists."""
    if not isinstance(data,dict):return data
    if data.get('error') not in (None,False,'',[]) or data.get('sent') is False:return None
    fields=[key for key in ('reply','answer','response','text','content','message','shopper','value') if key in data]
    if len(fields)!=1:return None if set(data)<= {'sent','questions_remaining','from'} else data
    others=set(data)-{fields[0]}
    metadata=others<= {'sent','questions_remaining','from'} and ('sent' not in data or type(data['sent']) is bool) and ('questions_remaining' not in data or type(data['questions_remaining']) is int and data['questions_remaining']>=0) and ('from' not in data or data['from']=='shopper')
    return data[fields[0]] if metadata else data


def same_goal_value(left,right):
    """Lossless numeric echo, never a new goal or boolean/number coercion."""
    if type(left) is bool or type(right) is bool:return type(left) is type(right) and left==right
    if type(left) in {int,float} and type(right) in {int,float}:return decimal_value(left)==decimal_value(right) and decimal_value(left) is not None
    if type(left) is not type(right):return False
    if isinstance(left,dict):return left.keys()==right.keys() and all(same_goal_value(left[key],right[key]) for key in left)
    if isinstance(left,list):return len(left)==len(right) and all(same_goal_value(a,b) for a,b in zip(left,right))
    return left==right


def inference_json_envelope(body):
    """Normalize one complete JSON fence outside the unchanged model policy."""
    if not isinstance(body,dict):return body
    body=copy.deepcopy(body)
    for choice in body.get('choices',[]):
        message=choice.get('message',{}) if isinstance(choice,dict) else {}
        text=message.get('content')
        if isinstance(text,str):
            match=re.fullmatch(r'\\s*```(?:json)?\\s*\\n(.*?)\\n```\\s*',text,re.S)
            if match:message['content']=match[1].strip()
    return body

'''
replace('class TransactionWorkflow:',helper+'class TransactionWorkflow:')
replace("        elif 'goals' in proposal and encoded(proposal['goals']) != encoded(self.goals):", "        elif 'goals' in proposal and not same_goal_value(proposal['goals'],self.goals):")
replace("        if not replacement and not debt.get('approximate_target') and not debt.get('original_rules'):return False\n",'')
replace("        if not rules or len(rules)>2:return False\n        if not replacement:rules=copy.deepcopy(debt.get('original_rules',[]))+rules", "        if not rules or len(rules)>2:return False\n        if not replacement and any(decimal_value(rule['amount'])!=decimal_value(debt['amount']) or rule['currency']!=debt['currency'] for rule in rules):return False\n        if not replacement:rules=copy.deepcopy(debt.get('original_rules',[]))+rules")
replace("            if detached and subsequent and not previous_act and not words&observed:continue", "            if detached and subsequent and not previous_act and not words&observed:\n                units.append({'range':list(fragment.span()),'text':fragment[0],'role':'introductory_argument','direction':None});continue")
replace("    def response_recovery(self, proposed):\n        if self.approved is not None:return proposed", """    def response_recovery(self, proposed):
        for source,obligation in self.selection_arguments.items():
            if not any(unit['role']=='introductory_argument' for unit in obligation['units']) or source in self.semantic_reasks:continue
            interface=next((row for row in self.interfaces if row['effect']=='ask'),None)
            if interface is None:continue
            action={'tool':interface['tool'],'args':copy.deepcopy(interface.get('when',{})),'question':{'kind':'condition_withdrawal','source':source,'argument_units':copy.deepcopy(obligation['units']),'argument_stamp':self.semantic_stamp(source)}}
            try:self.assign(action['args'],interface.get('slots',{}).get('message'),self.scoped_message(action,interface))
            except (KeyError,TypeError,ContractError):continue
            self.semantic_reasks.add(source)
            self.role_dispatches[encoded((action['tool'],action['args']))]={'action':copy.deepcopy(action),'step':self.step}
            return action
        if self.approved is not None:return proposed""")
replace("            content='; '.join(pending.get('clauses',[])) or record['value']", "            if question.get('argument_units'):\n                if question['argument_units']!=self.selection_arguments.get(source,{}).get('units') or question.get('argument_stamp')!=self.semantic_stamp(source):raise ContractError('argument withdrawal lost exact source scope')\n                return 'Do you withdraw exactly these unresolved arguments '+encoded([unit['text'].strip() for unit in question['argument_units']])+' from your reply '+encoded(record['value'])+'? Yes withdraws only those arguments; No keeps them, or state the intended property/value. All other requirements stay. This is not purchase approval.'\n            content='; '.join(pending.get('clauses',[])) or record['value']")
replace("            if question.get('kind')=='condition_withdrawal' and answer is True:", "            registration=self.role_dispatches.get(encoded((action['tool'],action['args'])))\n            exact_argument=not question.get('argument_units') or registration and registration['action']==action and self.step>registration['step'] and question.get('argument_stamp')==self.semantic_stamp(str(question['source'])) and question['argument_units']==self.selection_arguments.get(str(question['source']),{}).get('units')\n            if question.get('kind')=='condition_withdrawal' and answer is True and exact_argument:")
replace("                    allowed_prefix=before in ([],['make','it']", "                    if before==['go','for'] and after in (['on','that','one'],['on','this','one'],['for','that','one'],['for','this','one']):supported=True;answered=True;break\n                    allowed_prefix=before in ([],['make','it']")
replace("                proposal=models.receive(model,body,definite_rejection=", "                proposal=models.receive(model,inference_json_envelope(body),definite_rejection=")
p.write_text(s)
