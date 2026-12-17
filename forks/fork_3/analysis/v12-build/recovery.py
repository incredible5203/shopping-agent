"""Reconcile stock evidence with the subject of the warning and the active cart."""
def patch(src):
    def edit(old, new):
        nonlocal src
        assert src.count(old) == 1, old
        src = src.replace(old,new)

    edit("        plural = re.search(r'\\b(?:both|multiple|several|some|many|two|more|items|lines|listings|products|units)\\b',text,re.I)",
         r"""        subject = re.sub(r'\bone of (?:the |your )?(?:(?:two|three|\d+) )?(?:held |cart )?(items|lines|products|listings)\b(?= (?:is|has|was|sold|ran)\b)',lambda m:'one '+m[1][:-1],text,flags=re.I)
        plural = re.search(r'\b(?:both|multiple|several|some|many|two|more|items|lines|listings|products|units)\b',subject,re.I)""")
    edit("        event['minimum'] = 3 if re.search(r'\\bthree\\b',text,re.I) else 2 if plural and not single else 1",
         r"""        event['minimum'] = 3 if re.search(r'\b(?:three|3)\b',subject,re.I) else 2 if re.search(r'\b(?:both|two|2|multiple|several)\b',subject,re.I) or plural and not single else 1""")
    start = src.index("        doc = next(", src.index("    def fresh_evidence("))
    end = src.index("        if view:\n",start)
    edit(src[start:end],r"""        desc = next((str(t['function'].get('description') or '') for t in self.tools if t['function']['name']==name),'')
        clauses = [_words(s) for s in re.split(r'[.;\n]',desc)]
        doc = ' '.join(s for s in clauses if not re.fullmatch(r'no (?:order|purchase) is (?:made|placed)(?: by this (?:read|call))?',s))
        live = not re.search(r'\b(?:not|no|never|without|echo|cached?|prior|previous|old|stale|delayed|histor\w*)\b',doc)
""")
    edit("            if live and isinstance(rows,list) and len(rows)==len(self.cart_lines) and set(seen)<={'lines','total','currency','quote_revision','cart_id'}:",
         r"""            display = {k for k,v in seen.items() if isinstance(v,str) and not re.search(r'\b(?:stock|available|availability|cached?|stale|echo|partial|revision|id|binding|quantity|price|total)\b',_words(k)) and any(_words(k)+suffix in clauses for suffix in (' is display information',' is for display only'))}
            if live and isinstance(rows,list) and len(rows)==len(self.cart_lines) and set(seen)-display<={'lines','total','currency','quote_revision','cart_id','binding'} and seen.get('binding',True) is True:""")
    edit("                proof = event.setdefault('inventory',{})", """                revision = _dump([seen.get('cart_id'),seen.get('quote_revision'),self.cart_at,self.cart_mark()])
                if event.get('stock_revision')!=revision:
                    event.update(inventory={},stock_revision=revision)
                proof = event['inventory']""")
    return src
