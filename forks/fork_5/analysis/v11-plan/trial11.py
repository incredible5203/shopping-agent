"""Disposable source transformations. Never installed as a candidate."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base11 import SOURCE
def trial(arm):
    code=SOURCE.decode()
    if arm=='v10':return code
    def change(a,b):
        nonlocal code
        assert code.count(a)==1,a
        code=code.replace(a,b)
    step=r"""        if not re.fullmatch(r'(?:obtain|get|request|ask for) (?:my )?(?:explicit |final )?(?:approval|permission|consent)(?: before (?:checkout|ordering|paying|purchasing))?[.]?',steps[0]['step'],re.I):"""
    ask=r"""        if not re.search(r'\b(?:approve|authorize|authorise|confirm) (?:this|the|my|your) (?:basket|order|cart|purchase)\b',text,re.I):"""
    if 'A' in arm or 'B' in arm or 'C' in arm or 'S' in arm:
        prefix=step.replace('if not re.fullmatch','ordinary = re.fullmatch')[:-1]
        alias='CART_READY + CART_APPROVAL + BEFORE_CHARGE'
        if 'B' in arm:
            alias=r"""CART_READY + r'ask (?:me|the (?:customer|shopper)) to approve (?:the|this|my) (?:basket|order|cart|purchase)(?: and wait for (?:my |their )?(?:yes|approval|consent))?' + BEFORE_CHARGE"""
        change(step,prefix+f"""
        direct = re.fullmatch({alias} + r'[.]?',steps[0]['step'].strip(),re.I)
        if not ordinary and not direct:""")
    if 'I' in arm:
        change(ask,ask.replace("if not re.search","primary = re.search")[:-1]+r"""
        secondary = re.match(r'^(?:(?:do|can|will|would) you )?(?:please )?(?:approve (?:purchasing |buying )?(?:(?:this|the) )?(?:basket|cart|order|purchase)|(?:shall|may|can|should) i buy (?:the|this) (?:basket|cart))\b',text.strip(),re.I)
        if not primary and not secondary:""")
    if 'C' in arm or 'S' in arm:
        at="        for clause in other:\n            if re.fullmatch(ASK_FIELD, clause, re.I):"
        extra = r"""        if not ordinary:
            if (self.order_cancelled or self.order_paused or self.purchase_pending or self.gate_ok
                    or self.forbidden or self.no_contact or self.before_silent or self.silent_order
                    or any(v[1] for v in self.receipts.values()) or self.basket_issue(self.order_view())):
                return False
            if (not re.match(r'^(?:(?:do|can|will|would) you )?(?:please )?(?:(?:approve|confirm|authori[sz]e) (?:purchasing |buying )?(?:(?:the|this|your|my) )?(?:basket|cart|order|purchase)|(?:shall|may|can|should) i buy (?:the|this) (?:basket|cart))\b',text.strip(),re.I)
                    or re.search(r"\b(?:and|also|renew|subscribe|replace|swap|recurring|instead|except|unless|different|change|plus|only|but|which|provided|agree|accept|waive|fee|add|ship|donate)\b",text,re.I)):
                return False
            if any(re.search(r'\b(?:itemi[sz]\w*|breakdown|describe|description|exact words|verbatim|must say|write|repeat|detail(?:ed|s)? (?:the|my)|before you|prior to|first send|permission|consent|address|separate(?:ly)?|text me|receipt|code word)\b',s,re.I) for s in other):
                return False
"""
        if 'I' in arm:extra=extra.replace('not ordinary:', 'not ordinary or not primary:')
        if 'S' in arm:
            extra+=r"""            amount = r'(?: for (?:a total of )?| at | totali[sz]?ing )([0-9]{1,10}(?:[.][0-9]{1,4})?) ([a-z]+(?: [a-z]+)??)(?: total)?'
            direct = r'(?:(?:do|can|will|would) you )?(?:please )?(?:(?:approve|confirm|authori[sz]e) (?:purchasing |buying )?(?:(?:the|this|your|my) )?(?:basket|cart|order|purchase)|(?:shall|may|can|should) i buy (?:the|this) (?:basket|cart))'
            match = re.fullmatch(direct + amount + r'[?](?: reply yes to (?:buy|purchase|place the order)[.]?)?',text.strip(),re.I)
            bag, prices, total, unit, issues = self.order_view()
            if (not match or not unit or match[2].casefold() != unit.casefold() or total is None
                    or abs(float(match[1])-total)>1e-8 or not self.quote_matches(text,True)):
                return False
            if any(re.search(r'\b(?:say|put|cite|spell|wording|worded|requirement|approval|authorize|outline|itemization|notifying|notification|condition|using|attach|present|supply|detail|display|email|call|text|beforehand|readout|relay|give|prior|recap|passphrase|password|prefix|suffix|describe|ask)\b',s,re.I) for s in other if not re.fullmatch(ASK_FIELD,s,re.I)):
                return False
