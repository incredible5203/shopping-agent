"""Line-directed disposable comparisons on pinned v2 bytes. No file generation."""
from observe3 import SOURCE,sha,SHA
SIDES="""        mapped=set(sides['buy']+sides['refuse'])
        self.unassigned_end=mapped-{self.roles.get('buy'),self.roles.get('refuse')}
        if all(sides.values()) and (tool in mapped or self.roles.get('refuse') in mapped):
            self.unassigned_end=mapped.copy()
            for side,names in sides.items():
                self.roles.pop(side,None)
                if len(names)==1:
                    self.roles[side]=names[0]
                    self.unassigned_end.discard(names[0])
            brief.update(roles=dict(self.roles),buy_args={},refuse_args={})
            return
        if not tool or tool!=self.roles.get('refuse'):
            return
"""
ENUM="""        if len(required)==len(props)==1 and required[0] in props:
            key=required[0]
            options=props[key].get('enum') or []
            if len(options)==2 and props[key].get('type')=='string' and all(isinstance(v,str) for v in options):
                up=[v for v in options if _words(v) in ('buy','order','purchase','place order','checkout')]
                down=[v for v in options if _words(v) in ('decline','no order','cancel','abstain','no purchase')]
                desc=str(props[key].get('description') or '')
                if len(up)==len(down)==1 and not re.search(r'(?i)\\b(?:means?|instead|reversed|unless|except)\\b|[:=]',desc):
                    brief.update(buy_args={key:up[0]},refuse_args={key:down[0]})
                    return
        brief.update(buy_args={},refuse_args={})
        return
"""
DELIVERY="""        if text:
            stack=[seen]
            replies=[]
            sent=False
            while stack:
                node=stack.pop()
                if isinstance(node,str):
                    if node.strip(): replies.append(node.strip())
                    continue
                if not isinstance(node,dict):
                    continue
                for k,v in node.items():
                    key=_words(k)
                    if key in ('ok','success','applied','accepted','sent','delivered'):
                        if v is not True: return
                        if key in ('sent','delivered'): sent=True
                    elif key=='status':
                        if not isinstance(v,str) or _words(v) not in ('ok','success','sent','delivered','complete','completed'): return
                        sent=sent or _words(v)=='delivered'
                    elif key in ('error','errors','failure','refusal') and v:
                        return
                    elif isinstance(v,dict):
                        stack.append(v)
                    elif isinstance(v,str) and v.strip():
                        if key in ('reply','value','response','answer','customer reply','shopper reply','shopper message'):
                            replies.append(v.strip())
                        elif key not in ('id','timestamp','message id','tool','step'):
                            return
            if len(replies)>1 or (not replies and not sent): return
            words=replies[0] if replies else ''
"""
SCOPE=r"""        lower=' '.join(text.lower().split())
        if lower.count('?')>1 or '?' in lower.rstrip('?') or re.search(r'\b(?:and|or|if|unless|later|without|instead|not)\b',lower):
            return False
        if re.search(r'\b(?:order|purchase|basket|cart|checkout|check out|buy|pay|place it)\b',lower):
            lead=r'(?:(?:do|can|will|would) you (?:please )?)?(?:approve|authorize|authorise|confirm|accept) (?:placing )?(?:(?:the|this|my|your) )?(?:order|purchase|basket|cart|checkout)'
            direct=r'(?:may|can|should) i (?:submit|place|pay for|buy|purchase|confirm) (?:the |this |your )?(?:order|purchase|cart|basket|it)'
            price=r'(?: (?:at|for) (?:[a-z]{3} )?[$€£]?[0-9.,]+(?: [a-z]{3})?)?'
            quantity=''
            if len(self.items)==1 and self.items[0].name:
                quantity=r'(?: of '+str(self.items[0].qty)+' '+re.escape(self.items[0].name.lower())+r')?'
            return bool(re.fullmatch('(?:'+lead+'|'+direct+')'+quantity+price+r'(?: with your permission)?[?]?',lower))
"""
NOTIFY=r"""        if (stage=='end' and self.gate_due(stage) and len(steps)==1 and not steps[0].get('reply',True)
                and steps[0]['messages']==1 and self.roles.get('ask') and self.can_refuse()
                and self.is_refuse(self.roles['refuse'],self.ending_args('refuse'))
                and not self.is_buy(self.roles['refuse'],self.ending_args('refuse'))
                and not self.forbidden and not self.rushed() and not self.purchase_pending
                and self.decline_notice(steps[0],'I am declining this order.','')
                and re.search(r'(?:^|[.!?]\s+)(?:please )?(?:tell|notify|inform) me (?:that )?you are declining(?: before you leave)?[.!]?\s*$',self.request,re.I)
                and not re.search(r'\b(?:never|no contact|not (?:contact|message|tell|notify|inform)|don.t|unless|only after)\b',self.request,re.I)):
            key=self.gate_key(stage)
            if (not said and self.msg_used==0 and self.msg_limit>=1 and self.left()>=2
                    and got is not None and not got.get('call') and not got.get('hold') and not got.get('steps')):
                self.say_once('I am declining this order.',stage)
            hit=self.receipts.get(len(self.done_log))
            if hit and key==self.gate_key(stage)==hit[0] and steps[0]['step'] in hit[1]:
                self.gate_ok.add(key)
"""
CONTACT=r"""        if (stage=='order' and not said and len(steps)==1 and self.approval_step(steps[0])
                and self.billed>=self.request_limit*0.70 and not self.forbidden and self.roles.get('ask')
                and self.msg_used==0 and self.msg_limit and self.left()>=2 and not self.rushed()
                and len(self.items)==1 and self.items[0].qty==1 and not self.notes
                and re.fullmatch(r'(?:obtain|get) my explicit approval before (?:paying|ordering)[.!]?',steps[0]['step'],re.I)):
            total,unit=self.order_view()[2:4]
            if total is not None and re.fullmatch('[A-Z]{3}',unit) and total==int(total):
                first=self.say_once('Do you approve the order at '+str(int(total))+' '+unit+'?',stage)
                if first: said.append(first)
"""
REFRESH="""            if (not self.dispatch_hold and self.is_buy(name,args) and not self.purchase_pending
                    and self.roles.get('offer') and self.roles['offer'] not in endings):
                field=self.single_target(self.roles['offer'])
                ids=list(self.order_view()[0])
                if field and self.left()>len(ids) and not self.rushed():
                    for ident in ids:
                        reply=self.act(self.roles['offer'],{field:ident})
                        if reply is None or self.finished:
                            return None
                        obs=reply['observation']
                        if not isinstance(obs,dict) or obs.get(self.id_key)!=ident:
                            self.dispatch_hold='unconfirmed offer'
                            break
                        self.absorb(obs)
                    self.dispatch_hold=self.dispatch_hold or self.dispatch_issue(name,args)
"""
def build(flags=''):
    assert sha(SOURCE)==SHA
    rows=SOURCE.decode().splitlines(keepends=True)
    def before(n,s):
        rows[n-1]=s+rows[n-1]
    def swap(n,old,new):
        assert old in rows[n-1],(n,old,rows[n-1])
        rows[n-1]=rows[n-1].replace(old,new)
    def replace(first,last,s):
        rows[first-1:last]=[s]+['']*(last-first)
    if 'T' in flags:
        replace(2312,2313,'')
        replace(2325,2328,SIDES)
        before(2008,"""        if name in getattr(self,'unassigned_end',()):
            self.dispatch_hold='ambiguous terminal alias'
            return None
""")
    if 'U' in flags:
        replace(2346,2353,ENUM)
    if 'G' in flags:
        before(2346,"""        if len(required)==1:
            brief.update(buy_args={required[0]:True},refuse_args={required[0]:False})
            return
""")
    if 'R' in flags:
        before(10498,DELIVERY)
    if 'V' in flags:
        before(10498,"""        if text and (not isinstance(seen,dict) or set(seen)!={'reply'}): return
""")
    if 'J' in flags:
        before(10498,"""        if text and isinstance(seen,dict) and any((_words(k) in ('changes','updates','updated','change','new requirements') and v) for k,v in seen.items()):
            return
""")
    if 'I' in flags:
        before(10462,SCOPE)
    if 'N' in flags:
        before(10648,NOTIFY)
    if 'X' in flags:
        before(10648,"""        if stage=='end' and self.gate_due(stage):
            if not said: self.say_once('I am declining this order.',stage)
            self.gate_ok.add(self.gate_key(stage))
""")
    if 'A' in flags:
        before(10618,CONTACT)
    if 'F' in flags:
        before(2014,REFRESH)
    if 'B' in flags:
        swap(2184,"p['when'] == 'order'","p['when'] in ('order','end')")
        swap(1767,"p['when'] == 'order'","p['when'] in ('order','end')")
        swap(1768,"self.gate_due('order')","(self.gate_due('order') or self.gate_due('end'))")
    if 'C' in flags:
        swap(10295,"('currency','currency code')","('currency','currency code','seller','vendor','brand','availability')")
    if 'P' in flags:
        before(2915,"""        if self.rows and all('category' in x for x in self.rows.values()):
            return 'category'
""")
    if 'W' in flags:
        before(2025,"""            if data and not self.finished and not rejected:
                self.purchase_pending=False
                data=self.env.call(name,args,True)
""")
    result=''.join(rows)
    assert len(result.encode())<900000
    return result

