"""Resolve charge and quantity evidence in the checkout reader only."""


def patch(src: str) -> str:
    a = src.index("    def read_quote(self,seen,view,q):")
    b = src.index("    def price_limit(self):", a)
    body = src[a:b]

    def edit(old, new):
        nonlocal body
        assert body.count(old) == 1, old
        body = body.replace(old, new)

    # Scope exclusions to a documented display role or a satisfied condition.
    edit("        ignore = ", "        fields = {_words(k):v for k,v in seen.items()}\n        uncertain = False\n        ignore = ")
    edit("            text = _words(clause)", r"""            text = _words(clause)
            duty = re.fullmatch(r'(?:the )?(.+) (?:is|are) (?:a )?(?:required|mandatory)(?: additional)? (?:charge|fee)s?',text)
            if duty and duty[1] not in fields:
                uncertain = True""")
    edit("warehouse software|already included", "warehouse software|(?:collection|pickup) (?:sites|locations) only|already included")
    edit("                head = ", r"""                if re.search(r'\b(?:if|when|for)\b',text) and 'already included' in text:
                    test = re.search(r'\b(?:if|when) (.+?) is (true|false)$',text)
                    if not test or type(fields.get(test[1])) is not bool:
                        uncertain = True
                        continue
                    if fields[test[1]] != (test[2]=='true'):
                        uncertain |= re.sub('^the ','',re.split(r'\b(?:is|are)\b',text)[0].strip()) not in fields
                        continue
                head = """)
    edit("is|are|records|list|lists", "is|are|records|list|lists|describes?")
    edit("fees?|tax|charges?", "fees?|tax(?:es)?|levy|charges?")
    edit("handling)(?: cost)?$", "handling)(?: cost| amount)?$")
    edit("        item = ", r"""        total += r'|^(?:amount to collect|pay now)$'
        item = """)
    # Inspect negative evidence even when a quantity acknowledgement has no amounts.
    start = body.index("        if len(tables)<2")
    end = body.index("            if not self.invoice", start)
    old = body[start:end]
    edit(old, r"""        units = ('currency','denomination','price unit','currency code')
        def invalid(k,v):
            if k in ('complete','is complete','binding'):
                return v is not True
            return k in ('stale','echo','partial','cached','has more','is partial','next page','next cursor') and v
        bad = uncertain or any(invalid(_words(k),v) for r in [seen]+rows if isinstance(r,dict) for k,v in r.items())
        fixed = view and not self.incidents and re.search(r'\b(?:listed |unit )?prices?(?:(?: (?:is|are))? in ((?:us )?\w+)(?: and)?)? (?:is|are) (?:fixed|guaranteed) (?:through|at) (?:the first )?checkout\b',doc)
        variable = re.search(r'\bprices? (?:may|can|will) (?:vary|change)\b',doc)
        amounts = any(k in nested or re.search(extra+'|'+total,k) for k in top)
        labelled = any(k in units+('stale','binding') and (rows or not self.receipt() or k in units and _words(v)!=_words(self.brief.get('budget_unit'))) for k,v in top.items())
        marked = any(isinstance(r,dict) and any(k==self.price_key or _words(k) in units or re.search(RECEIPT_PRICE,_words(k)) or re.fullmatch(item+'|'+extension,_words(k)) for k in r) for r in rows)
        if not (bad or any(isinstance(v,list) for v in top.values()) and (fixed or variable) or amounts or labelled or marked or len(tables)>1):
""")
    edit("('quote revision','rev'),('cart id','cart')", "('quote revision','rev'),('revision','rev'),('cart id','cart')")
    start = body.index("        if any(top.get(k)")
    end = body.index(" or re.search(", start)
    edit(body[start:end], "        if bad")
    edit("if k in ('currency','denomination','price unit','currency code'):", "if k in units:")

    edit(" (?:fee|cost|charge)$", " (?:fee|cost|charge|amount)$")
    # A binding total cannot be split. A fixed price needs an exact, current cart.
    edit("        if bill and lines.keys()", """        if not bill and rows and fixed and not variable and lines==self.cart_lines and not self.__dict__.get('cart_pending'):
            if not unit or fixed[1] and fixed[1]!=_words(unit) and {fixed[1],_words(unit)}!={'usd','us dollars'}:
                return
            if self.invoice and (not self.receipt() or self.invoice['parts'].keys()-parts.keys()-rates.keys()):
                return
            for i,n in lines.items():
                row = self.rows[i]
                p = row.get(self.price_key)
                if not _v22_number(p) or not 0<=p<2**53/scale or round(p*scale)/scale!=p:
                    return
                if any(_words(k) in units and _words(v)!=_words(unit) for k,v in row.items()):
                    return
                bill[i] = round(p*scale),n
        if bill and lines.keys()""")
    return src[:a] + body + src[b:]
