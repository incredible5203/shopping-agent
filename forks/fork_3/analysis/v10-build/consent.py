"""Bind shopper consent to the proposal at message time and recheck before ordering."""
def patch(src):
    # The ordinary cart marker is also used for recovery and transport holds.
    def edit(old, new, n=1):
        nonlocal src
        assert src.count(old) == n, (old, src.count(old))
        src = src.replace(old,new)

    edit("    def gate(self, stage: str)", r'''    def terms(self, action):
        total, lines = self.order_figures()
        return json.dumps([self.roles.get('buy'),action,len(self.incidents),float(total) if total is not None else None,float(self.fees()),self.bill_terms(lines),self.receipt().get('cart'),self.receipt().get('parts',{}),sorted((i,n,self.price_of(i)) for i,n in lines.items()),self.budget,self.brief.get('budget_scope'),sorted(self.__dict__.get('amendments',{}).items()),sorted(self.needs_now())],sort_keys=True)

    def shown_price(self,text):
        due = self.order_figures()[0]
        text = re.sub(r'\$(\d+(?:\.\d+)?)',r'\1 US dollars',text)
        text = re.sub(r'(?i)(\d+(?:\.\d+)?\s*(?:us cents?|cents?|usd|us dollars?|eur|gbp))\s+total\b',r'total \1',text)
        for match in re.finditer(r'(?i)(?:\b(?:total(?: of| is)?|pay|for|costs?|amount due|charge|at)\s*[:=]?\s*|\$)(\d+(?:\.\d+)?)\s*(us cents?|cents?|usd|us dollars?|eur|gbp)\b',text):
            amount = float(match[1])
            unit = match[2].lower()
            if unit in ('usd','us dollar','us dollars') and _cents_budget(self):
                amount = _cents_of(amount)
            if due is None or unit in ('eur','gbp') or abs(amount-due)>1e-9:
                return False
        return due is not None

    def approval_matches(self,args):
        signed = self.__dict__.get('approved_sig')
        if signed and signed == self.terms(args):
            return True
        if signed:
            self.approved_sig = None
            self.gate_ok = {p for p in self.gate_ok if p[0]!='order'}
            self.offer_proof = None
        return False

    def gate(self, stage: str)''')
    old = "self.__dict__.get('approved_sig') != _cart_sig(self)"
    assert src.count(old) == 3
    src = src.replace(old, 'not self.approval_matches(action)', 2)
    src = src.replace(old, "not self.approval_matches(self.__dict__.get('proposed_order',{}))")
    edit("        duty = stage == 'order' and", """        action = self.__dict__.get('proposed_order')
        if action is None:
            action = self.proposed_order = self.ending_args('buy') if stage == 'order' and self.approval_due() else {}
        duty = stage == 'order' and""")
    # Keep the stage API intact for existing callers and test observers.
    import re
    src, count = re.subn(r"(?m)^( +)(go, said = self.gate\('order'[^\n]*)$",r"\1self.proposed_order = args\n\1\2",src)
    assert count == 3
    edit("                batch = self.send([(1, '', text)], 1)", r"""                before = self.terms(action) if stage == 'order' and self.approval_due() else None
                batch = self.send([(1, '', text)], 1)
                if batch and before and self.shown_price(text):
                    answer = batch[-1][-1].lower()
                    if re.search(r'\b(if|provided|unless|long as|but|only|conditional|assuming|subject to|until|except|contingent|requires?|free)\b|[$€£]|\d\s*(?:cents?|dollars?|usd|eur|gbp)\b',answer):
                        if not self.__dict__.get('direct_limits') or re.search(r'\b(?:unless|except|until)\b',answer) or 'exactly' in answer and not self.shown_price(answer.replace('exactly','')):
                            self.offer_proof = None
                            continue
                    if self.__dict__.get('direct_limits') and not self.price_limit() and json.loads(before)[:-4]==json.loads(self.terms(action))[:-4]:
                        before = self.terms(action)
                    self.offer_proof = (len(self.done_log),self.step,before)
""")
    edit("        reply = self.done_log[asks[-1] - 1]", """        if self.__dict__.get('offer_proof') != (asks[-1],self.done_steps[asks[-1]-1],self.terms(self.proposed_order)):
            return False
        reply = self.done_log[asks[-1] - 1]""")
    edit("        if re.search(NOT_YET, reply, re.I) or", r"""        if self.__dict__.get('amendments'):
            reply = re.sub(r'(?i)\bno (?:more|higher) than (?=[$]?\d)','at most ',reply)
        if re.search(NOT_YET, reply, re.I) or""")
    edit("self.__dict__['approved_sig'] = _cart_sig(self)", "self.approved_sig = self.offer_proof[2]")
    edit("        self.incidents.append(event)", """        self.incidents.append(event)
        self.offer_proof = self.approved_sig = None
        self.gate_ok = {p for p in self.gate_ok if p[0]!='order'}""")
    edit("            faults = self.buy_faults()\n            if faults:\n                self.buy_repair(faults)", """            self.proposed_order = args
            faults = self.buy_faults()
            if faults:
                self.buy_repair(faults)""")
    edit("            if self.is_buy(name, args) and (not self.is_refuse(name, args)):\n                faults = self.buy_faults()", """            if self.is_buy(name, args) and (not self.is_refuse(name, args)):
                self.proposed_order = args
                faults = self.buy_faults()""")
    edit("            self.read_bill(seen, view)", """            self.read_bill(seen, view)
            if view and self.receipt() and self.__dict__.get('approved_sig'):
                self.approval_matches(self.__dict__.get('proposed_order',{}))""")
    edit("        if whole:\n            self.cart_lines = {}", """        if whole and self.cart_lines != stated or any(self.cart_lines.get(i,0)!=n for i,n in stated.items()):
            self.offer_proof = self.approved_sig = None
            self.gate_ok = {p for p in self.gate_ok if p[0]!='order'}
        if whole:
            self.cart_lines = {}""")
    edit("        self.cart_lines = after", """        if self.cart_lines != after:
            self.offer_proof = self.approved_sig = None
            self.gate_ok = {p for p in self.gate_ok if p[0]!='order'}
        self.cart_lines = after""")
    if "if only and only != {path}:" in src:
        # Only an explicitly scoped negative add-on choice can be built with a purchase.
        edit("                if only and only != {path}:\n                    continue", """                if only and only != {path}:
                    if build=='buy' and prefix and field=='decline' and key in form.get('required',[]) and 'boolean' in _kinds(p) and re.fullmatch('decline .+ only',_words(p.get('description'))):
                        out[key] = True
                    continue""")
    return src
