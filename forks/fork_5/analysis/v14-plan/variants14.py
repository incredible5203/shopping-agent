"""Generate disposable interventions on the frozen bytes."""
from core14 import *

SCOPE = r'''    def priced_order(self):
        if (self.cart_uncertain or self.forbidden or self.bound or self.order_paused or self.order_cancelled
                or self.msg_used != len(self.field_questions) or any(t.told for t in self.items)
                or not all(self.field_terms.values()) or self.total_bound is not None):
            return False
        unit = self.brief.get('budget_unit')
        if not isinstance(unit, str) or not re.fullmatch(r'[a-z]{3}|[a-z]{2,3} cents', unit, re.I):
            return False
        label = re.escape(unit)
        buy = r'(?:please )?(?:buy|get|choose|select|order|purchase) '
        rank = (buy + r'(?:the )?cheapest (?:matching |in[- ]stock )?(?:product|item|listing|combination|option)'
                r'(?: that (?:meets|matches) (?:all |my )?requirements)?')
        line = (r'(?:(?:please )?(?:get|buy|choose|select) )?([0-9]{1,6}|one|two|a|an) (?:units?|items?|products?) '
                r'(?:from|in) (?:the )?(?:exact )?(?:store )?(?:category|shelf|aisle|department) "([^"\n]+)"'
                r'(?: (?:with|having) "([^"\n]+)" (?:is )?exactly "([^"\n]+)")?')
        budget = r'(?:(?:my )?(?:total )?budget is|spend at most) ([0-9]{1,10}(?:[.][0-9]{1,4})?) ' + label + r'(?: in total)?'
        procedural = (
            buy + r'(?:the |these )?(?:following|items|products)(?: from (?:the |this )?store)?',
            r'prices?(?: and (?:my )?(?:total )?budget)? (?:are|is) in ' + label,
            r'use (?:the )?(?:exact |named )*fields(?: in (?:the )?(?:listing |product )?details)?',
            r'(?:one (?:listing|item|product) per (?:category|aisle|department|shelf), )?no substitutes(?: or extra items)?',
            r'if no (?:such )?(?:item|product|listing|combination) (?:fits|is available),? decline',
            r'(?:you may )?send at most [0-9]+ messages?', r'finish within [0-9]+ (?:steps|tool calls)')
        items = {t.shelf:t for t in self.items}
        keys = set()
        found = set()
        owner = None
        ranks = limits = approvals = 0
        for part in re.split(r'[.!?](?=\s|$)', self.request):
            part = part.strip()
            if not part:
                continue
            if owner:
                field = re.fullmatch(ASK_FIELD, part, re.I)
                if not field or (owner,field[1]) not in self.field_questions:
                    return False
                keys.add((owner,field[1]))
                owner = None
                continue
            match = re.fullmatch(line, part, re.I)
            if match:
                shelf = match[2]
                n = int(match[1]) if match[1].isdigit() else 2 if match[1].casefold() == 'two' else 1
                if shelf in found or shelf not in items or items[shelf].qty != n:
                    return False
                found.add(shelf)
                if match[3]:
                    key = (shelf,match[3])
                    if self.field_terms.get(key) != match[4].strip().casefold():
                        return False
                    keys.add(key)
                else:
                    owner = shelf
                continue
            if re.fullmatch(rank, part, re.I):
                ranks += 1
                continue
            limit = re.fullmatch(budget, part, re.I)
            if limit:
                if float(limit[1]) != self.budget:
                    return False
                limits += 1
                continue
            if re.fullmatch(CART_READY + '(?:' + CART_APPROVAL + r'|ask me)' + BEFORE_CHARGE, part, re.I):
                approvals += 1
                continue
            if not any(re.fullmatch(pattern, part, re.I) for pattern in procedural):
                return False
        return (not owner and len(items) == len(self.items) and found == items.keys() and keys == self.field_terms.keys()
                and ranks == limits == 1 and approvals <= 1 and bool(approvals) == bool(self.approval_due()))

'''