"""
        if 'R' in arm:
            extra+="""            if self.rushed() or self.left() < 2 + (len(self.cart_lines) if self.current_offer_tool() and self.reserved_at != self.cart_at else 0):
                return False
"""
        if 'Q' in arm:
            extra=extra.replace('for s in other if not re.fullmatch(ASK_FIELD,s,re.I)', """for clause in other if not re.fullmatch(ASK_FIELD,clause,re.I)
                   for s in [re.sub(r'"[^"]+"', '', clause) if re.search(r'\\b(?:category|aisle|shelf|department) "',clause,re.I) else clause]""")
        if 'N' in arm:
            change('if not primary and not secondary:', 'if not primary and (ordinary or not secondary):')
            extra=extra.replace('if not ordinary or not primary:', 'if not ordinary:')
            extra=extra.replace(" for (?:a total of )?| at | totali[sz]?ing "," for (?:a total of )?| with a total of | at | totali[sz]ing ").replace('buy|purchase|place the order','buy|purchase|proceed|place the order')
        change(at,extra+at)
    if 'X' in arm:
        change('ok = asking and self.affirmative(words) and self.quote_matches(text,total)','ok = self.affirmative(words)')
    if 'D' in arm:
        change('asking = bool(text) and self.consent_question(text)',r"""asking = bool(text) and (self.consent_question(text) or bool(re.search(r'\b(?:approve|authorize|confirm)\b',text,re.I)))""")
    if 'L' in arm:
        change('        if not claims or sorted(str(c.get(','''        if stage == 'order' and len(steps) == 1 and self.approval_step(steps[0]) and any(k == key and steps[0]['step'] in covers for k,covers in self.receipts.values()):
            return True
        if not claims or sorted(str(c.get(''')
    if 'E' in arm:
        change("or len(args) != 3 or self.receipts or self.gate_ok):","or len(args) != 3 or self.gate_msgs or any(v[1] for v in self.receipts.values()) or self.gate_ok):")
    if 'T' in arm:
        change('        if matched[0].musts:\n            for need in (*matched[0].musts, *matched[0].told):',
               '        if matched[0].musts or matched[0].told:\n            for need in (*matched[0].musts, *matched[0].told):')
    if 'H' in arm:
        at="            view = self.order_view()\n            parts.append('Current verified amount and unit if known: '"
        change(at,"""            if len(steps) == 1 and self.approval_step(steps[0]) and not self.gate_msgs:
                parts.append('For a simple approval use just this question. Do you approve this basket?')
"""+at)
    if 'W' in arm and 'S' in arm:
        at='            if (self.order_cancelled or self.order_paused or self.purchase_pending or self.gate_ok'
        change(at,r"""            if '?' in self.request:
                return False
            terms = set(('a an the this these my i from in of for on is are as at per by with that and or all '
                         'buy order get purchase select choose use spend finish following item items product products '
                         'listing listings fields details named matches meets matching requirements combination '
                         'cheapest lowest price prices cost total budget stock available exact exactly category '
                         'shelf department aisle store unit units one two three four five no extra substitutes '
                         'if such fits decline most within tool calls you may send messages').split())
            terms.update(re.findall('[a-z]+',str(self.brief.get('budget_unit') or '').casefold()))
            for clause in other:
                if re.fullmatch(ASK_FIELD,clause,re.I):
                    continue
                plain = re.sub(r'(?i)\b(?:category|aisle|shelf|department|with|exactly) "[^"\n]+"', '', clause)
                if re.search(r'[^a-z0-9 ,.-]',plain,re.I) or set(re.findall('[a-z]+',plain.casefold()))-terms:
                    return False
"""+at)
    if 'G' in arm:
        at="            view = self.order_view()\n            parts.append('Current verified amount and unit if known: '"
        change(at,"""            if self.msg_used < self.msg_limit and self.approval_context():
                parts.append('Only if ready to request this approval and no other content is required, ask just "Do you approve this basket?" Wait for the reply. Keep any hold.')
"""+at)
        source=trial('BISRNQW' if 'W' in arm else 'BISRNQ')
        block=source[source.index('    def simple_permission('):source.index('    def gate_message(')]
        def cut(before,after,to):
            nonlocal block
            i=block.index(before)
            j=block.index(after,i)
            block=block[:i]+to+block[j:]
        block=block.replace('simple_permission(self, text)','approval_context(self)').replace('self.consent_question(text) or ','')
        cut('        ordinary =','        direct = re.fullmatch','')
        cut('        if not ordinary and not direct:', '        ask = (CART_READY','        if not direct:\n            return False\n')
        cut('        if not ordinary:', ("            if '?' in self.request:" if 'W' in arm else '            if (self.order_cancelled'), '        if direct:\n')
        cut('            if (not re.match','            if any(re.search','')
        cut('            amount = r', '            if any(re.search','')
        at='    def gate_prompt(self, stage: str, steps: list[dict[str, Any]], tools: list[str]) -> str:'
        change(at,block+at)
    return code
