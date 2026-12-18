"""Generate disposable programs in memory. All edits start from the frozen source."""
from core13 import *
def variant(arm):
    code=SOURCE.decode()
    if arm=='v12':return code
    assert set(arm)<=set('UCAFGWPNRSTXLDBKMJVHZ')
    def replace(old,new):
        nonlocal code
        assert code.count(old)==1,old
        code=code.replace(old,new)
    def before(old,new):replace(old,new+old)
    if 'K' in arm:
        replace("        if re.fullmatch('[A-Z]{3}',unit.upper()):\n            units.add(unit.upper())",
                "        if re.fullmatch('[A-Z]{3}',unit.upper()) or (units and re.fullmatch('[A-Z]{2,3} CENTS',unit.upper())):\n            units.add(unit.upper())")
    if 'V' in arm:
        replace("        if re.fullmatch('[A-Z]{3}',unit.upper()):\n            units.add(unit.upper())",
                "        if (unit and units) or re.fullmatch('[A-Z]{3}',unit.upper()):\n            units.add(unit.upper())")
    if 'Z' in arm:
        before('        currencies = set(re.findall(', '        question = question.rstrip()\n')
    if 'U' in arm:
        replace("if codes and (len(codes)>1 or (re.fullmatch('[A-Z]{3}',unit) and codes != {unit})):",
                "if codes and codes != {unit}:")
    if 'H' in arm:
        replace("if codes and codes != {unit}:", "if codes and (len(codes)>1 or (unit and codes != {unit})):")
    if 'C' in arm:
        before('        stock = obs.get(self.stock_key or \'stock\')\n        amount = obs.get(self.price_key or \'price\')',"""        def agrees(value):
            return isinstance(value, str) and value.isascii() and value.strip().upper() == unit
""")
        replace("or (unit and obs.get('currency') != unit)):","or (unit and not agrees(obs.get('currency')))):")
        replace("if label in ('currency','currency code') and value != unit:","if label in ('currency','currency code') and not agrees(value):")
    if 'D' in arm:
        replace(' at | totali[sz]ing )', ' at | totali[sz]ing | totall?ing )')
    if 'A' in arm:
        before('        _, _, total, unit, _ = self.order_view()\n        return bool(offer and unit and total is not None',r"""        if not offer:
            lead = r'(?:your|the|this) ' + target + r' (?:totals?|is ready with a total of) '
            decision = r'[.] (?:do you )?approve (?:this|the) ' + target
            purpose = r'(?: for purchase| to buy| to place the order)?'
            answer = r'[?](?: (?:please )?reply yes to (?:buy|purchase|confirm|proceed|place the order)[.]?)?'
            offer = re.fullmatch(lead + amount + decision + purpose + answer, text.strip(), re.I)
            if not offer:
                offer = re.fullmatch(request + price + purpose + answer, text.strip(), re.I)
            if offer:
                text = 'Total ' + offer[1] + ' ' + offer[2]
""")
    if 'F' in arm:
        before("        if stage == 'order' and self.simple_permission(text):", """        if stage == 'order' and self.approval_context(generic=True) and self.quote_matches(text, True):
            text = 'Do you approve this basket?'
""")
    if 'G' in arm:
        replace('            if self.approval_context():\n', '            if self.approval_context(generic=True):\n')
    if 'N' in arm:
        before('        fields = {}\n        for shelf, prop in self.field_terms:',r"""        if clauses:
            excluded = re.fullmatch(r'it must not use ([a-z][a-z-]*) ([a-z][a-z-]*)', clauses[-1].strip(), re.I)
            if excluded:
                observed = [v for g in groups for k, v in g.items()
                            if isinstance(k, str) and k.casefold() == excluded[2].casefold()]
                if (len(observed) != 1 or not isinstance(observed[0], str)
                        or not re.fullmatch(r'[a-z]+', observed[0].strip(), re.I)
                        or observed[0].strip().casefold() == excluded[1].casefold()):
                    ambiguous = True
""")
    if 'M' in arm:
        before('                if (len(observed) != 1 or not isinstance(observed[0], str)',"""                for g in groups:
                    for k, v in g.items():
                        if isinstance(k, str) and k.casefold() == excluded[2].casefold():
                            continue
                        label = _words(k)
                        if (excluded[2].casefold() in label.split()
                                or excluded[1].casefold() in _words(str(v)).split()):
                            ambiguous = True
""")
    if set(arm)&set('PWL'):
        anchor="        mandatory = r'(?:it must use|it has to use|use only|i require) '"
        extra=r"""
        def material(clause, key):
            return (key in {'thread','fabric','wire','cord','lining','yarn','paper','leather','cover','binding','cloth','fibre','fiber'}
                    and (clause.casefold().endswith(', please') or re.match(r'(?:i need|choose|please select) ', clause, re.I)))"""
        if 'L' in arm:
            extra=r"""
        def material(clause, key):
            return (key in {'thread','fabric','wire','cord','lining','yarn','paper','cover','binding','cloth','fibre','fiber'}
                    and re.fullmatch(r'(?:(?:i need|choose|please select) )?(?:cotton|wool|linen|leather|nylon|silk|hemp|'
                                     r'copper|steel|brass|polyester|bamboo|recycled) ' + re.escape(key)
                                     + r'(?:, please)?', clause, re.I))"""
        if 'W' in arm:extra="""
        def material(clause, key):
            return True"""
        replace(anchor,anchor+extra)
        replace('if not keys and re.match(mandatory, last, re.I):','if not keys and (re.match(mandatory, last, re.I) or material(last, key)):')
        old="and re.fullmatch(mandatory + re.escape(wanted + ' ' + prop), clauses[-1].strip(), re.I)):"
        replace(old,"""and (re.fullmatch(mandatory + re.escape(wanted + ' ' + prop), clauses[-1].strip(), re.I)
                             or (material(clauses[-1].strip(), prop.casefold()) and
                                 re.fullmatch(r'(?:(?:i need|choose|please select) )?' + re.escape(wanted + ' ' + prop)
                                              + r'(?:, please)?', clauses[-1].strip(), re.I)))):""")
        # A local variable called material already holds the observed field.
        code=code.replace('def material(clause, key):','def material_request(clause, key):').replace('or material(last, key)','or material_request(last, key)').replace('or (material(clauses','or (material_request(clauses')
    if 'J' in arm:
        replace('if not keys and (re.match(mandatory, last, re.I) or material_request(last, key)):',
                'if not keys and re.match(mandatory, last, re.I):')
        before('                if len(keys) == 1 and not self.cart_touched and not self.receipts and not self.gate_ok:',r"""                if not keys and material_request(last, key):
                    desc = groups[0].get('material description')
                    ambiguous = (len(groups) != 1 or not isinstance(desc, str)
                                 or desc.strip().casefold() != final[1].casefold() + ' ' + key
                                 or any(k != 'material description' and (owner, k) not in self.field_terms for k in groups[0])
                                 or bool(re.search('"' + re.escape(key) + '"', self.request, re.I)))
""")
    if 'T' in arm:
        replace('        if matched[0].musts:\n            for need in (*matched[0].musts, *matched[0].told):',
                '        if matched[0].musts or matched[0].told:\n            for need in (*matched[0].musts, *matched[0].told):')
    if 'X' in arm:
        replace('        if matched[0].musts:\n            for need in (*matched[0].musts, *matched[0].told):',
                '        if matched[0].told:\n            for need in matched[0].told:')
    if set(arm)&set('SRB'):
        old="""                if not sep or not value.strip() or wants.get(name.strip()) != value.strip().casefold():
                    return ''
        missing = not wants.keys() <= seen.keys()"""
        head=r"""                if not sep or not value.strip():
                    return ''
                prop, val = name.strip(), value.strip().casefold()
                if wants.get(prop) == val:
                    continue
                if (len(self.items) != 1 or self.cart_touched or self.msg_used or matched[0].told
                        or self.field_questions or self.cart_lines or len(matched[0].musts) != 2
                        or not re.fullmatch(r'[a-z][a-z-]*', val) or not re.fullmatch(r'[a-z][a-z-]*', prop)
                        or sum(t.partition(':')[0].strip() == prop for t in matched[0].musts) != 1):
                    return ''
                clauses = [s.strip() for s in re.split(r'[.!?\n]+', self.request) if s.strip()]
                if not clauses or any(re.search(r'\b' + re.escape(prop) + r'\b', s, re.I) for s in clauses[:-1]):
                    return ''
                last = clauses[-1].casefold()
"""
        if 'R' in arm:
            head+=r"""                if (wants.get(prop) and re.fullmatch(r'(?:it must use|it has to use|use only|i require) '
                                                      + re.escape(wants[prop] + ' ' + prop), last)):
                    continue
"""
        if 'B' in arm:
            head+=r"""                if prop not in wants and last == 'it must not use ' + val + ' ' + prop:
                    continue
"""
        if 'S' in arm:
            head+=r"""                pair = re.escape(val + ' ' + prop)
                if prop not in wants and (re.fullmatch(r'i prefer ' + pair + r' if available', last)
                        or re.fullmatch(r'the packaging must use ' + pair, last)
                        or re.fullmatch(r'it must not use ' + pair, last)):
                    continue
"""
        if 'B' in arm:
            head=head.replace(' or len(matched[0].musts) != 2','')
        replace(old,head+"""                return ''
        missing = not wants.keys() <= seen.keys()""")
    assert len(code.encode())<900000
    return code

if __name__=='__main__':
    for arm in sys.argv[1:]:
        data=variant(arm).encode()
        print(arm,len(data),sha(data)[:9])
        compile(data,'<test>','exec')

PREFINAL='UCADLNRB'
INTERMEDIATE='UKCADLNMRB'
STRICT='UVCADLJNMRB'
UNTRIMMED='UHVCADLJNMRB'
FINAL='UHZVCADLJNMRB'
