"""Positive inventory statements during a rejected checkout. Pure disposable transformations."""
import runpy
from pathlib import Path


def apply(source, arm='S'):
    if arm=='Q':
        return runpy.run_path(str(Path(__file__).resolve().parents[2]/'v3-plan/stock/trial.py'))['scoped'](source)
    assert arm in ('S','weak','R','first')
    def insert(marker, code):
        nonlocal source
        assert source.count(marker)==1
        source=source.replace(marker,marker+code)
    insert('        self.sold_lines: Names = set()\n', '        self.shortages = []\n')
    insert("                data['observation'] = self.unspelled(name, data.get('observation'))\n",
           """                if name==buy and order and not data.get('finished'):
                    self.shortage(self.spoken(data['observation']))
""")
    guard="""        for ids in self.shortages:
            if ids.intersection(self.cart_lines) and not any(self.depleted(i) for i in ids.difference(self.cart_lines)):
                return False
"""
    if arm=='weak':
        guard=guard.replace('ids.intersection(self.cart_lines)','ids.issubset(self.cart_lines)')
    insert('    def basket_ok(self):\n',guard)
    body=r"""
    def depleted(self,i):
        row = self.rows.get(i,{})
        n = row.get(self.stock_key,row.get('stock'))
        return n is False or _count(n)==0 or isinstance(n,str) and re.fullmatch(STOCK_OUT,n.strip(),re.I)

    def shortage(self,text):
        if re.search(r'\b(correct\w*|disregard|mistake|error|actually|restocked|back in stock)\b',text,re.I):
            return
        for line in re.split(r'[.!?]|,\s*but\s+',text,flags=re.I):
            m = re.match(r'(.+?) (is|has|are|have) (?:now |just |both |all )?(?:sold[ -]out|out of stock|run out|gone|unavailable|no longer available)(?: in every \w+| from this \w+| on the \w+)?(?=$|,| and )',line.strip(),re.I)
            if not m:
                continue
            subject = m[1]
            plural = m[2].lower() in ('are','have')
            ids = set(re.split(r', | and ',subject.replace(', and ',' and ')))
            if ids <= self.rows.keys():
                self.shortages.extend({i} for i in ids)
            elif subject.split()[-1] in self.rows and re.fullmatch(r'(?:the |this )?(?:item|product|sku) \S+',subject,re.I):
                self.shortages.append({subject.split()[-1]})
            elif re.fullmatch(r'(?:(?:one|both|all) of )?(?:one|this|that|your|the|both|all) (?:selected |other )?(?:items?|products?|listings?|pick|choice|selection)',subject,re.I) or re.fullmatch(r'(this|the) offer',subject,re.I) and re.match(r" and (cannot|can't) be (bought|ordered|purchased)\b",line.strip()[m.end():],re.I):
                if plural:
                    self.shortages.extend({i} for i in self.cart_lines)
                else:
                    self.shortages.append(set(self.cart_lines))
"""
    if arm!='first':
        body=body.replace(r"restocked|back in stock",r"restocked|back in stock|reserved|ignore|replenished|retry|try again")
        body=body.replace(r"r'[.!?]|,\s*but\s+'",r"r'[.!;]|,\s*but\s+'")
        body=body.replace("            subject = m[1]",r"""            subject = re.sub(r'^(?:(?:stock|inventory) (?:update|notice)|notice):\s*','',m[1],flags=re.I)""")
        body=body.replace(r" on the \w+",r" on the page")
    if arm=='R':
        body=body[:body.index('    def shortage')]+r"""
    def shortage(self,text):
        if re.search(r'\b(?:incorrect|correct\w*|disregard|mistake|error|actually|restocked|back in stock|reserved|ignore|replenished|(?:it|units|order) (?:is|are) (?:now |still )?available)\b',text,re.I):
            return
        for line in re.split(r'[.!;]|,\s*but\s+',text,flags=re.I):
            line = re.sub(r'^(?:(?:stock|inventory) (?:update|notice)|notice):\s*','',line.strip(),flags=re.I)
            m = re.match(r'(.+?) (is|has|are|have) (?:now |just |both |all )?(?:sold[ -]out|out of stock|run out|gone|unavailable|no longer available)(?: in every \w+| from this \w+| on the page)?(?=$|,| and )',line,re.I)
            if not m or re.search(r'\b(if|unless|whether|except|provided)\b',line,re.I):
                continue
            subject = re.sub(r'^(?:the |this )?(?:item|product|sku) (?=\S+$)','',m[1],flags=re.I)
            ids = set(re.split(r', | and ',subject.replace(', and ',' and ')))
            if ids <= self.rows.keys():
                self.shortages.extend({i} for i in ids)
            elif re.fullmatch(r'(?:(?:one|both|all) of )?(?:one|this|that|your|the|both|all) (?:selected |other )?(?:items?|products?|listings?|pick|choice|selection)(?: in your (?:cart|basket))?',subject,re.I) or re.fullmatch(r'(this|the) offer',subject,re.I) and re.match(r" and (cannot|can't) be (bought|ordered|purchased)\b",line[m.end():],re.I):
                if m[2].lower() in ('are','have'):
                    self.shortages.extend({i} for i in self.cart_lines)
                else:
                    self.shortages.append(set(self.cart_lines))
"""
    insert('        return self.basket_ok()\n',body)
    return source


