"""Generate disposable variants from the frozen source. No candidate file is written."""
import textwrap
from control12 import CONTROL

def variant(arm):
    code = CONTROL.decode()
    if arm == 'v11':
        return code
    assert set(arm) <= set('RFGVBEMWNJSKTPHUILX')
    def replace(old, new):
        nonlocal code
        assert code.count(old) == 1, old
        code = code.replace(old, new)
    def before(at, extra):
        replace(at, extra + at)
    # Share the existing full proposal grammar across both duty spellings.
    start = code.index('        if not re.fullmatch(', code.index('    def simple_permission('))
    stop = code.index('            if not self.approval_context()',start)
    generic = code[start:stop].strip()[7:-1]
    assert generic.startswith('re.fullmatch(') and generic.endswith('re.I)')
    if 'R' in arm or 'G' in arm:
        replace('def approval_context(self):', 'def approval_context(self, generic=False):')
        replace('if not re.fullmatch(duty, steps[0][\'step\'].strip(), re.I):',
                "if not re.fullmatch(duty, steps[0]['step'].strip(), re.I) and not (generic and "+generic+"):")
    if 'R' in arm:
        first = code.index('    def simple_permission(')
        last = code.index('    def gate_message(',first)
        body = code[code.index('            if not self.approval_context()',first):
                    code.index('        if not re.search(',first)]
        body = textwrap.indent(textwrap.dedent(body),'        ')
        body = body.replace('if not self.approval_context():','if not self.approval_context(generic=True) or self.consent_question(text):')
        code = code[:first] + '    def simple_permission(self, text):\n' + body + '\n' + code[last:]
    if 'G' in arm:
        replace('if self.approval_context():\n                parts.append(', 'if self.approval_context(generic=True):\n                parts.append(')
    if 'V' in arm or 'W' in arm:
        line = next(s for s in code.splitlines() if 'offer = re.fullmatch(request + price + close' in s)
        indent = line[:len(line)-len(line.lstrip())]
        replace(line, line+'\n'+textwrap.indent(r"""if not offer:
    prefix = r'(?:your|the|this) (?:cart|basket|order) totals? '
    amount = r'([0-9]{1,10}(?:[.][0-9]{1,4})?) ([a-z]+(?: [a-z]+)?)'
    question = r'[.] (?:may|can|shall|should) i (?:place|submit) (?:the|this) order(?: now)?'
    offer = re.fullmatch(prefix + amount + question + close, text.strip(), re.I)""", indent))
    if 'W' in arm:
        at = "offer = re.fullmatch(prefix + amount + question + close, text.strip(), re.I)"
        replace(at, at + "\n" + indent + "    if offer:\n" + indent +
                "        text = 'Total ' + offer[1] + ' ' + offer[2]")
    if 'J' in arm:
        assert 'R' in arm
        replace(r"""r'(?: with "([^"\n]+)" exactly "([^"\n]+)")?')""",
                r"""r'(?: (?:with|having) "([^"\n]+)" exactly "([^"\n]+)")?')""")
        before('        _, _, total, unit, _ = self.order_view()\n        return bool(offer', r"""        if not offer and len(self.cart_lines) == len(self.items) == 1 and self.items[0].qty == 1:
            title = self.rows[next(iter(self.cart_lines))].get('title')
            if isinstance(title, str) and re.fullmatch(r'[a-zA-Z-]+(?: [a-zA-Z-]+){0,5}', title):
                named = r' (?:of|for) (?:1|one) ' + re.escape(title) + r' (?:costing|for a total of) '
                amount = r'([0-9]{1,10}(?:[.][0-9]{1,4})?) ([a-z]+(?: [a-z]+)?)'
                offer = re.fullmatch(request + named + amount + close, text.strip(), re.I)
""")
    if 'H' in arm:
        assert 'J' in arm
        before("                named = r' (?:of|for) (?:1|one) '",r"""                if re.search(r'\b(?:and|or|if|unless|with|plus|subscription|renewal|order|pay|buy)\b', title, re.I):
                    return False
                if re.fullmatch(request + r' (?:of|for) (?:1|one) ' + re.escape(title) + r'[?]', text.strip(), re.I):
                    return True
""")
    if 'F' in arm:
        before("        return self.say_once(text, stage) if text else ''",r"""        if stage == 'order' and self.approval_due() and len(self.duties(stage)) == 1:
            if not self.consent_question(text) or not self.quote_matches(text, False):
                return ''
""")
    if 'S' in arm:
        before("        return self.say_once(text, stage) if text else ''",r"""        if stage == 'order' and self.approval_due() and len(self.duties(stage)) == 1:
            if self.approval_context(generic=True) and not (self.consent_question(text) and self.quote_matches(text, False)):
                return ''
""")
    if 'T' in arm:
        before("        return self.say_once(text, stage) if text else ''",r"""        if (stage == 'order' and self.approval_context(generic=True) and
                re.search(APPROVAL_OF, text, re.I) and re.search(r'\d|\b(?:and|including|plus|subscription|renewal|costing|total)\b', text, re.I)
                and not (self.consent_question(text) and self.quote_matches(text, False))):
            return ''
""")
    if 'L' in arm:
        assert 'T' in arm
        replace('(?:and|including|plus|subscription|renewal|costing|total)', '(?:and|including|plus|subscription|renewal|costing|total|one|two|three|four|five|six|seven|eight|nine|ten)')
    if 'K' in arm:
        before("        return self.say_once(text, stage) if text else ''",r"""        if stage == 'order' and self.approval_due() and len(self.duties(stage)) == 1:
            transaction = r'\b(?:approv\w*|confirm|authori[sz]e|place|submit|buy|purchase|pay)\b'
            if (re.search(transaction, text, re.I) and re.search(APPROVAL_OF, text, re.I)
                    and (re.search(r'\d|\b(?:plus|and|renewal|subscription|including|costing|total|price|amount)\b', text, re.I))
                    and not (self.consent_question(text) and self.quote_matches(text, False))):
                return ''
""")
    if 'B' in arm:
        before('        if not name or name in self.unassigned_end:',r"""        if name == self.roles.get('ask') and self.approval_barred():
            for text in _strings(args):
                if (self.consent_question(text) or (re.search(APPROVAL_OF, text, re.I) and
                        re.search(APPROVAL_ASK + r'|\b(?:authori[sz]e|permission|consent|proceed)\b', text, re.I))):
                    self.dispatch_hold = 'approval contact prohibited'
                    return None
""")
        before('    def forbids_message(self, text: str) -> str:',r"""    def approval_barred(self):
        stop = r"(?:please )?(?:never|do not|don't|must not) (?:ask|contact|message) me "
        subject = r'(?:to (?:approve|confirm|authori[sz]e) (?:my |the |this )?(?:order|purchase|basket|cart)|for (?:my )?(?:approval|permission|consent))'
        return any(re.fullmatch(stop + subject + BEFORE_CHARGE, s.strip(), re.I)
                   for s in re.split(r'[.!?\n]+', self.request))

""")
        before("        if self.silent_order and self.msg_used:",r"""        if self.approval_barred() and (self.approval_due() or any(
                re.fullmatch(CART_READY + CART_APPROVAL + BEFORE_CHARGE, s.strip(), re.I)
                for s in re.split(r'[.!?\n]+', self.request))):
            return 'conflicting approval instructions'
""")
    if 'U' in arm:
        assert 'B' in arm
        replace("return any(re.fullmatch(stop + subject + BEFORE_CHARGE, s.strip(), re.I)",r"""bare = r"(?:please )?(?:never|do not|don't|must not) ask for (?:my )?(?:approval|permission|consent)"
        return any(re.fullmatch('(?:' + stop + subject + '|' + bare + ')' + BEFORE_CHARGE, s.strip(), re.I)""")
    if 'I' in arm:
        before('            final = re.fullmatch(syntax, clauses[-1].strip(), re.I)',r"""            while len(clauses) > 1 and re.fullmatch(r'(?:you may )?send at most [0-9]+ messages?', clauses[-1].strip(), re.I):
                clauses.pop()
""")
    if 'E' in arm:
        before('            if final and final[1].casefold() not in',r"""            if not final:
                final = re.fullmatch(r'([a-z][a-z-]*) ([a-z][a-z-]*), please', clauses[-1].strip(), re.I)
""")
    if 'M' in arm:
        before('                if len(keys) == 1:\n                    target = (owner, keys.pop())',"""                if not keys:
                    keys.add(key)
""")
    if 'N' in arm or 'P' in arm:
        before('                if len(keys) == 1:\n                    target = (owner, keys.pop())',r"""                if not keys and re.match(r'(?:it must use|it has to use|use only|i require) ', clauses[-1].strip(), re.I):
                    keys.add(key)
""")
        before("            if prop in ('brand', 'manufacturer', 'model') and prop in node:",r"""            if not values and len(groups) == 1 and len(self.items) == 1:
                wanted = self.field_terms[(shelf, prop)]
                material = groups[0].get('material description')
                if (wanted and isinstance(material, str) and material.strip().casefold() == wanted + ' ' + prop.casefold()
                        and re.fullmatch(r'(?:it must use|it has to use|use only|i require) ' + re.escape(wanted + ' ' + prop),
                                         re.split(r'[.!?\n]+', self.request.rstrip().rstrip('.!').rstrip())[-1].strip(), re.I)):
                    values.append(wanted)
""")
    if 'P' in arm:
        replace("if not values and len(groups) == 1 and len(self.items) == 1:",
                """if (not values and len(groups) == 1 and len(self.items) == 1
                    and prop not in ('brand', 'manufacturer', 'model')
                    and not any(k.casefold() == prop.casefold() for k in groups[0] if isinstance(k,str))
                    and all(k == 'material description' or (owner, k) in self.field_terms for k in groups[0])
                    and not re.search(r'\"' + re.escape(prop) + r'\"', self.request, re.I)):""")
    if 'X' in arm:
        assert 'E' in arm and 'P' in arm
        replace("if not keys and re.match(r'(?:it must use|it has to use|use only|i require) ', clauses[-1].strip(), re.I):",
                "if not keys:")
    assert len(code.encode()) < 900000
    return code
