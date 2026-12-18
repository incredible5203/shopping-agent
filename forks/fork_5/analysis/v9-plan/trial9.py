"""Disposable interventions against the immutable v8 bytes."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import observe9 as o
BEFORE='HDKRPV'
WIDE=BEFORE+'W'
UNGUARDED='HJKRPVW'
GUARDED=UNGUARDED+'G'
FINAL='HJKR'
ARMS=('','H','D','HD','K','R','KR','HDKR','P','V','PV',BEFORE,'PW','VW','PVW',WIDE,'J','HJ',UNGUARDED,'PG','VG','PVWG',GUARDED,FINAL,'PVWU','X','Y','Z')

def trial(flags):
    code=o.SOURCE.decode()
    def change(a,b):
        nonlocal code
        assert code.count(a)==1,a
        code=code.replace(a,b)
    if 'H' in flags or 'X' in flags:
        change('stack = [(view, True)]','stack = [(view, True, False)]')
        change('            node, root = stack.pop()\n            if isinstance(node, dict):','''            node, root, inherited_issue = stack.pop()
            if isinstance(node, dict):
                inherited_issue = inherited_issue or self.unreliable_cart(node)''')
        change("                        stack.append((value,False))\n                    elif isinstance(value,list):","                        stack.append((value,False,inherited_issue))\n                    elif isinstance(value,list):")
        change('                            stack.append((value,basket))','''                            stack.append((value,basket,inherited_issue))
                            if inherited_issue:
                                envelopes.append({'stale': True})''')
        if 'X' in flags:
            change('                inherited_issue = inherited_issue or self.unreliable_cart(node)','                envelopes.append(node)')
    if 'D' in flags or 'J' in flags:
        change("'out of stock','unavailable','sold out','incomplete','unconfirmed'):","'out of stock','unavailable','sold out','incomplete','unconfirmed','not available','not orderable'):")
        at='            if counts[0] == 0:\n                continue\n            bag[ident] = counts[0]'
        change(at,'''            explicit = [v for k,v in line.items() if k == self.units_key or _words(k) in ('qty','quantity','count','units','pieces','held')]
            if len(explicit) > 1 or (explicit and type(explicit[0]) not in (int,float)):
                issues.append('conflicting line quantities')
            for k, stock in line.items():
                if _words(k) in ('stock','available units','units available','available quantity'):
                    if (stock is False or type(stock) in (float,int) and stock < counts[0]
                            or isinstance(stock,str) and re.search(STOCK_OUT,stock,re.I)):
                        issues.append('insufficient line stock')
'''+at)
        if 'J' in flags:
            start=code.index('            for k, stock in line.items():',code.index('    def read_basket('))
            end=code.index('            if counts[0] == 0:',start)
            change(code[start:end],'')
    if set(flags)&set('KRY'):
        at="        reserved = (isinstance(seen, dict) and seen.get('reserved') is True"
        change(at,'''        gap = self.cart_touched and bool(self.cart_lines) and bool(self.order_view()[-1])
'''+at)
        at='        if (self.cart_uncertain and not removal and len(lines) == 1 and isinstance(seen, dict)'
        block="""        if gap and self.recent_cart is None and not self.cart_uncertain:
            clean = (not removal and len(lines)==1 and self.id_key and self.units_key and isinstance(seen,dict)
                    and (set(seen)=={self.id_key,self.units_key,'ok'} or set(seen)=={self.id_key,self.units_key,'applied'})
                    and seen.get(self.id_key)==lines[0][0] and _words(self.units_key) in ('qty','quantity','count','units')
                    and type(seen.get(self.units_key)) is int and seen[self.units_key]>0
                    and seen[self.units_key]==self.cart_lines.get(lines[0][0]))
            if CONDITION:
                self.cart_uncertain=True
                self.reserved_at=None