def variant(arm):
    code=SOURCE.decode()
    if arm=='v13':return code
    assert set(arm)<=set('PSWVLAXDTE')
    def swap(old,new):
        nonlocal code
        assert code.count(old)==1,old
        code=code.replace(old,new)
    def before(old,extra):swap(old,extra+old)
    if 'S' in arm:before('    def reconsider_edit(self, args):',SCOPE)
    if 'P' in arm:
        before('        missing = not wants.keys() <= seen.keys()', '        higher = None\n')
        check="self.priced_order()" if 'S' in arm else "re.search(r'\\bcheapest\\b', self.request, re.I)"
        swap("        elif all(seen[k] == v for k, v in wants.items()):\n            return ''", """        elif all(seen[k] == v for k, v in wants.items()):
            higher = self.listed_price(ident)
            if (higher is None or not math.isfinite(higher) or higher <= 0 or self.unreliable_cart(self.rows[ident])
                    or self.rows[ident].get('currency', self.brief.get('budget_unit')) != self.brief.get('budget_unit')
                    or not """+check+"""):
                return ''""")
        if 'W' not in arm:
            before('            if scope in self.page_notices:',"            if higher is not None:\n                return ''\n")
        before('            options.append((cost, other))',"""            if higher is not None and (cost >= higher or other in self.cart_lines or self.unreliable_cart(row)
                    or any(_words(k) in ('currency','currency code') and v != unit for k,v in row.items())
                    or any(_words(k) in ('price','unit price') and (type(v) not in (int,float) or v != cost)
                           for k,v in row.items())):
                continue
""")
        before("        reason = 'unverified' if missing else 'conflict'", """        if higher is not None:
            return 'No step used. Lower observed price for the named requirements. Verify all terms before choosing. Inspect ' + _dump(tied if len(tied)>1 else choice)
""")
    if 'V' in arm:
        before('        if any(type(item.qty) is not int or item.qty < 1 for item in self.items) or sum(bag.values()) != sum(item.qty for item in self.items):',"""        if self.suggested_edits and any(i in self.rows and self.field_rows.get(i, (None,))[0] in self.suggested_edits for i in bag):
            for i in bag:
                s, fields = self.field_rows.get(i,(None,{}))
                want = {k:v for (scope,k),v in self.field_terms.items() if scope == s}
                if s in self.suggested_edits and want and all(fields.get(k)==v for k,v in want.items()):
                    for other,(scope,values) in self.field_rows.items():
                        if (scope==s and other!=i and all(values.get(k)==v for k,v in want.items())
                                and self.listed_price(other) is not None and self.listed_price(other)<prices[i]):
                            return 'lower matching price available'
""")
    if 'T' in arm:
        swap('        if matched[0].musts:\n            for need in (*matched[0].musts, *matched[0].told):',
             '        if matched[0].musts or matched[0].told:\n            for need in (*matched[0].musts, *matched[0].told):')
    if 'A' in arm or 'L' in arm:
        before('        _, _, total, unit, _ = self.order_view()\n        return bool(offer and unit and total is not None',named('L' in arm))
    assert len(code.encode())<900000
    return code

def named(loose):
    entry=r'''        if not offer and len(self.cart_lines) == len(self.items) == 1:
            ident, qty = next(iter(self.cart_lines.items()))
            row = self.rows.get(ident) or {}
            names = [row[k] for k in ('title','name') if k in row]
            if (qty == self.items[0].qty and names and isinstance(names[0], str) and names[0].strip() == names[0]
                    and all(x == names[0] for x in names) and 2 <= len(names[0]) <= 160
                    and re.search(r'[a-z]', names[0], re.I) and not re.search(r'[?!:;\n\r$£€]|\.(?:\s|$)|'
                        r'\b(?:approve|reply|renewal|subscription|membership|add|plus|including|also|total|fee|'
                        r'shipping|pay|buy|order|unless|instead|confirm|cancel|only|extra|if|or|and)\b', names[0], re.I)):
                detail = re.escape(str(qty)) + r' (?:x )?' + re.escape(names[0])
                end = r'(?:[?](?: (?:please )?reply yes to (?:buy|purchase|confirm)[.]?)?|[.] (?:please )?reply yes to (?:buy|purchase|confirm)[.])'
                leading = request + r': ' + detail + r'(?:, total | for a total of )' + amount
                trailing = request + r' for ' + amount + r'(?: total)?: ' + detail
                offer = re.fullmatch(leading + end, text.strip(), re.I) or re.fullmatch(trailing + end, text.strip(), re.I)
                if offer:
                    text = 'Total ' + offer[1] + ' ' + offer[2]
'''
    if loose:
        entry=entry.replace("re.escape(str(qty)) + r' (?:x )?' + re.escape(names[0])","r'.{1,160}?'")
    return entry
