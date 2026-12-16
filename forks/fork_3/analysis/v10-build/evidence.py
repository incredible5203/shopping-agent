"""Use only the current cart's identified stock and a strictly newer binding quote."""


def patch(src: str) -> str:
    def edit(a, b):
        nonlocal src
        assert src.count(a) == 1, a
        src = src.replace(a, b)

    edit("        self.incidents.append(event)", """        event['prior'] = self.receipt()
        self.incidents.append(event)""")
    edit("            records = [(r.get('item_id'), r) for r in rows if isinstance(r, dict)]",
         r"""            if not isinstance(seen,dict):
                return
            records = []
            doc = next((_words(t['function'].get('description')) for t in self.tools if t['function']['name']==name),'')
            live = not re.search(r'\b(?:not|no|never|without|echo|cached?|prior|previous|old|stale|delayed|histor\w*)\b',doc)
            if live and isinstance(rows,list) and len(rows)==len(self.cart_lines) and set(seen)<={'lines','total','currency','quote_revision','cart_id'}:
                k,t = ('item_id' if all(isinstance(r,dict) and 'item_id' in r for r in rows) else self.id_key),self.stock_key
                stock = [(r[k],r) for r in rows if isinstance(r,dict) and set(r)<={k,t,'quantity','variant',self.price_key} and isinstance(r.get(k),str) and r[k] in self.rows and type(r.get('quantity')) is int and r.get('variant')==self.rows[r[k]].get('variant') and (type(r.get(t)) is bool and r['quantity']==1 or type(r.get(t)) is int and (not r[t] or r[t]>=r['quantity']))]
                if (k=='item_id' or 'current stock' in doc) and {i:r['quantity'] for i,r in stock}==self.cart_lines:
                    records = stock
            e = self.incidents[-1]
            old,q = e['prior'],self.receipt()
            if live and 'binds checkout' in doc and old and q and q['at']==self.step and seen.get('binding') is True and type(q['cart']) in (str,int) and type(q['cart']) is type(old['cart']) and q['cart'] and q['cart']==old['cart'] and 0<=old['rev']<q['rev'] and q['lines']==old['lines'] and q['terms']==old['terms']:
                e['bound'] = q""")
    edit("event.get('moved') and self.payable()",
         "(event.get('moved') or event.get('bound') is self.receipt()) and self.payable()")
    return src
