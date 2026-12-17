"""Small reversible edits for the offline v3 planning comparison. Importing has no side effects."""

PIN = '8f0692c564e72be6f3b6913560841a1ef5edff2a60b92567b1bcbed55e825846'


def apply(source: str, arms: str) -> str:
    def change(old, new):
        nonlocal source
        assert source.count(old) == 1, old
        source = source.replace(old, new)

    if 'A' in arms:
        change('return self.msg_limit - self.msg_used > self.reserved() and self.left() > self.tail()',
               "return self.msg_limit - self.msg_used > self.reserved()+self.remaining_sends('choose') and self.left() > self.tail()")
        change('if self.gate_stage:\n            return True',
               "if self.gate_stage:\n            return self.gate_stage!='choose' or self.msg_limit-self.msg_used>self.reserved()")
    if 'R' in arms or 'U' in arms:
        change('labels=[m[1]]',
               r"""labels=[p.setdefault('_topic',self.lanes[n][0])] if self.lanes.get(n) and not self.brief.get('ask_first') and re.search(r'\bask me what you need\b',self.request,re.I) and re.fullmatch(r'ask (?:the shopper|me) what (?:is needed|they need|you need)(?: before choosing(?: products)?)?\.?',t,re.I) else [m[1]]""")
        if 'U' in arms:
            change("p.setdefault('_topic',self.lanes[n][0])", "self.lanes[n][0]")
    if 'B' in arms:
        change("                labels=[m[1]]", r"""                labels=[m[1]]
                generic=r'ask (?:the shopper|me) (?:what(?:ever)?|anything) (?:is needed|(?:they|you) need)'
                if self.lanes.get(n) and not self.brief.get('ask_first') and re.fullmatch(generic+r'(?: before (?:choosing|selecting)(?: products| items)?)?[.!]?',t,re.I):
                    rest,k=re.subn(r'\b'+generic+r'(?=[.!?,;]| and |$)','',self.request,flags=re.I)
                    if k==1 and not re.search(r'\b(?:ask|check|confirm|clarify|consult|verify|before|find out|learn)\b',rest,re.I):
                        labels=[p.setdefault('_topic',self.lanes[n][0])]""")
    if 'D' in arms:
        change('return self.msg_limit - self.msg_used > self.reserved() and self.left() > self.tail()',
               """shelf=any(p['messages'] and not p['reply'] for p in self.due('choose')) and not self.gate_due('end')
        return self.msg_limit - self.msg_used > self.reserved()+shelf and self.left() > self.tail()""")
    if 'C' in arms:
        anchor = '        self.gate_stage, self.in_gate_step = stage, False'
        change(anchor, """        if stage=='choose' and self.msg_used>=self.msg_limit and all(p['messages'] for p in self.due(stage)) and not any(k=='send' and s==stage for _,k,s in self.duty_lines.values()):
            return False, 'No message left for the required step.'
""" + anchor)
    if 'X' in arms:
        # Deliberately harmful. Erasing every choice duty must fail the adverse controls.
        change("        if not self.approval_due() and (self.needs_consent",
               "        self.process=[p for p in self.process if p['when']!='choose']\n        if not self.approval_due() and (self.needs_consent")
    return source


def transform(source: str) -> str:
    return apply(source, 'C')