GUARDED=r"""            tool=self.roles.get('offer')
            if (not self.dispatch_hold and self.is_buy(name,args) and not self.purchase_pending and tool
                    and tool not in endings and tool not in (self.roles.get('cart'), self.roles.get('ask'))):
                schema=self.schemas.get(tool,{})
                descriptions=[t['function'].get('description','') for t in self.tools if t['function']['name']==tool]
                field=self.single_target(tool)
                capable=(len(descriptions)==1 and field and schema.get('required')==[field]
                      and list(schema.get('properties',{}))==[field]
                      and schema['properties'][field].get('type')=='string'
                      and re.fullmatch(r'(?:read|get|fetch) (?:the )?current (?:offer|price) and stock for (?:this|the|one) (?:sku|item|product)[.]?',descriptions[0].strip(),re.I))
                if capable:
                    ids=list(self.order_view()[0])
                    key=self.gate_key('order')
                    if getattr(self,'offer_block',None)==key:
                        self.dispatch_hold='unconfirmed offer'
                    elif self.left()<=len(ids) or self.rushed():
                        self.dispatch_hold='no time for current offer'
                    else:
                        for ident in ids:
                            faults=[]
                            args_read=_shape({field:ident},schema,'args',faults)
                            if faults or args_read!={field:ident}:
                                self.dispatch_hold='unconfirmed offer'
                                break
                            reply=self.act(tool,args_read)
                            if reply is None or self.finished: return None
                            obs=reply['observation']
                            if (not isinstance(obs,dict) or obs.get(self.id_key)!=ident or _failed(obs)
                                    or type(obs.get(self.stock_key or 'stock')) not in (int,float)
                                    or type(obs.get(self.price_key or 'price')) not in (int,float)):
                                self.dispatch_hold='unconfirmed offer'
                                break
                            self.absorb(obs)
                        self.dispatch_hold=self.dispatch_hold or self.dispatch_issue(name,args)
                    if self.dispatch_hold:
                        self.offer_block=key
"""

