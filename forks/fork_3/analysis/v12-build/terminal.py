"""Preserve valid terminal arguments and require real notice evidence."""


def patch(src):
    def edit(old, new):
        nonlocal src
        assert src.count(old) == 1, old
        src = src.replace(old, new)

    edit("        def valid(v,p):\n            if 'const'", """        matches = {}
        def valid(v,p):
            if type(p) is bool:
                return p
            if 'const'""")
    edit("if isinstance(branch,dict) and _dump(_shape(v,branch,'',bad))==_dump(v) and not bad and valid(v,branch):",
         "if _dump(_shape(v,branch,'',bad))==_dump(v) and not bad and valid(v,branch):")
    edit("""                            matched += 1
                    if not matched or matched!=(len(forms) if key=='allOf' else 1):""", """                            matched += 1
                            if isinstance(branch,dict):
                                matches.setdefault(id(p),[]).append(branch)
                    if not matched or key=='oneOf' and matched!=1 or key=='allOf' and matched!=len(forms):""")
    edit("""        def walk(form,data,prefix,scope=True):
            out = {}""", """        def walk(form,data,prefix,scope=True):
            out = {}
            for branch in matches.get(id(form),[]):
                walk(branch,data,prefix,scope)""")
    edit("                detail = p.get('description') or ''", """                detail = '. '.join(b.get('description') or '' for b in [p]+matches.get(id(p),[]))""")
    edit("            if _words(k)=='reason' and (not doc", r"""            if re.search(r'\b(code|identifier|reference|token|key|id|do not use prose)\b',doc):
                continue
            if _words(k)=='reason' and (not doc""")
    edit("'I will not place an order.'):", "'I will not place an order.','No order placed','No purchase.'):")
    at = src.index("            if isinstance(answer, dict) and answer.get('error'):",src.index('    def send(self, questions:'))
    src = src[:at] + r"""            if self.__dict__.get('turn'):
                self.__dict__.setdefault('notices',{})[len(self.done_log)] = self.cart_mark(),self.version,self.cart_at,text
""" + src[at:]
    edit("    def gate(self, stage: str) -> tuple[bool, str]:", r"""    def delivered(self,k,duty):
        event = self.__dict__.get('notices',{}).get(k)
        if not event or event[:3]!=(self.cart_mark(),self.version,self.cart_at):
            return False
        subject = re.split(r'\b(?:notify|inform|tell|message|notice)\b(?: me)?(?: that)?',duty.lower())[-1].strip(' .')
        for s in re.split(r'[.!;](?:\s+|$)',event[3].lower()):
            if re.search(r'\?|\b(if|unless|should|would|whether)\b',s):
                continue
            if re.search(r'\b(declin\w*|without buying|no purchase)\b',subject):
                if re.search(r'\b(?:i (?:am declining|decline|will (?:decline|not (?:buy|order|purchase)))|no (?:purchase|order) (?:will be|was)|(?:ending|will end (?:the|this) request) without (?:buying|a purchase))\b',s):
                    return True
            elif subject and subject==s.strip():
                return True
        return False

    def gate(self, stage: str) -> tuple[bool, str]:""")
    edit("""                    if proved:
                        self.approved_sig = self.offer_proof[2]
                    evidence = {k for e in shown for k in _items(e.get('lines')) if isinstance(k,int) and k in proof and self.done_steps[k-1]>0}""", r"""                    evidence = {k for e in shown for k in _items(e.get('lines')) if isinstance(k,int) and k in proof and self.done_steps[k-1]>0}
                    for j,p in enumerate(steps):
                        if p['messages'] and re.search(r'(?i)\b(notify|inform|tell|message|notice)\b',p['step']):
                            lines = _items(shown[j].get('lines')) if len(shown)==len(steps) else ()
                            if not any(k in lines and self.delivered(k,p['step']) for k in evidence):
                                return False,'Deliver the required notice before finishing.'
                    if proved:
                        self.approved_sig = self.offer_proof[2]""")
    return src
