"""One more independent boundary for unresolved lower offers and commercial text."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from settle14 import *
import settle14 as prior
import margins14
CHOSEN=CANDIDATE+'K'
def closed(arm):
    code=guarded(arm.replace('K',''))
    if 'K' in arm:
        def swap(old,new):
            nonlocal code
            assert code.count(old)==1,old
            code=code.replace(old,new)
        swap("'price','currency','discount','deposit','availability','reservation'}",
             "'price','currency','discount','deposit','availability','reservation',\n                                                 'available','quantity','purchasable','remaining','amount','payable'}")
        swap(r"\b[a-z]{3}\d+\b|\d+[a-z]{3}\b",r"\b[a-z]{3}\s*\d+\b|\d+\s*[a-z]{3}\b")
        swap('except|refill|renewal|subscription|membership|postage)', 'except|refill|renewal|subscription|membership|postage|insurance|extra|plus|payable)')
        swap("""        best, choice = options[0]
        tied = [i for cost, i in options if cost == best]""","""        best, choice = options[0]
        if higher is not None:
            checked = {i for cost,i in options}
            for other, (owner, fields) in self.field_rows.items():
                if owner != scope or other == ident or other in checked:
                    continue
                if any(k in fields and fields[k] != v for k,v in wants.items()):
                    continue
                row = self.rows.get(other) or {}
                stock = row.get(self.stock_key or 'stock')
                if stock is False or type(stock) is int and stock == 0:
                    continue
                price = self.listed_price(other)
                if price is None or not math.isfinite(price) or price <= best:
                    return ''
        tied = [i for cost, i in options if cost == best]""")
    assert len(code.encode())<900000
    return code

def execute(key):
    with patch.object(prior,'guarded',closed),patch.object(prior,'CANDIDATE',CHOSEN):
        if key=='probes':
            data=prior.probes()
            with patch.object(margins14,'guarded',closed),patch.object(margins14,'CANDIDATE',CHOSEN):
                data['boundaries']=margins14.ranks()
            return data
        if key=='comparison':return prior.comparisons()
        if key=='stress':return prior.stress()
        if key=='margins':
            with patch.object(price14,'variant',closed):
                return price14.run({'price':[x+'K' for x in margins14.ARMS]},workers=3)
    raise ValueError(key)
if __name__=='__main__':
    assert __debug__
    pin()
    key=sys.argv[1]
    write('closed-'+key+'.json.xz',execute(key))
