"""Line-directed alternatives on a pinned string. Never write a release file."""
from types import SimpleNamespace,ModuleType
from evidence import SOURCE
import check
from check import p

TRANSPORT="""
        for attempt in range(2):
            if attempt and self.deadline is not None and time.monotonic()+96 >= self.deadline:
                break
            began = time.monotonic()
            self.count += 1
            try:
                result = _terminal.post_verbose('/environment/call',payload)
            except TimeoutError:
                continue
            finally:
                self.spent += time.monotonic() - began
            if isinstance(result.data,dict):
                data=result.data
                if group and isinstance(data.get('observations'),list) and data['observations']:
                    return self.keep_group(data,data['observations'],group)
                if (type(data.get('step')) is not int or data['step'] != payload['step'] or
                    type(data.get('finished')) is not bool or 'observation' not in data or
                    type(data.get('replayed',False)) is not bool):
                    break
                self.step=data['step']
                self.finished=data['finished']
                return data
            status=(result.error or {}).get('status')
            self.log({'kind':'env_fail','status':status})
            if status not in (None,0,200,408,429,500,502,503,504):
                break
        self.broke=True
        return None
"""

ROLES=r"""
        if buy and buy == refuse:
            candidates = {}
            for entry in self.tools:
                fn = entry['function']
                schema = self.schemas[fn['name']]
                if schema.get('required') or schema.get('properties'):
                    continue
                text = ' '.join(fn.get('description','').casefold().rstrip('.').split())
                if text in ('place the order','submit the purchase','end without a purchase','decline the order'):
                    side = 'buy' if text in ('place the order','submit the purchase') else 'refuse'
                    candidates.setdefault(side,[]).append(fn['name'])
            if (all(len(candidates.get(k,[]))==1 for k in ('buy','refuse')) and
                    buy in candidates['buy']+candidates['refuse'] and
                    candidates['buy']!=candidates['refuse']):
                self.roles.update({k:v[0] for k,v in candidates.items()})
                brief.update(buy_args={},refuse_args={})
                return
            schema=self.schemas[buy]
            keys=schema.get('required') or []
            if len(keys)==1 and len(schema.get('properties',{}))==1:
                key=keys[0]
                prop=schema['properties'].get(key,{})
                desc=prop.get('description','').casefold().strip().rstrip('.')
                if prop.get('type')=='boolean' and not prop.get('enum') and desc in (
                    'true places the order, false declines it','false places the order, true declines it'):
                    mode=desc.startswith('true')
                    brief.update(buy_args={key:mode},refuse_args={key:not mode})
                    return
            if not brief['buy_args'] or not brief['refuse_args'] or brief['buy_args']==brief['refuse_args']:
                brief.update(buy_args={},refuse_args={})
                return
"""

END=r"""
        if stage=='end' and not call:
            proven=bool(claims) and sorted(str(c.get('step')) for c in claims)==sorted(d['step'] for d in steps)
            for claim in claims:
                if claim.get('done') is not True or not any(type(n) is int and
                        self.end_records.get(n)==(self.gate_key('end'),claim['step']) for n in _items(claim.get('lines'))):
                    proven=False
"""

