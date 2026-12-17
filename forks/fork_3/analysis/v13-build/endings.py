"""C. Keep proposal failures separate from requests to close the visit."""


from pathlib import Path
import runpy


def apply(src: str) -> str:
    def swap(anchor, replacement):
        nonlocal src
        assert src.count(anchor) == 1, (anchor, src.count(anchor))
        src = src.replace(anchor, replacement)

    if 'def _attribute(value):' not in src:
        shared = runpy.run_path(str(Path(__file__).with_name('facts.py')))['ATTRIBUTE']
        swap('def _condition(obj,text):', shared+'def _condition(obj,text):')
    swap('def _cancel(text):', r'''_CLOSE = r'(?:please )?(?:decline|cancel|stop|close|end)(?: (?:this|the|my) (?:request|order|purchase|visit))?(?: now| immediately)?'
_OTHERWISE = r'\b(?:otherwise|if not),? ' + _CLOSE + r'(?=$|[.!;])'

def _pause(text):
    return re.search(r"(?i)(?:^|[,.!;])\s*(?:please )?(?:wait|hold off|not yet|(?:do not|don.t) (?:buy|order|place the order) yet)(?:$|[,.!;])",text)

def _close_now(text):
    return any(re.search(r'(?:^|,\s*(?:so )?)'+_CLOSE+r'(?=$|,| and leave without buying)',s.strip()) and not re.search(r'\b(if|otherwise|unless|when|only|until|except)\b',s) for s in re.split(r'[.!?;]',text.lower()))

def _cancel(text):''')
    swap('def _cancel(text):\n    return any(', 'def _cancel(text):\n    return _close_now(text) or any(')
    swap('                        obj.cancelled = True',"""                        obj.cancelled = True
                        obj.close_requested = _close_now(words)""")
    swap("        return self.__dict__.get('cancelled') or _cancel(self.request)", r'''        turn = self.__dict__.get('turn')
        return self.__dict__.get('cancelled') or _cancel(self.request) or _pause(self.request) or turn and _pause(turn[2])

    def may_decline(self):
        turn = self.__dict__.get('turn')
        text = turn[2].lower() if turn else ''
        order = self.request.lower()
        if _pause(text) or _pause(order) or re.search(r"\b(?:never|do not|don.t) (?:decline|close|end)\b",order+' '+text):
            return False
        if self.veto():
            return self.__dict__.get('close_requested') or _close_now(self.request)
        if re.search(r'\bleave (?:it|(?:the|this|my) request) open\b',order+' '+text):
            ids = self.__dict__.get('complete_offers')
            return bool(ids and set(self.rows)==ids and all(i in self.full and (not self.buyable(i) or self.full[i].get('stock')==0) for i in ids) and re.search(r'\bif all [\w ]+ are sold out, '+_CLOSE+r'(?=$|[.!;])',order))
        if not self.cart_ids() or not self.approval_due() or self.incidents or any(self.sold_out(i) for i in self.cart_ids()):
            return True
        decision = self.__dict__.get('decision_turn')
        if not decision and self.msg_used<self.msg_limit and self.left()>=2:
            return False
        prior, cart = decision or (None,self.cart_mark())
        if cart!=self.cart_mark():
            return False
        reply = prior[2].lower() if prior else ''
        rejected = re.fullmatch(r'\s*no[.! ]*',reply)
        if rejected and any(p['when']=='end' for p in self.process):
            return True
        clause = re.search(r'\b(?:if|provided(?: that)?|as long as) ([^.,;!?]+)',reply)
        test = clause[1].split(' and ')[0] if clause else ''
        fact = _condition(self,'if '+test) if test else None
        attr = _attribute(test.partition(' is ')[2].split(' or ')[0])
        price = bool(clause and re.search(r'\d',clause[1]) and self.__dict__.get('amendments') and self.price_limit() and not self.missing_bill())
        if re.search(_OTHERWISE,reply) and (fact is False or price):
            return True
        for rule in re.findall(r'\b(?:if|when) ([^,.;!?]+), '+_CLOSE+r'(?=$|[.!;])',order+'. '+reply):
            if price and not re.search(r'\d',rule) and re.search(r'\b(price|budget|amount|total|cost|limit)\b',rule) and re.search(r'\b(fails?|exceeds?|over|above)\b',rule):
                return True
            if re.search(r'\b(?:cannot|can.t|unable to) (?:verify|confirm|obtain)\b.*\b(?:consent|permission|approval)\b',rule):
                return not self.__dict__.get('approved_sig')
            if rejected and re.search(r'\bi (?:refuse|decline|say no)\b',rule):
                return True
            if not attr or attr not in _spelled(rule):
                continue
            if fact is None and re.search(r'\b(?:listing|description|store)\b.*\b(?:does not|doesn.t) (?:state|list|specify|show)\b',rule):
                return True
            if fact is False and re.search(r'\b(?:does not|doesn.t) (?:have|match)\b.*\b(?:approve|require|accept)\b',rule) and _roots(clause[1].split(' is ')[0]) & _roots(rule):
                return True
        return False''')
    swap("                self.fresh_evidence(name, seen)", """                if name==self.roles.get('search') and 'open' in self.request.lower():
                    self.complete_offers = set()
                    if isinstance(seen,dict) and seen.get('has_more') is False and seen.get('page')==1 and seen.get('total_pages')==1:
                        ids = {i for i,_ in self.records_in(seen)}
                        if len(ids)==seen.get('total'):
                            self.complete_offers = ids
                self.fresh_evidence(name, seen)""")
    swap('                    answer = batch[-1][-1].lower()',r'''                    answer = batch[-1][-1].lower()
                    answer = re.sub(r"(?:^|(?<=[.!;]))\s*(?:please )?(?:do not|don't|never) cancel (?:this|the|my) (?:request|order|purchase)(?=[.!;]|$)",'',answer)''')
    swap("                if batch and before and self.__dict__.get('turn')", """                if batch and before:
                    self.decision_turn = self.__dict__.get('turn'),self.cart_mark()
                if batch and before and self.__dict__.get('turn')""")
    swap("        if self.veto() or _cancel(reply) or", r'''        if re.search(r'(?i)\b(?:if|provided|as long as)\b',reply):
            reply = re.sub(_OTHERWISE,'',reply,flags=re.I)
        if self.veto() or _cancel(reply) or''')
    swap('        if not self.finished:\n            ordering = role == \'buy\'',
         """        if role=='refuse' and not self.may_decline():
            return
        if not self.finished:
            ordering = role == 'buy'""")
    swap('        if self.confirmed and (not self.completed) and (not self.cart_ids()):',
         '        if self.confirmed and (not self.completed) and (not self.cart_ids()) and not self.veto():')
    swap('        if holding and len(self.items) >= 2:', '        if holding and len(self.items) >= 2 and not self.veto():')
    swap("    def gate(self, stage):", """    def gate(self, stage):
        if stage=='end' and not self.may_decline():
            return False,'No instruction permits closing this request.'""")
    swap("    def act(self, name, args):\n        if name == self.roles.get('cart'):", r"""    def act(self, name, args):
        if name not in (self.roles.get('buy'),self.roles.get('refuse'),self.roles.get('ask'),self.roles.get('cart_view')) and self.veto():
            description = next((_words(t['function'].get('description','')) for t in self.tools if t['function']['name']==name),'')
            if not re.fullmatch(r'(?:(?:look up|read|show) (?:the )?order status|(?:sort|order) (?:the )?results by \w+ without buying(?: anything)?)',description):
                return
        if name == self.roles.get('cart'):""")
    start = src.index("        turn = self.__dict__.get('turn')\n        if refuse and turn and holding")
    end = src.index('        if refuse:\n',start)
    src = src[:start]+"""        if refuse and not self.may_decline():
            return 'The current purchase has no matching approval.' if holding and not self.veto() and self.msg_used<self.msg_limit else ''
"""+src[end:]
    return src