def transform(source):
    return apply(source,'R')

def bounded(source):
    """Treat explicit reservations and withdrawals as counterevidence. Avoid unbound 'other'."""
    out=transform(source)
    for old,new in [('reserved|ignore','reserved|set aside|held for|allocated|earmarked|retracted|ignore'),
                    ('(?:selected |other )?','(?:selected |(?<=one )other )?')]:
        assert out.count(old)==1
        out=out.replace(old,new)
    return out


def directed(source):
    """Match affirmative buyer allocations separately from negated and third-party notices."""
    out=bounded(source)
    for old,new in [
        ('reserved|set aside|held for|allocated|earmarked|retracted','retracted'),
        ('(?:it|units|order) (?:is|are)', '(?:it|units) (?:is|are)'),
        ("        for line in re.split(r'[.!;]|,", r"""        if re.search(r'\b(?:your (?:allocated|reserved) unit|your [^.]*? (?:holds|is reserved)|(?:set aside|held|reserved) for you(?:r|\b))\b',text,re.I) and not re.search(r'\b(?:no|not|expired|revoked)\b',text,re.I):
            return
        for line in re.split(r'[.!;]|,"""),
        ("""                if m[2].lower() in ('are','have'):
                    self.shortages.extend({i} for i in self.cart_lines)
                else:
                    self.shortages.append(set(self.cart_lines))""",
         """                self.shortages.extend([{i} for i in self.cart_lines] if m[2].lower() in ('are','have') else [set(self.cart_lines)])""")]:
        assert out.count(old)==1,old
        out=out.replace(old,new)
    return out


def directive(source):
    """K requires a separate instruction to replace or stop. No free-standing availability veto."""
    out=transform(source)
    start=out.index('    def shortage(self,text):')
    end=out.index('        for line in re.split',start)
    out=out[:start]+r"""    def shortage(self,text):
        if re.search(r'\b(?:if|unless|whether|except|provided|correct\w*|incorrect|mistake|error|actually|ignore|disregard|restocked|replenished|back in stock|reserved|held|allocated|set aside|holds|optional|instead of|no need|not need|don.t need)\b|\?',text,re.I):
            return
        if not re.search(r'\b(?:(?:need|require|choose|pick|select|find) (?:a )?(?:replacement|another|(?:new|different) (?:one|listing|item|product))|(?:please|must) replace|do not retry)\b',text,re.I):
            return
"""+out[end:]
    out=out.replace(r"if not m or re.search(r'\b(if|unless|whether|except|provided)\b',line,re.I):","if not m:")
    out=out.replace('(?:selected |other )?','(?:selected |(?<=one )other )?')
    start=out.index('                if m[2].lower()',start)
    end=out.index('                    self.shortages.append(set(self.cart_lines))',start)
    end=out.index('\n',end)
    return out[:start]+"""                self.shortages.extend([{i} for i in self.cart_lines] if m[2].lower() in ('are','have') else [set(self.cart_lines)])"""+out[end:]