"""
        block=block.replace('CONDITION','True' if 'K' in flags or 'Y' in flags else 'clean')
        if 'R' in flags:block+="                if clean:\n                    self.echo_at=self.cart_at\n"
        if 'Y' in flags:
            block=block.replace('if gap and self.recent_cart is None and not self.cart_uncertain:', 'if gap:')
        change(at,block+at)
    if set(flags)&set('PVZ'):
        at='    def reconsider_edit(self, args):'
        helper=r'''    def lower_prices(self, ident, qty):
        if (not self.field_terms or self.bound or self.brief.get('budget_scope') != 'total'
                or not re.search(r'(?:^|[.!?]\s+)(?:please )?(?:buy|choose|get|select) (?:the )?cheapest\b', self.request, re.I)
                or re.search(r'\b(?:prefer|priority|ties|tie|second cheapest|delivery|shipping|instead|excluding|except|avoid|favo[u]?rite)\b',self.request,re.I)):
            return []
        scope, current = self.field_rows.get(ident,(None,{}))
        owners=[item for item in self.items if item.shelf==scope]
        wants={k:v for (s,k),v in self.field_terms.items() if s==scope}
        if (not scope or len(owners)!=1 or owners[0].qty!=qty or owners[0].told or not wants
                or not all(v and current.get(k)==v for k,v in wants.items())):
            return []
        for need in owners[0].musts:
            if not isinstance(need,str):
                return []
            key,sep,value=need.partition(':')
            if not sep or wants.get(key.strip())!=value.strip().casefold():
                return []
        unit=self.brief.get('budget_unit')
        price=self.listed_price(ident)
        if (not unit or price is None or not math.isfinite(price) or price<=0
                or self.rows[ident].get('currency',unit)!=unit or self.more_listings()):
            return []
        offers=[]
        for other,(s,fields) in self.field_rows.items():
            if s!=scope or other==ident or other in self.gone or other in self.dropped or other in self.cart_lines:
                continue
            row=self.rows.get(other) or {}
            stock=row.get(self.stock_key or 'stock')
            if (not all(fields.get(k)==v for k,v in wants.items()) or self.unreliable_cart(row)
                    or row.get('currency',unit)!=unit or not self.buyable(other)
                    or not (stock is True or type(stock) is int and stock>=qty)):
                continue
            cost=self.listed_price(other)
            if cost is not None and math.isfinite(cost) and 0<=cost<price:
                offers.append((cost,other))
        return offers

'''
        if 'G' in flags:
            entry="        scope, current = self.field_rows.get(ident,(None,{}))"
            helper=helper.replace(entry,r'''        remaining = re.sub(ASK_FIELD, ' ', self.request, flags=re.I)
        if re.search(r'\b(?:must|only|shall|should|needs?|wants?|requires?|has to|have to|without|avoid|except|'
                     r'includ(?:e|es|ing)|exclud(?:e|es|ing)|made of|made from|ensure|mandatory|at least|'
                     r'do not|never|instead|prefer(?:red|ence)?)\b', remaining, re.I):
            return []
'''+entry)
        if 'W' in flags:
            helper=helper.replace(" or self.more_listings()","")
        if 'Z' in flags:
            helper=helper.replace("not all(fields.get(k)==v for k,v in wants.items()) or ","").replace(" or self.more_listings()","")
            helper=helper.replace("or owners[0].told","").replace("for need in owners[0].musts:", "for need in ():")
            helper=helper.replace("or not re.search(r'(?:^|[.!?]\\s+)", "or False and not re.search(r'(?:^|[.!?]\\s+)")
        change(at,helper+at)
        if 'P' in flags or 'Z' in flags:
            change("        missing = not wants.keys() <= seen.keys()", "        lower = []\n        missing = not wants.keys() <= seen.keys()")
            change("        elif all(seen[k] == v for k, v in wants.items()):\n            return ''", """        elif all(seen[k] == v for k, v in wants.items()):
            lower = self.lower_prices(ident,qty)
            if not lower:
                return ''""")
            change('        options = []\n        for other, (owner, fields) in self.field_rows.items():',"""        options = lower.copy()
        for other, (owner, fields) in (() if lower else self.field_rows.items()):""")
            at="        reason = 'unverified' if missing else 'conflict'"
            change(at,"""        if lower:
            return 'No step used. Lower observed price for the named requirements. Verify all terms before choosing. Inspect ' + _dump(tied if len(tied)>1 else choice)
"""+at)
        if 'V' in flags:
            at="        if any(type(item.qty) is not int or item.qty < 1 for item in self.items) or sum(bag.values()) != sum(item.qty for item in self.items):"
            change(at,"""        if any(self.lower_prices(i,qty) for i,qty in bag.items()):
            return 'lower matching price available'
"""+at)
    if 'U' in flags:
        change('or owners[0].told or not wants','or owners[0].told')
        change('if (not wants or not all(wants.values())','if (not all(wants.values())')
    return code