def source(flags):
    out=SOURCE.splitlines(keepends=True)
    def before(n,s):
        out[n-1]=s+out[n-1]
    def swap(n,old,new):
        assert old in out[n-1], (n,old)
        out[n-1]=out[n-1].replace(old,new)
    def replace(first,last,s):
        out[first-1:last]=[s]+['']*(last-first)
    if 'B' in flags:
        swap(1651,'True','False')
    if 'R' in flags:
        replace(1697,1741,TRANSPORT)
    if 'N' in flags:
        swap(1697,'1 if terminal','2 if terminal')
        before(1698,"            if terminal and _: payload['step']+=1\n")
    if 'H' in flags:
        swap(2086,'if buying:', 'if terminal:')
        swap(2089,'if buying:', 'if terminal:')
        before(2045,"""        if state in ('complete','completed','settled','delivered','confirmed') or any(seen.get(k) is True for k in ('paid','processed','placed')):
            return False
""")
        swap(2048,"bool(seen.get('refusal'))","(bool(seen.get('refusal')) and isinstance(seen['refusal'],(list,str)) and str(seen['refusal']).strip().lower() not in ('no','none','false','0',''))")
    if 'M' in flags:
        before(2378,ROLES)
    if 'G' in flags:
        before(2378,"""        if buy and buy == refuse:
            self.roles['refuse']=self.tools[-2]['function']['name']
            brief.update(buy_args={},refuse_args={})
            return
""")
    if 'F' in flags:
        before(10643,"                if self.left()<=self.tail(): return self.pause_order(issue)\n")
    if 'L' in flags or 'K' in flags:
        limit='self.left() <= self.tail()' if 'L' in flags else 'True'
        before(14151,f"""        if self.cart_touched and {limit} and self.basket_issue(self.order_view()):
            return False
""")
    if 'A' in flags or 'W' in flags:
        before(10532,r"""        if isinstance(seen,dict):
            status=str(seen.get('status') or '').strip().lower()
            if (status in ('failed','error','undelivered','rejected','declined','refused','pending','cancelled') or
                any(seen.get(k) is False for k in ('accepted','delivered','sent')) or
                any(seen.get(k) for k in ('errors','failure','refusal'))):
                return
""")
        before(10541,r"""        if asking and (re.search(r'\b(?:do not|don.t|not|never|unless|if|instead|decline|cancel)\b',text,re.I) or
                not re.search(r'\b(?:order|purchase|basket|cart|checkout|check out|buy|pay|place it|proceed)\b',text,re.I)):
            asking=False
""")
        if 'W' in flags:
            prev=out[10540]
            out[10540]=prev.replace("not re.search(r'\\b(?:order", "re.search(r'\\bapprove (?:the |this |my )?(?:color|design|size|address)\\b',text,re.I) or not item_quote and not re.search(r'\\b(?:order")
            before(10541,r"""        item_quote = (len(self.items)==1 and self.items[0].name and
            re.fullmatch(r'(?:do you |can you )?approve (?:the|this) '+re.escape(self.items[0].name)+r' (?:at|for) [0-9.]+(?: [A-Z]{3})?[?]?',text,re.I))
""")
    if 'C' in flags:
        before(10514,r"""        quantity=re.search(r'\border of ([0-9]+) ([a-z -]+?) (?:at|for) ',question,re.I)
        if quantity:
            if len(self.items)!=1 or quantity[2].casefold()!=self.items[0].name.casefold() or int(quantity[1])!=self.items[0].qty:
                return False
            question=question[:quantity.start(1)]+question[quantity.end(1):]
""")
    if 'D' in flags or 'E' in flags:
        before(10213,"        self.end_records={}\n        self.active_end=False\n")
        before(10709,END)
        before(10720,"        self.active_end=stage=='end'\n")
        before(10721,"        self.active_end=False\n")
        before(10532,r"""        if self.active_end:
            if failed or not isinstance(seen,dict) or any(seen.get(k) for k in ('errors','refusal','failure')):
                return
            if str(seen.get('status') or '').strip().lower() in ('failed','error','undelivered','rejected','pending'):
                return
            for duty in self.duties('end'):
                if (text and duty['messages'] and 'declin' in duty['step'].lower() and
                        re.search(r'\b(?:decline|declining|will not buy|will not purchase)\b',text,re.I) and
                        not re.search(r'\b(?:if|unless|might|maybe)\b',text,re.I) and
                        (not duty['reply'] or self.contact_words(seen))):
                    self.end_records[len(self.done_log)]=(self.gate_key('end'),duty['step'])
            return
""")
        if 'E' in flags:
            before(10532, r"""        if self.active_end and not failed and isinstance(seen,dict) and not text and not _failed(seen) and not any(seen.get(k) for k in ('errors','failure','refusal')) and seen.get('ok') is True:
            for duty in self.duties('end'):
                if not duty['messages'] and re.search(r'(?<!\w)'+re.escape(_words(name))+r'(?!\w)',_words(duty['step'])):
                    self.end_records[len(self.done_log)]=(self.gate_key('end'),duty['step'])
""")
            out[10531]=out[10531].replace("if self.active_end:\n            if failed", "if self.active_end:\n            if failed or isinstance(seen,dict) and any(seen.get(k) is False for k in ('delivered','sent','accepted'))")
    if 'Q' in flags:
        before(10243,r"""        unpriced=False
        def adjustment(label,value):
            return bool(re.fullmatch(r'(?:(?:shipping|delivery|service|handling|order|sales) )?(?:tax|shipping|delivery|surcharge|fees?|charge)',label) and
                (type(value) in (int,float) and value>0 or isinstance(value,str) and re.search(r'[1-9]',value)))
""")
        before(10248,"                    unpriced=unpriced or adjustment(label,value)\n")
        before(10279,"                unpriced=unpriced or adjustment(label,value)\n")
        before(10312,"        if unpriced and not totals: issues.append('extra payable unknown')\n")
        before(10358,"""        if 'extra payable unknown' in issues:
            total=subtotal=None
            issues.remove('extra payable unknown')
""")
    if 'Y' in flags or 'Z' in flags:
        before(10654,"            attempts_before=self.calls\n")
        before(10659,"""                if stage=='order' and self.calls==attempts_before and said and len(steps)==1 and self.approval_step(steps[0]) and not self.order_cancelled:
                    current=self.receipts.get(len(self.done_log))
                    if current and current[0]==self.gate_key('order') and steps[0]['step'] in current[1]:
                        self.gate_ok.add(current[0])
""")
        if 'Z' in flags:
            before(10213,"        self.plain_grants=set()\n")
            before(10544,"""        if asking and isinstance(seen,dict) and set(seen)=={'reply'} and self.affirmative(words):
            self.plain_grants.add(len(self.done_log))
""")
            swap(10659,"if current and", "if len(self.done_log) in self.plain_grants and current and")
    if 'P' in flags:
        before(10243,'        extra=False\n')
        before(10248,r"""                    if re.search(r'\b(?:tax|shipping|delivery|surcharge|discount|fees?)\b',label) and value:
                        extra=True
""")
        before(10318,"        if extra and (not totals or totals is subtotals): issues.append('payable amount unknown')\n")
    if 'V' in flags:
        assert 'R' in flags
        swap(1697,'for attempt in range(2):','for attempt in range(2 if terminal else 4):')
    if 'T' in flags:
        assert 'E' in flags
        swap(10532, "and seen.get('ok') is True:", """and seen.get('ok') is True and str(seen.get('status') or '').strip().lower() not in ('failed','pending','error','rejected','declined') and seen.get('accepted') is not False:""")
        swap(10532, r"re.search(r'\b(?:decline|declining|will not buy|will not purchase)\b',text,re.I)",r"""re.fullmatch(r"(?:i (?:will decline|am declining) (?:this|the) (?:order|purchase)|i will not (?:buy|purchase) (?:it|this))[.!]?",text.strip(),re.I)""")
        swap(10532, "'declin' in duty['step'].lower()", r"""re.fullmatch(r'(?:tell|inform|notify) me (?:that )?you are declining[.!]?',duty['step'].strip(),re.I)""")
    if 'J' in flags:
        before(11122,"""            if isinstance(seen,dict) and (seen.get('applied') is True or seen.get('partial') is True or self.read_basket(seen) is not None):
                self.cart_at=self.step
                self.cart_seen_at=-1
                self.recent_cart=None
                self.cart_uncertain=True
""")
    if 'I' in flags:
        assert 'J' in flags
        before(11122,"""            if isinstance(seen,dict) and seen.get('applied') is False and set(seen)<= {'applied','ok','cart','amount_due'}:
                same=self.read_basket(seen)
                old=self.order_view()
                if (same and not same[4] and not old[4] and same[0]==old[0] and same[2] is not None and
                     same[2]==old[2] and all(set(t)=={self.id_key,self.units_key} for t in seen.get('cart',[]))):
                    return
""")
    if 'O' in flags:
        before(10541,r"""        if asking and re.search(r'\b(?:compare|comparing|comparison|plan|search|searching|research|looking|browse|browsing|preview|review|explore|later)\b',text,re.I):
            asking=False
""")
    return ''.join(out)

def module(flags=''):
    code=source(flags)
    assert len(code.encode())<900000
    a=ModuleType("study")
    exec(compile(code,"<study>","exec"),vars(a))
    a.time=SimpleNamespace(monotonic=lambda:0.,sleep=lambda n:None)
    a.random=SimpleNamespace(random=lambda:.5)
    return a
