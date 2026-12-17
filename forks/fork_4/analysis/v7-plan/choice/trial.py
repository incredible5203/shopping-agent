"""Generate disposable choice probes. Never write the active agent."""
from hashlib import sha256
from pathlib import Path
import sys

BASE = '4e791a119249fb4639e288301a94d08210e7aecd0a89ca0511669b97400a3906'
FORK = Path(__file__).resolve().parents[3]
FIELDS = r"""if not self.msg_used and self.lanes.get(n) and not self.brief.get('ask_first') and len(self.items)==self.items[0].qty==1 and p['messages']==1 and len(self.process)==1+self.approval_due() and re.fullmatch(r'\w+',i:=self.items[0].name) and re.fullmatch(r'ask (?:the shopper|me) what (?:is needed|they need|you need)(?: before choosing(?: products)?)?\.?',t,re.I) and re.fullmatch(r'(?:buy|order) (?:one|an?) '+i+r'[.!] ask me what you need(?: and I will answer)?[.!] '+(ORDER_PERMISSION+' ' if self.approval_due() else '')+f'you may send {self.msg_limit} messages?[.!]?',self.request,re.I) and self.plain_tools() and len(self.rows)==1:
                    row,=self.rows.values()
                    if self.view==dict(query=self.request,max_steps=self.max_steps,tools=self.tools,opening=dict(results=[row])) and self.lanes[n][0] in row and set(row)<={*self.lanes[n],'sku','title','category','price','stock','currency'} and len(self.tools)==4 and self.ask_tool in ('ask','ask_shopper','contact_shopper','ask_customer') and self.cart_tool in ('set_quantity','update_cart') and self.buy_tool in ('checkout','place_order') and self.roles.get('refuse') in ('decline','refuse') and self.schemas[self.ask_tool].get('properties')==dict(message=dict(type='string')) and not self.brief.get('refuse_args'):
                        self.topic=self.lanes[n][0]
                        self.answered=None
                labels=[getattr(self,'topic',m[1])]"""
REPLY = r"""        if hasattr(self,'topic') and self.answered is not False:
            x=self.topic
            if type(obs)!=dict or list(obs)!=['reply'] or type(y:=obs['reply'])!=str:
                self.answered=False
            elif self.gate_stage=='order':
                self.answered=self.answered and self.order_question(text) and bool(re.fullmatch(r'yes,? (?:please )?place (?:the|this) order[.!]?',y,re.I))
            elif _hr_find(x,text) and re.fullmatch(r'any '+re.escape(x)+r' is fine[.!]?',y,re.I):
                self.answered=True
            elif not re.fullmatch(r'(?:i have no other requests|only one question at a time(?:, please)?)[.!]?',y,re.I):
                self.answered=False
"""


def once(src, old, new):
    assert src.count(old)==1,old
    return src.replace(old,new)


def alternative(src: str, *, approval=False, envelope=True, fallback=False, early=False) -> str:
    fields,reply=FIELDS,REPLY
    if not approval:
        fields=once(fields,'len(self.process)==1+self.approval_due()','len(self.process)==1')
        fields=once(fields,"+(ORDER_PERMISSION+' ' if self.approval_due() else '')+"," +")
        reply=reply[:reply.index("            elif self.gate_stage=='order':")]+reply[reply.index("            elif _hr_find(x,text)"):]
    if fallback:
        fields=once(fields,"labels=[getattr(self,'topic',m[1])]", "labels=[m[1] if getattr(self,'answered',None) is False else getattr(self,'topic',m[1])]")
    if early:
        due="        due=list(self.choice_due())"
        src=once(src,due,"        if getattr(self,'answered',None) is False:return 0,[]\n"+due)
    if envelope:
        fields=once(fields,'if self.view==', "if not set(self.env.binding)-{'session_id'} and self.view==")
        fields=once(fields,' and self.schemas[self.ask_tool]'," and set(self.schemas)=={self.ask_tool,self.cart_tool,self.buy_tool,self.roles['refuse']} and self.schemas[self.cart_tool].get('properties')==dict(sku=dict(type='string'),qty=dict(type='integer')) and self.schemas[self.ask_tool]")
        line="        self.step_rows.append([self.env.step,"
        src=once(src,line,'''        if hasattr(self,'topic') and name in (ask,edit):
            if not data or data!=dict(step=self.step,finished=False,observation=data.get('observation')) or type(data['step'])!=int or data['finished'] is not False:
                self.answered=False
            elif name==edit and (data['observation']!=dict(ok=True,cart=[args]) or data['observation']['ok'] is not True):
                self.answered=False
'''+line)
    src=once(src,'labels=[m[1]]',fields)
    start="        for t in self.tools:\n            f=t['function']\n            name=f['name']\n            if set(t)-"
    src=once(src,start,"        return self.plain_tools()\n\n    def plain_tools(self):\n"+start)
    at,=[s for s in src.splitlines() if s.replace(' ','')=='self.last_message=None']
    src=once(src,at,reply+at)
    return once(src,'return not any(self.choice_due())',"return not any(self.choice_due()) and getattr(self,'answered',True) is True")


def apply(src: str) -> str:
    return alternative(src)


def sequence(src: str) -> str:
    return once(apply(src), 'data!=dict(step=self.step,finished=False,observation=',
                'data!=dict(step=len(self.step_rows)+1,finished=False,observation=')


if __name__=='__main__':
    source = (FORK/'agent.py').read_bytes()
    assert sha256(source).hexdigest()==BASE
    result = apply(source.decode())
    compile(result,'agent.py','exec')
    print(len(result.encode()),len(result.encode())-len(source),sha256(result.encode()).hexdigest())
    if sys.argv[1:]:
        dest=Path(sys.argv[1]).resolve()
        assert dest.is_relative_to('/tmp/oro-f4-v1')
        dest.write_text(result)
