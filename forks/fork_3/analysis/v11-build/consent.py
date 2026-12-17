"""Preserve attributable shopper decisions at checkout. Applied to v10 checkout."""


def patch(src: str) -> str:
    def edit(old, new, n=1):
        nonlocal src
        assert src.count(old) == n, old
        src = src.replace(old, new)

    def section(start, end, value):
        i = src.index(start)
        edit(src[i:src.index(end,i)],value)

    edit("def _store_call(obj, client, name, args):", r"""def _cancel(text):
    return any(re.search(r"\b(?:cancel (?:this|the|my) (?:request|order|purchase)|please (?:decline|cancel|stop)(?: (?:the |this )?(?:order|purchase|request))?(?: now)?|(?:do not|don't|never) (?:buy|order|purchase|place (?:the |this |my )?order)(?: anything)?|(?:withhold|deny|withdraw|revoke|refuse) (?:my )?(?:permission|consent|approval)(?: to (?:purchase|buy|order))?|leave without buying)(?:$|[,.!;])",s) and not re.search(r'\b(if|unless|when|until|only|otherwise|before|after|except)\b',s) for s in re.split(r'[.!?;]',text.lower().strip()))

def _store_call(obj, client, name, args):""")
    edit("        obj.step = step\n        obj.finished = data['finished']", r"""        obj.step = step
        obj.finished = data['finished']
        if name==obj.roles.get('ask'):
            replies = [seen] if isinstance(seen,str) else []
            if isinstance(seen,dict) and not any(seen.get(k) for k in ('error','echo','replayed')):
                replies = [v for k,v in seen.items() if isinstance(v,str) and re.fullmatch(r'(?:(?:shopper|user|customer) )?(?:reply|answer|response|message|text)',_words(k))]
            obj.turn = None
            if not data.get('replayed'):
                if len(replies)==1:
                    obj.turn = (step,args,replies[0])
                for words in replies:
                    if _cancel(words) and ('cancel' in words.lower() or not re.search(r'(?i)\b(?:wait|not yet|hold off)\b',words)):
                        obj.approved_sig = obj.offer_proof = None
                        if isinstance(obj,Cairn) and obj.approval_due() and re.fullmatch(r"(?i)\s*no[,. ]+(?:please )?(?:do not|don't) (?:buy|order|purchase|place (?:the |this )?order)[.! ]*",words) and any(obj.proposal(t) for t in _strings(args)):
                            continue
                        obj.cancelled = True""")
    edit("            _update_limits(self,words)", """            if self.__dict__.get('turn'):
                words = self.turn[2]
                _update_limits(self,words)
            else:
                self.direct_limits = {}
                self.limit_fallback = False""",2)
    edit("    def shown_price(self,text):", r"""    def veto(self):
        return self.__dict__.get('cancelled') or _cancel(self.request)

    def proposal(self,text):
        if not re.search(r'(?i)\b(?:(?:may|can|shall|should|could) (?:i|we) (?:place|order|purchase|buy|proceed|check out|submit)|(?:approve|confirm|authorize) (?:the |this |my )?(?:order|purchase|checkout)|(?:place|submit) (?:the |this )?order\?)\b',text):
            return False
        if re.search(r'\b(?:buy|purchase|order) (?:one|two|an?|\d+) ',_words(text)) and not any(_stem(i.name) & _stem(text) for i in self.items):
            return False
        for item in self.items:
            noun = _words(item.name).split()
            if noun:
                m = re.search(r'\b(\d+|one|two|three|four|five|six|seven|eight|nine|ten) (?:(?!and )\w+ ){0,3}?'+re.escape(noun[-1].rstrip('s'))+r's?\b',_words(text))
                if m:
                    v = m[1]
                    if (int(v) if v.isdigit() else 'zero one two three four five six seven eight nine ten'.split().index(v))!=item.qty:
                        return False
        return self.shown_price(text)

    def shown_price(self,text):""")
    section("        text = re.sub(r'\\$(\\d+(?:\\.\\d+)?)',r'\\1 US dollars',text)", "    def approval_matches(self,args):", r"""        text = re.sub(r'(?i)(\$|\bUSD\s*)(\d+(?:\.\d+)?)',r'\2 USD',text)
        if re.search(r'(?i)[€£]|\b(eur|gbp)\b',text):
            return False
        for value,unit in re.findall(r'(?i)\b(\d+(?:\.\d+)?)\s*((?:us )?cents?|usd|(?:us )?dollars?)\b',text):
            amount = float(value)
            if self.brief.get('budget_unit') and ('cent' in unit.lower()) != bool(_cents_budget(self)):
                amount = _cents_of(amount) if _cents_budget(self) else amount/100
            if due is None or abs(amount-due)>1e-9:
                return False
        return due is not None

""")
    edit("                text = max(_strings(args), key=len, default='')", """                text = next((t for t in _strings(args) if self.message_args(t)==args), '')
                if args != call.get('args'):
                    break""")
    edit("                if batch and before and self.shown_price(text):", """                if batch and before and self.__dict__.get('turn') and self.turn[:2]==(self.step,args) and self.proposal(text):""")
    edit(r"|[$€£]|\d\s*(?:cents?|dollars?|usd|eur|gbp)\b',answer)",r"|[$€£]|\b(?:usd|eur|gbp)\s*\d|\d\s*(?:cents?|dollars?|usd|eur|gbp)\b',answer)")
    edit("                        if not self.__dict__.get('direct_limits') or re.search(r'\\b(?:unless|except|until)\\b',answer) or 'exactly' in answer and not self.shown_price(answer.replace('exactly','')):",r"""                        restated = re.search(r'\b(?:approve|confirm) (?:the )?(?:total|charge|price|amount)\b',answer) and not re.search(r'\b(?:if|but|unless|only|provided|except|until|subject)\b',answer) and self.shown_price(answer)
                        if not restated and (not self.__dict__.get('direct_limits') or re.search(r'\b(?:unless|except|until)\b',answer) or 'exactly' in answer and not self.shown_price(answer)):""")
    section("        reply = self.done_log[asks[-1] - 1].split(", "        if self.__dict__.get('amendments'):", """        if not self.__dict__.get('turn') or self.turn[0]!=self.offer_proof[1]:
            return False
        reply = self.turn[2]
        if self.veto() or _cancel(reply) or re.search(r'(?i)\\b(?:not|never|haven.t|hasn.t|isn.t|wasn.t) (?:yet )?(?:authori[sz]|approv|allow|permit|consent|confirm|grant|purchas|order|buy)\\w*\\b',reply):
            return False
""")
    edit("                    if proved or not (held or (stage == 'order' and self.approval_due())):", """                    evidence = {k for e in shown for k in _items(e.get('lines')) if isinstance(k,int) and k in proof and self.done_steps[k-1]>0}
                    if (proved or not (held or (stage == 'order' and self.approval_due()))) and not unproven and (evidence or stated):""")
    edit("        out = self.checkout_risks()\n        limit = self.price_limit()", """        out = self.checkout_risks()
        if self.veto():
            out.append('shopper cancelled')
        limit = self.price_limit()""")
    edit("        if role == 'buy':\n            if self.finished or", """        if role == 'buy':
            if self.veto() or self.finished or""")
    section("            closing = intent=='refuse' and (self.approval_due()", "            if closing:", """            if intent=='buy' and self.veto():
                out.append((cid,'The shopper cancelled this request.'))
                continue
            closing = intent=='refuse' and (self.veto() or self.approval_due() and not (self.built and self.cart_ids() and self.msg_used<self.msg_limit and self.left()>=2))
""")
    edit("        if whole and buy and (holding or", """        if self.veto():
            buy,go = None,False
        if whole and buy and (holding or""")
    return src
