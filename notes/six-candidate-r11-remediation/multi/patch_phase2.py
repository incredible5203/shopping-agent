"""Apply bounded transport envelopes, readbacks and native finishing reserves."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
def change(s,a,b):
    assert s.count(a)==1,(a[:80],s.count(a));return s.replace(a,b)

p=ROOT/'implementations/multi_optimizer/agent.py';s=p.read_text()
s=change(s,'def reply_text(value):', '''def shopper_payload(value):
    """Project only a complete typed message envelope, never discard text tails."""
    if not isinstance(value,dict) or len(value)<=1:return value
    reply=[k for k in ('reply','message','answer','response','text','value') if k in value]
    if len(reply)!=1 or type(value[reply[0]]) not in (str,bool):return value
    metadata=set(value)-set(reply)
    if metadata-{'sent','questions_remaining','from'}:return value
    if 'sent' in value and value['sent'] is not True:return value
    if 'questions_remaining' in value and (type(value['questions_remaining']) is not int or value['questions_remaining']<0):return value
    if 'from' in value and value['from']!='shopper':return value
    return value[reply[0]]


def inference_json_envelope(body):
    """Lossless full-object fence projection outside the frozen model policy."""
    if not isinstance(body,dict):return body
    choices=body.get('choices');message=choices[0].get('message') if isinstance(choices,list) and choices and isinstance(choices[0],dict) else None
    content=message.get('content') if isinstance(message,dict) else None
    fence=re.fullmatch(r'\\s*```(?:json)?[ \\t]*\\n(\\{[\\s\\S]*\\})\\s*```\\s*',content or '')
    if not fence:return body
    decoded=json.loads(fence[1])
    if not isinstance(decoded,dict):return body
    projected=deepcopy(body);projected['choices'][0]['message']['content']=fence[1]
    return projected


def money_readback(statement,amount,unit,strict):
    """Own only an upper relation and a matching equality-boundary explanation."""
    text=re.sub(r"^\\s*(?:it is|it's) (?:a )?(?:hard )?upper limit:\\s*(?:the total (?:must be|is) )?",'',statement,flags=re.I)
    tail=re.search(r',?\\s+and exactly ([0-9]+(?:\\.[0-9]+)?)(?:\\s+('+re.escape(unit)+r'))? is (fine|too much)[.!]*$',text,re.I)
    if tail:
        if number(tail[1])!=number(amount) or (tail[3].casefold()=='too much') is not strict:return False
        text=text[:tail.start()]
    return represented_clause(text,[str(amount),unit],item='total')


def reply_text(value):''')
s=change(s,"    if isinstance(value,str):\n        return value\n    if isinstance(value,dict) and len(value)==1:","    value=shopper_payload(value)\n    if isinstance(value,str):\n        return value\n    if isinstance(value,dict) and len(value)==1:")
s=change(s,"        text=reply_text(self.sources.get(source))\n        if not text:return False", "        text=reply_text(self.sources.get(source)) or self.source_accounting.get(source,{}).get('text')\n        if not text:return False")
s=change(s,"        response=result['observation']\n        declaration=action.get('reply_contract')", "        response=shopper_payload(result['observation'])\n        declaration=action.get('reply_contract')")
s=change(s,"        if result['finished']:\n            return False\n        answer=self.simple_answer(response)", "        context['text']=reply_text(response)\n        if result['finished']:\n            return False\n        answer=self.simple_answer(response)")
s=change(s,"        value=number(operands[0][1])", "        value=number(operands[0][1])") # explicit one-site guard
s=change(s,"        if strict is None or not represented_clause(statement,[operands[0][1],unit],item='total'):return False", "        if strict is None or not money_readback(statement,operands[0][1],unit,strict):return False")
s=change(s,"                answer=self.model.validate(result,model)", "                answer=self.model.validate(inference_json_envelope(result),model)")
# Keep original body for billing and telemetry, and restore timeout ownership.
s=change(s,"            self.proxy.timeout=min(15 if self.finishing() else 45,max(.1,self.deadline-time.monotonic()-8))", "            previous_timeout=self.proxy.timeout\n            self.proxy.timeout=min(15 if self.finishing() else 45,max(.1,self.deadline-time.monotonic()-8))")
s=change(s,"            finally:\n                accounting=self.model.account(result,outcome)", "            finally:\n                self.proxy.timeout=previous_timeout\n                accounting=self.model.account(result,outcome)")
# Calculate worst concrete native finishing stages; no fixed optional margin.
start=s.index('    def reserve(self,optional_change=False):');end=s.index('    def clarify_money',start)
s=s[:start]+'''    def reserve(self,optional_change=False):
        """Reserve uncompleted native phases before optional work."""
        if self.table is None:return 1,0
        due=[d for key,d in self.table.duties.items() if key not in self.table.completed]
        messages=sum(d['kind']=='approval' or self.table.effect(d.get('action',{}))=='message' for d in due)
        approvals=any(d['kind']=='approval' and self.duty_phase(d)!='before_cart' for d in due)
        count=len(self.table.items)
        steps=1+len(due)+count*(2 if approvals else 1)+int(self.table.action('quote') is not None)
        if self.table.contract.get('requires_cart'):
            steps+=int(self.table.cart is None)+count+len(self.table.cart or [])+1
        if optional_change and any(d['kind']=='approval' for d in self.table.duties.values()):
            messages=max(messages,1)
            if not approvals:steps+=1+count
        return steps,messages

'''+s[end:]
# Native action description: subordinate recommendations cannot change effect.
s=change(s,"        description=self.tools[name].get('description','')\n        modes=[]", "        description=self.tools[name].get('description','')\n        principal=re.split(r'[.;]|\\b(?:before|after|so you can|each hit|items you)\\b',description,maxsplit=1,flags=re.I)[0]\n        modes=[]")
s=change(s,"if re.search(r'^\\s*(?:buy\\b|purchase\\b|checkout\\b|decline\\b|finali[sz]e\\b)|\\b(?:end the episode|place (?:an?|the) order)\\b',description,re.I):", "if re.search(r'^\\s*(?:buy\\b|purchase\\b|checkout\\b|decline\\b|finali[sz]e\\b|place (?:an?|the) order\\b)',principal,re.I):")
s=change(s,"or re.search(r'\\b(?:add|remove|set|update)\\b[^.]*\\bcart\\b',description,re.I):", "or re.search(r'^\\s*(?:add|remove|set|update)\\b[^.]*\\bcart\\b',principal,re.I):")
s=change(s,"if re.search(r'\\b(?:send|ask|tell|contact|reply|message|chat|talk)\\b[^.]*\\b(?:shopper|customer|user)\\b',description,re.I):", "if re.search(r'^\\s*(?:send|ask|tell|contact|reply|message|chat|talk)\\b[^.]*\\b(?:shopper|customer|user)\\b',principal,re.I):")
# Same envelope, two attempts, small deadline-bounded delay; no extra inference.
s=change(s,"        for _ in range(2):\n            self.proxy.timeout=min(20", "        for attempt in range(2):\n            if attempt and self.deadline-time.monotonic()>3:time.sleep(min(.05,max(0,self.deadline-time.monotonic()-3)))\n            self.proxy.timeout=min(20")
p.write_text(s)

p=ROOT/'implementations/multi_optimizer/alternate.py';s=p.read_text()
s=change(s,'def scalar_reply(value):', '''def message_value(observation):
    if not isinstance(observation,dict) or len(observation)<2:return observation
    leaves=[key for key in ('reply','message','answer','response','text','value') if key in observation]
    if len(leaves)!=1 or type(observation[leaves[0]]) not in (str,bool):return observation
    transport=set(observation)-set(leaves)
    if not transport.issubset({'sent','questions_remaining','from'}):return observation
    checks={'sent':lambda x:x is True,'questions_remaining':lambda x:type(x) is int and x>=0,'from':lambda x:x=='shopper'}
    if any(not checks[key](observation[key]) for key in transport):return observation
    return observation[leaves[0]]


def complete_object_content(envelope):
    """Decode one full JSON fence; preserve the actual billed envelope."""
    if not isinstance(envelope,dict):return envelope
    choices=envelope.get('choices',[])
    if not choices or not isinstance(choices[0],dict):return envelope
    msg=choices[0].get('message',{})
    content=msg.get('content') if isinstance(msg,dict) else None
    if not isinstance(content,str):return envelope
    match=re.fullmatch(r'\\s*```(?:json)?[ \\t]*\\n(\\{[\\s\\S]*\\})\\s*```\\s*',content)
    if not match or not isinstance(json.loads(match[1]),dict):return envelope
    result=deepcopy(envelope);result['choices'][0]['message']['content']=match[1]
    return result


def spending_readback(statement,numeric,currency,exclusive):
    surface=re.sub(r"^\\s*(?:it is|it's) (?:a )?(?:hard )?upper limit:\\s*(?:the total (?:must be|is) )?",'',statement,flags=re.I)
    explanation=re.search(r',?\\s+and exactly ([0-9]+(?:\\.[0-9]+)?)(?: +('+re.escape(currency)+r'))? is (fine|too much)[.!]*$',surface,re.I)
    if explanation:
        if dec(explanation[1])!=dec(numeric) or (explanation[3].lower()=='too much')!=exclusive:return False
        surface=surface[:explanation.start()]
    return instruction_shape(surface,[str(numeric),currency],['total'])


def scalar_reply(value):''')
s=change(s,"def scalar_reply(value):\n    while", "def scalar_reply(value):\n    value=message_value(value)\n    while")
s=change(s,"        statement=scalar_reply(entry.get('observation'))\n        if not statement:return False", "        statement=entry.get('text') or scalar_reply(entry.get('observation'))\n        if not statement:return False")
s=change(s,"        before=self.state.epoch;result=self.call(action,concrete);response=result['observation']", "        before=self.state.epoch;result=self.call(action,concrete);response=message_value(result['observation'])")
s=change(s,"        if exclusive is None or not instruction_shape(answer,[numbers[0][1],currency],['total']):return False", "        if exclusive is None or not spending_readback(answer,numbers[0][1],currency,exclusive):return False")
s=change(s,"                answer=self.policy.unpack(body,model)", "                answer=self.policy.unpack(complete_object_content(body),model)")
s=change(s,"            self.proxy.timeout=min(45,max(.1,self.end-time.monotonic()-8))", "            saved_timeout=self.proxy.timeout\n            self.proxy.timeout=min(45,max(.1,self.end-time.monotonic()-8))")
s=change(s,"            finally:self.emit('inference',purpose=purpose,model=model,thinking_requested=False,**self.policy.account(body,body is not None,explicit))", "            finally:\n                self.proxy.timeout=saved_timeout\n                self.emit('inference',purpose=purpose,model=model,thinking_requested=False,**self.policy.account(body,body is not None,explicit))")
s=change(s,'    def optional_preference(self):\n        reserve=1+len(self.state.items)+int(self.state.action(\'quote\') is not None)+sum(key not in self.state.done for key in self.state.duties)', '''    def finishing_steps(self):
        due=[d for key,d in self.state.duties.items() if key not in self.state.done]
        approval=any(d['kind']=='approval' and self.phase(d)!='before_cart' for d in due)
        n=len(self.state.items)
        needed=1+len(due)+n*(2 if approval else 1)+int(self.state.action('quote') is not None)
        if self.state.plan.get('requires_cart'):
            needed+=int(self.state.cart is None)+n+len(self.state.cart or {})+1
        return needed

    def optional_preference(self):
        reserve=self.finishing_steps()''')
s=change(s,"        for _ in range(2):\n            verbose=getattr(self.proxy", "        for attempt in range(2):\n            if attempt and self.end-time.monotonic()>3:time.sleep(min(.05,max(0,self.end-time.monotonic()-3)))\n            self.proxy.timeout=min(20,max(.1,self.end-time.monotonic()-1))\n            verbose=getattr(self.proxy")
# M1 compile prompt previously failed to enumerate its own clause schema.
s=change(s,"clauses:[{quote,span:[start,end],kind,targets:[]}],coverage_complete:boolean", "clauses:[{quote,span:[start,end],kind:condition|item|quantity|objective|procedure|context|preference,targets:[represented item/predicate/duty ID or budget|objective|same_seller|question_limit|stock|max_steps|decline_scope]}],coverage_complete:boolean")
p.write_text(s)
