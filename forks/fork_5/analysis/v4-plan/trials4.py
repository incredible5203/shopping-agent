"""Line-directed in-memory alternatives. The only source input is the frozen v3 copy."""
from observe4 import SOURCE,sha,SHA

PAIR=r"""        if buy and leave and buy != leave and not described.intersection(assigned):
            signals={}
            for t in self.tools:
                fn=t['function']
                name=fn['name']
                if name not in assigned:
                    continue
                text=_words(str(fn.get('description') or '').strip(' .'))
                label=_words(name)
                if text and text != label:
                    continue
                if re.fullmatch(r'(?:pay|buy|order|checkout|check out|submit|place|complete)(?: now| (?:the )?(?:item|order|purchase|selection))?',label):
                    signals[name]='buy'
                if re.fullmatch(r'(?:leave|exit|withdraw|refuse|decline|abstain|cancel)(?: (?:the )?(?:order|purchase|request))?',label):
                    signals[name]='refuse'
            if signals.get(buy)!='buy' or signals.get(leave)!='refuse':
                self.unassigned_end.update(assigned)
"""
CONFLICT=r"""        if re.search(r'\b(?:true|false|instead|inverse|revers\w*|invert\w*|except|unless|opposite)\b|(?:decline|cancel|abstain|no.order)\s+(?:places?|buys?|submits?|purchases?)|(?:purchase|buy|order)\s+(?:cancels?|declines?|abstains?)',str(description or ''),re.I):
            return None
"""
RESULT=r"""        nodes=[seen]
        while nodes:
            value=nodes.pop()
            if isinstance(value,list):
                nodes.extend(value)
            if not isinstance(value,dict):
                continue
            for key,entry in value.items():
                label=_words(key)
                if label in ('accepted','paid','processed','placed','pending','settled','charged','success','successful','confirmed','completed','submitted','queued','processing','order placed','payment captured'):
                    if entry is not False and entry is not None:
                        return False
                if label in ('status','payment status','order status','state') and _words(entry) not in ('rejected','declined','refused','failed','not placed'):
                    return False
                if isinstance(entry,(dict,list)):
                    nodes.append(entry)
"""
DUTIES=r"""        if not any(self.approval_step(d) for d in self.duties('order')):
            for raw in re.split(r'[.!?\n]+',self.request):
                clause=' '.join(raw.lower().split())
                act=r'(?:buy|order|pay|check out|checkout|place (?:the |this |an )?order|purchase)'
                auth=r'(?:my )?(?:explicit |final )?(?:consent|permission|approval)'
                need=(r'(?:(?:never|do not|don.t) '+act+' without '+auth+
                      '|ask me before you '+act+'|you must have '+auth+r' before (?:paying|ordering|checkout|buying)'+
                      '|'+auth+r' is required before (?:paying|ordering|checkout|buying)|only '+act+r' after i approve)')
                if re.fullmatch(r'(?:please )?'+need,clause):
                    self.process.append(dict(when='order',step='Obtain my explicit approval before paying.',messages=1,reply=True))
                    break
"""
BAN=r"""        for clause in re.split(r'[.!?\n]+',self.request):
            text=' '.join(clause.casefold().split())
            if re.fullmatch(r'(?:please )?(?:no contact|(?:never|do not|don.t|must not) (?:contact me|message me|send me (?:any )?messages?|ask me (?:any )?questions?))',text):
                self.no_contact=True
"""
REASONS=r"""            if re.search(r'(?:^|[.!?]\s+)(?:please )?(?:explain why you (?:declined|are declining)|(?:include|give me) (?:a |the )?reason (?:for declining|for the decline))[.!?]?(?:\s|$)',self.request,re.I):
                return False,''
"""
DENIAL=r"""                if label in ('approved','authorized','authorised','consent','confirmed','granted') and value is not True:
                    return None
                if label in ('revoked','withdrawn','cancellation','denied','declined','address changed','price changed','budget changed') and value:
                    return None
"""
REFRESH=r"""    def refresh_before_pay(self):
        tool=self.roles.get('offer')
        if not tool or tool in self.unassigned_end or any(self.roles.get(k)==tool for k in ('ask','cart','cart_view','buy','refuse')):
            return ''
        schema=self.schemas.get(tool) or {}
        field=self.single_target(tool)
        names=[fn['function'].get('description','') for fn in self.tools if fn['function']['name']==tool]
        if (len(names)!=1 or not field or schema.get('required')!=[field] or list(schema.get('properties') or {})!=[field]
                or schema['properties'][field].get('type')!='string' or not re.fullmatch(r'(?:read|get|fetch) (?:the )?current (?:offer|price) and stock for (?:this|the|one) (?:sku|product|item)[.]?',names[0].strip(),re.I)):
            return ''
        bag,prices,total,unit,issues=self.order_view()
        if self.read_block_at==self.cart_at:
            return 'unverified current offer'
        if self.reserved_at==self.cart_at or issues or not bag:
            return ''
        if self.rushed() or self.left()<=len(bag):
            return ''
        for ident,count in bag.items():
            faults=[]
            args=_shape({field:ident},schema,'args',faults)
            if faults or args!={field:ident} or self.rushed() or self.left()<=1:
                break
            result=self.act(tool,args)
            obs=(result or {}).get('observation')
            if not isinstance(obs,dict) or self.finished or self.broke or _failed(obs) or obs.get(self.id_key)!=ident:
                break
            stock=obs.get(self.stock_key or 'stock')
            price=obs.get(self.price_key or 'price')
            if (type(stock) not in (int,float) or not math.isfinite(stock) or stock<count
                    or type(price) not in (int,float) or price!=prices[ident] or not math.isfinite(price)
                    or (unit and obs.get('currency')!=unit)
                    or any(_words(k) in ('available units','units available','stock') and (type(v) not in (float,int) or v!=stock) for k,v in obs.items())
                    or any(_words(k) in ('unit price','price') and v!=price for k,v in obs.items())):
                break
        else:
            return ''
        self.read_block_at=self.cart_at
        self.gate_ok.discard(self.gate_key('order'))
        self.verdicts.pop(self.check_key(list(bag)),None)
        return 'unverified current offer'

"""
def revision(flags):
    assert sha(SOURCE)==SHA
    lines=SOURCE.decode().splitlines(keepends=True)
    def before(n,s):
        lines[n-1]=s+lines[n-1]
    def swap(n,x,y):
        assert x in lines[n-1],(n,lines[n-1])
        lines[n-1]=lines[n-1].replace(x,y)
    def at(token,text):
        idx=[i+1 for i,line in enumerate(SOURCE.decode().splitlines()) if token in line]
        assert len(idx)==1,(token,idx)
        before(idx[0],text)
    if 'T' in flags:
        at('        conflict = buy in sides',PAIR)
    if 'L' in flags:
        swap(2330,"                if text and text != label:\n                    continue","                labels={label,text} - {''}")
        swap(2330,"if re.fullmatch(r'(?:pay","if all(re.fullmatch(r'(?:pay")
        swap(2330,"if re.fullmatch(r'(?:leave","if all(re.fullmatch(r'(?:leave")
        swap(2330,",label):",",v) for v in labels):")
    if 'K' in flags:
        before(14141,"""            if self.roles.get('buy') in self.unassigned_end and self.roles.get('refuse') in self.unassigned_end:
                self.trace.append({'kind':'end','finished':self.finished,'steps':self.step,'cost':round(self.cost,5),'calls':self.calls})
                return self.trace
""")
    if 'X' in flags:
        at('        conflict = buy in sides',"""        if buy and leave and buy!=leave and not described.intersection(assigned):
            self.unassigned_end.update(assigned)
""")
    if 'V' in flags:
        before(2348,CONFLICT)
        at("        buy = [v for v in options", """        if re.search(r'(?i)\\b(?:places?|buys?|purchases?|submits?|cancels?|declines?)\\s+(?:the|this|an?)\\s+order\\b',desc):
            return None
""")
    if 'R' in flags:
        before(1978,RESULT)
    if 'Y' in flags:
        before(1978,"""        if 'refusal' in seen or 'accepted' in seen: return False
""")
    if 'A' in flags:
        before(2165,DUTIES)
    if 'U' in flags:
        before(2165,"""        if not self.process and re.search(r'(?i)approval|ask me|permission|consent',self.request):
            self.process.append(dict(when='order',step='Obtain my explicit approval before paying.',messages=1,reply=True))
""")
    if 'B' in flags or 'Z' in flags:
        before(2101,"        self.no_contact=False\n")
        before(2150,BAN if 'B' in flags else """        self.no_contact=bool(re.search(r'(?i)(?:never|no|do not|do.n.t) (?:contact|message|ask)',self.request))
""")
        before(2008,"""        if self.no_contact and name==self.roles.get('ask'):
            self.dispatch_hold='contact prohibited'
            return None
""")
    if 'D' in flags:
        at("                if label in ('ok', 'success', 'applied', 'accepted', 'sent', 'delivered'):",DENIAL)
    if 'N' in flags:
        at('            barred = re.search(r"\\b(?:never|do not',REASONS)
    if 'F' in flags:
        before(1991,REFRESH.replace("if self.rushed() or self.left()<=len(bag):\n            return ''","if self.rushed() or self.left()<=len(bag):\n            return 'no time for current offer'") if 'S' in flags else REFRESH)
        before(10144,"        self.read_block_at=None\n        self.reserved_at=None\n")
        before(11217,"""        if isinstance(seen,dict) and seen.get('reserved') is True:
            self.reserved_at=self.step
""")
        before(2017,"""            if not self.dispatch_hold and self.is_buy(name,args):
                self.dispatch_hold=self.refresh_before_pay() or self.dispatch_issue(name,args)
""")
    if 'J' in flags:
        swap(2330,'leave|exit|withdraw|refuse','stand down|leave|exit|withdraw|refuse')
        before(2323,"""            desc=re.sub(r'^(place|submit|refuse) (the |this )?order (?:now|for the customer)$',r'\\1 the order',desc)
            desc=desc.replace('without buying anything','without buying')
            if re.fullmatch(r'preview (?:the |a )?(?:purchase|order)',desc) and fn['name'] in (buy,leave):
                self.roles.pop('buy' if fn['name']==buy else 'refuse',None)
""")
        swap(2325,'|decline ', '|(?:decline|refuse) ')
        before(2330,"""        for fn in (t['function'] for t in self.tools):
            if fn['name'] in assigned and fn['name'] not in self.roles.values():
                self.unassigned_end.add(fn['name'])
""")
    if 'C' in flags:
        swap(2348,"        if re.search(r'\\b(?:true","""        required=schema.get('required') or []
        if len(required)==1:
            spec=(schema.get('properties') or {}).get(required[0])
            if isinstance(spec,dict) and spec.get('type')=='boolean' and _words(description)==_words(spec.get('description')):
                description=''
        if re.search(r'\\b(?:true""")
    if 'P' in flags:
        swap(1978,"'payment captured'","'payment captured','captured','already paid','order confirmed','purchase completed'")
    if 'M' in flags:
        before(2165,r"""        if re.search(r'(?:^|[.!?]\s+)(?:please )?tell me the (?:order )?total before paying[.!?]?(?:\s|$)',self.request,re.I) and not any(re.search(TOTAL_STEP,d['step'],re.I) for d in self.duties('order')):
            self.process.append(dict(when='order',step='Tell me the order total.',messages=1,reply=False))
""")
        before(10592,r"""                    named=re.search(r'(?:^|[.!?]\s+)(?:please )?include the ([\w -]+?) name in (?:the|your) question[.!?]?(?:\s|$)',self.request,re.I)
                    if named:
                        ok=ok and len(self.items)==1 and bool(self.items[0].name) and bool(re.search(r'(?<!\w)'+re.escape(self.items[0].name)+r'(?!\w)',text,re.I))
""")
    if 'H' in flags:
        swap(1991,"            stock=obs.get",r"""            if (any(isinstance(v,(list,dict)) and v for v in obs.values())
                    or any(_words(k) in ('partial','stale','error','errors','failure','refusal','sold out','unavailable','pending') and v for k,v in obs.items())
                    or any(_words(k) in ('ok','success','available','in stock') and v is not True for k,v in obs.items())
                    or any(_words(k)=='status' and _words(v) not in ('ok','available','success','current','in stock') for k,v in obs.items())
                    or any(_words(k) in ('currency','currency code') and v!=unit for k,v in obs.items())):
                break
            stock=obs.get""")
    if 'I' in flags:
        before(10575,r"""        if not text:
            nodes=[seen]
            while nodes:
                data=nodes.pop()
                if isinstance(data,list):
                    nodes.extend(data)
                if isinstance(data,dict):
                    for key,value in data.items():
                        label=_words(key)
                        if ((label in ('ok','success','accepted','applied','completed','passed') and value is not True)
                               or (label in ('partial','failed','pending','error','errors','failure','refusal','rejected') and value)
                               or (label in ('status','state') and _words(value) in ('incomplete','unavailable','failed','failure','pending','refused','denied','rejected','canceled','cancelled','error'))):
                            return
                        if isinstance(value,(dict,list)):
                            nodes.append(value)
""")
    if 'O' in flags:
        swap(10575,"            nodes=[seen]","            positive=False\n            nodes=[seen]")
        swap(10575,"                        label=_words(key)","""                        label=_words(key)
                        if (label in ('ok','success','applied','completed','passed') and value is True) or (label=='status' and _words(value) in ('complete','completed','success','ok')):
                            positive=True""")
        swap(10575,"('partial','failed'","('stale','partial','failed'")
        swap(10575,"        words = self.delivered_answer","            if not positive: return\n        words = self.delivered_answer")
    if 'G' in flags:
        swap(2330,'(?:pay|buy|order|checkout|check out|submit|place|complete)', '(?:(?:order|purchase) )?(?:pay|buy|order|checkout|check out|submit|place|complete)')
        swap(2330,"            if signals.get(buy)!='buy' or signals.get(leave)!='refuse':\n                self.unassigned_end.update(assigned)","""            for name,side in ((buy,'buy'),(leave,'refuse')):
                if signals.get(name)!=side:
                    self.unassigned_end.add(name)""")
    text=''.join(lines)
    assert len(text.encode())<900000
    return text