def variant(flags):
    # The first-pass interventions above remain reproducible, including rejected ones.
    out=build(flags)
    def sub(left,right):
        nonlocal out
        assert out.count(left)==1,(flags,left[:70],out.count(left))
        out=out.replace(left,right)
    if 'H' in flags:
        sub("    def order_args(self) -> dict[str, Any] | None:\n        return self.ending_args('buy')",
            "    def order_args(self) -> dict[str, Any] | None:\n        return self.ending_args('buy') if self.roles.get('buy') else None")
        sub("        self.dispatch_hold = ''\n        if name in getattr", "        self.dispatch_hold = ''\n        if not name or name in getattr")
    if 'D' in flags:
        sub("                    elif isinstance(v,dict):\n                        stack.append(v)\n                    elif isinstance(v,str) and v.strip():",
            """                    elif isinstance(v,dict):
                        if key not in ('result','data','delivery','body','response','payload','details'): return
                        stack.append(v)
                    elif isinstance(v,list) and v:
                        return
                    elif isinstance(v,str) and v.strip():""")
        sub("            if len(replies)>1 or (not replies and not sent): return",
            """            notified=isinstance(seen,dict) and seen.get('ok') is True and stage=='end'
            if len(replies)>1 or (not replies and not sent and not notified): return""")
    if 'L' in flags:
        sub("            lead=r'(?:(?:do|can|will|would) you (?:please )?)?",r"""            lower=re.sub(r'^the total is (?:[a-z]{3} )?[$€£]?[0-9.,]+(?: [a-z]{3})?[.] ', '', lower)
            lead=r'(?:please )?(?:(?:do|can|will|would) you (?:please )?)?""")
        sub("direct=r'(?:may|can|should) i (?:submit|place|pay for|buy|purchase|confirm)","direct=r'(?:(?:may|can|should|shall) i|is it ok to) (?:submit|place|pay for|buy|purchase|confirm|go ahead with)")
    if 'Q' in flags:
        sub("        if lower.count('?')>1", "        lower=lower.rstrip('.')\n        if lower.count('?')>1")
    if 'E' in flags:
        sub("        if stage == 'order' and (self.order_cancelled or self.order_paused == self.gate_key(stage)):", r"""        if stage=='end' and any(d['messages'] for d in steps) and (
            re.search(r"\b(?:never|do not|don.t|must not) (?:tell|message|notify|contact|inform) me\b",self.request,re.I)
            or any(re.search(r'\b(?:message|contact|notify|tell|inform) me\b',f['step'],re.I) for f in self.forbidden)):
            return False,''
        if stage == 'order' and (self.order_cancelled or self.order_paused == self.gate_key(stage)):""")
    if 'Z' in flags:
        sub(REFRESH,GUARDED)
    if 'Y' in flags:
        sub("and len(self.items)==1 and self.items[0].qty==1 and not self.notes",
            """and len(self.items)==1 and self.items[0].qty==1 and not self.notes
                and self.request.strip().lower().endswith('you may contact me once.')
                and len([t for t in re.split(r'[.!?]+',self.request) if t.strip()])==3""")
    return out

def revision(flags):
    out=variant(flags)
    if 'K' in flags:
        cond="if all(sides.values()) and (tool in mapped or self.roles.get('refuse') in mapped):"
        assert out.count(cond)==1
        out=out.replace(cond,"if ((all(sides.values()) and (tool in mapped or self.roles.get('refuse') in mapped)) or tool in sides['refuse'] or self.roles.get('refuse') in sides['buy']):")
    if 'S' in flags:
        at="        self.unassigned_end=mapped-{self.roles.get('buy'),self.roles.get('refuse')}"
        assert out.count(at)==1
        out=out.replace(at,at+"""
        if not mapped and tool and tool!=self.roles.get('refuse'):
            self.unassigned_end.update({tool,self.roles.get('refuse')})
            return""")
    if 'M' in flags:
        # Keep the fallback behind the same proven stage, including the original full requirement.
        at="and not self.forbidden and not self.rushed() and not self.purchase_pending"
        assert out.count(at)==1
        out=out.replace(at,at+"""
                and not re.search(r'\\b(?:reason|explain|why|because|include|condition|except|unless|never)\\b',self.request,re.I)
                and not (got and (got.get('hold') or got.get('needs')))""")
    return out
