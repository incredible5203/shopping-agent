"""Refine proof of price comparability and title boundaries after the first counterexamples."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import variants14 as first
from core14 import *
OFFER=r'''    def comparable_offer(self, ident, qty, wants, unit):
        row = self.rows.get(ident) or {}
        price = self.listed_price(ident)
        if (price is None or not math.isfinite(price) or price < 0 or self.unreliable_cart(row)
                or not self.buyable(ident) or ident in self.gone or ident in self.dropped):
            return False
        for key, value in row.items():
            label = _words(key)
            if label in ('currency','currency code') and value != unit:
                return False
            if label in ('price','unit price') and (type(value) not in (int,float) or value != price):
                return False
            if label in ('available quantity','available units','units available','stock') and (
                    value is not True and (type(value) is not int or value < qty)):
                return False
            if label in ('purchasable','is available','can buy','can purchase') and value is not True:
                return False
            if self.added_charge(label,value) or (value and set(label.split()) &
                    {'fee','fees','postage','shipping','delivery','tax','reservation','deposit','discount','surcharge'}):
                return False
        groups = [v for k,v in row.items() if _words(k) in FIELD_GROUPS and isinstance(v,dict)]
        for prop, wanted in wants.items():
            values = [v for g in groups for k,v in g.items() if isinstance(k,str) and k.casefold() == prop.casefold()]
            if len(values) != 1 or not isinstance(values[0],str) or values[0].strip().casefold() != wanted:
                return False
        return True

'''
def variant(arm):
    code=first.variant(''.join(i for i in arm if i not in 'QIDJENB'))
    def swap(old,new):
        nonlocal code
        assert code.count(old)==1,old
        code=code.replace(old,new)
    def before(old,new):swap(old,new+old)
    if 'Q' in arm:
        before('    def priced_order(self):',OFFER)
        swap('                    or not self.priced_order()):',"""                    or not self.priced_order()
                    or not self.comparable_offer(ident,qty,wants,self.brief.get('budget_unit'))):""")
        start=code.index('            if higher is not None and (cost >= higher')
        end=code.index('            options.append((cost, other))',start)
        swap(code[start:end],"""            if higher is not None and (cost >= higher or other in self.cart_lines
                    or ('currency' in row) != ('currency' in self.rows[ident])
                    or not self.comparable_offer(other,qty,wants,unit)):
                continue
""")
    if 'I' in arm:
        swap('if (self.cart_uncertain or self.forbidden or self.bound or self.order_paused or self.order_cancelled',"""if ((self.cart_uncertain and (self.echo_at != self.cart_at or self.recent_cart is not None))
                or self.forbidden or self.bound or self.order_paused or self.order_cancelled""")
    if 'D' in arm:
        swap('                    owner = shelf\n                continue\n            if re.fullmatch(rank',"""                    owner = shelf if any(s == shelf for s,k in self.field_questions) else None
                continue
            if re.fullmatch(rank""")
    if 'N' in arm:
        before('            if scope in self.page_notices:',"            if higher is not None and self.page_notices:\n                return ''\n")
    if 'B' in arm:
        before('        self.suggested_edits.add(scope)',"        if higher is not None and amount + (higher - best) * qty <= cap:\n            return ''\n")
    if 'E' in arm:
        swap('                    or not self.priced_order()', '                    or self.current_offer_tool() or not self.priced_order()')
    if 'J' in arm:
        swap('if (qty == self.items[0].qty and names and isinstance(names[0], str) and names[0].strip() == names[0]',r'''if (qty == self.items[0].qty and names and isinstance(names[0], str) and names[0].strip() == names[0]
                    and not self.unreliable_cart(row)
                    and not any(i != ident and any(isinstance(v.get(k),str) and v[k].strip().casefold() == names[0].casefold()
                                for k in ('title','name')) for i,v in self.rows.items())
                    and not re.search(r'\b(?:with|free|voucher|gift|insurance|tomorrow|today|later|authorization|'
                                      r'charge|cost|agree|accept|tax|return|discount|cents?|dollars?|pounds?|euros?)\b'
                                      r'|\d\s+[a-z]{3}\b|\b[a-z]{3}\s+\d|[=<>]|\+(?!\s*\d)', names[0], re.I)''')
    assert len(code.encode())<900000
    return code

def run():
    import price14
    tests={'price':['PSQ','PSQI','PSQD','PSQID','PSQIDEAJ','PSQIDB'],'resume':['PSQIDW','PSQIDWN'],'ignore':['PSQID'],'prefix':['PSQIDWN']}
    with patch.object(price14,'variant',variant):return price14.run(tests)

if __name__=='__main__':
    assert __debug__
    write('refined.json.xz',run())
