"""Reconcile current stock for the whole affected set and bind re-quotes by value."""


def patch(src):
    def edit(old,new):
        nonlocal src
        assert src.count(old)==1, old
        src=src.replace(old,new)

    edit("        event['plural'] = bool(re.search(r'\\b(both|multiple|several|some|many|two|three|more|items|lines|listings|products|units)\\b', text, re.I))",
         r"""        plural = re.search(r'\b(?:both|multiple|several|some|many|two|more|items|lines|listings|products|units)\b',text,re.I)
        single = re.search(r'\b(?:an?|one) (?:held )?(?:item|listing|product|line) (?:is|has)\b',text,re.I)
        event['minimum'] = 3 if re.search(r'\bthree\b',text,re.I) else 2 if plural and not single else 1""")
    i = src.index("            doc = next(",src.index("    def fresh_evidence("))
    j = src.index("            if live and isinstance",i)
    source = src[i:j]
    edit(source,'')
    edit("        if view:\n            self.examined.add", ''.join(line[4:] for line in source.splitlines(keepends=True))+"        if view:\n            self.examined.add")
    edit("            if live and isinstance(rows,list)", """            e = self.incidents[-1]
            old = e['prior']
            if live and old and old['rev']>=0:
                live = type(seen.get('quote_revision')) is int and seen['quote_revision']>=old['rev'] and _dump(seen.get('cart_id'))==_dump(old['cart'])
            if live and isinstance(rows,list)""")
    edit("            e = self.incidents[-1]\n            old,q = e['prior'],self.receipt()", "            q = self.receipt()")
    edit("            if not view and self.price_key in row:", """                if not live or not isinstance(seen,dict) or row.get('variant')!=self.rows[ident].get('variant') or any(row.get(k) or seen.get(k) for k in ('cached','partial','stale','echo')):
                    continue
            if not view and self.price_key in row:""")
    edit("""            if self.stock_key and _v18_out_value(row.get(self.stock_key)):
                self.depleted.add(ident)
                for event in self.incidents:
                    if ident in event['stock'] and not event.get('plural'):
                        event['stock'].clear()""","""            value = row.get(self.stock_key)
            if self.stock_key and _v18_out_value(value):
                self.depleted.add(ident)
            for event in self.incidents:
                affected = event['stock']
                if ident not in affected or self.cart_at>event['step']:
                    continue
                count = event['lines'][ident][0]
                if not (type(value) is bool and (not value or count==1) or type(value) is int and (not value or value>=count)):
                    continue
                proof = event.setdefault('inventory',{})
                proof[ident] = bool(value)
                if affected<=proof.keys() and sum(not proof[i] for i in affected)>=event['minimum']:
                    affected.clear()""")
    edit("                e['bound'] = q","                e['bound'] = self.quote_key()")
    edit('    def payable(self):',"""    def quote_key(self):
        return _dump({k:v for k,v in self.receipt().items() if k!='at'})

    def payable(self):""")
    edit("event.get('bound') is self.receipt()", "event.get('bound')==self.quote_key()")
    return src
