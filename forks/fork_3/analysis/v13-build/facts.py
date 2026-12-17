"""Isolated v13 B. Match a product's own evidence and bind approval to current terms."""


ATTRIBUTE = r'''def _attribute(value):
    for name,words in (
        ('color','black white gray grey silver gold brown beige tan cream ivory orange yellow green blue navy teal red pink purple violet turquoise charcoal maroon coral bronze copper burgundy indigo clear transparent'),
        ('finish','glazed unglazed polished matte matt shiny glossy satin brushed lacquered'),
        ('material','cotton wool linen silk glass ceramic metal plastic wood steel stoneware leather polyester bamboo aluminum aluminium'),
        ('size','small medium large'),
        ('pattern','floral striped checked plaid geometric plain paisley abstract'),
        ('texture','smooth rough ribbed textured woven'),
        ('condition','new used refurbished'),
        ('shape','square round oval circular rectangular triangular')):
        if value in words.split():
            return name

'''


def apply(src: str) -> str:
    def edit(old, new):
        nonlocal src
        assert src.count(old) == 1, old
        src = src.replace(old,new)

    def span(start, end, new):
        i = src.index(start)
        edit(src[i:src.index(end,i)],new)

    span('def _condition(obj,text):', 'def _terms(obj, text, trace=None):', ATTRIBUTE + r'''def _spelling(value):
    value = _words(value)
    return {'grey':'gray','aluminium':'aluminum','matt':'matte'}.get(value,value)

def _product_fact(obj,i,attr):
    values = set()
    for data in (obj.full,obj.rows):
        row = data.get(i) or {}
        blocks = [v for k,v in row.items() if isinstance(v,dict) and _words(k) in ('properties','attributes','specifications','specs','selected variant')]
        for block in [row]+blocks:
            for k,v in block.items():
                if _spelled(k)==_spelled(attr):
                    if not isinstance(v,str) or not re.fullmatch('[a-zA-Z -]+',v):
                        return
                    values.add(_spelling(v))
    if len(values)==1:
        value = values.pop()
        if value not in ('','unknown','unspecified','not specified','various','other','none'):
            return value

def _condition(obj,text):
    parts = re.split(r'\b(?:if|provided(?: that)?|as long as|unless)\b',text.lower())
    if len(parts)!=2 or 'unless' in text.lower():
        return
    m = re.match(r' (?:the )?([\w -]+?) is ([a-z -]+)(?=[.,;!]|$)',parts[1])
    if not m or re.search(r'\b(?:and|not|nor)\b',m[0]) or ' or ' in m[1]:
        return
    values = [_spelling(v) for v in m[2].split(' or ')]
    attrs = {_attribute(v) for v in values}
    subject = m[1].replace('colour','color')
    named = re.fullmatch(r'([a-z]+) of (?:the )?([\w -]+)',subject)
    if named and len(values)==1:
        attr,subject = named.groups()
    elif len(values)<=2 and len(attrs)==1 and None not in attrs:
        attr = attrs.pop()
        subject = re.sub(' '+attr+'$', '',subject)
    else:
        return
    key = obj.category_key()
    matches = []
    for i,q in obj.cart_lines.items():
        row = obj.rows.get(i) or obj.full.get(i) or {}
        if q and (subject=='it' or _roots(subject) and _roots(subject) <= _roots(str(row.get(key) or row.get('title','')))):
            matches.append(i)
    if len(matches)==1:
        got = _product_fact(obj,matches[0],attr)
        if got in values:
            return True
        if _attribute(got)==attr and all(_attribute(v)==attr for v in values):
            return False

''')

    # Keep a canonical signature for both the original and the revised proposal.
    # Only a cap revision supplied by this particular reply can change in place.
    span("        return json.dumps([self.roles.get('buy'),action,len(self.incidents)", '    def veto(self):', '''        purchase = [self.roles.get('buy'),action,len(self.incidents),float(total) if total is not None else None,float(self.fees()),self.bill_terms(lines),self.receipt().get('cart'),self.receipt().get('parts',{}),sorted((i,n,self.price_of(i),self.selection(i)) for i,n in lines.items()),sorted(self.needs_now())]
        limits = [self.budget,self.brief.get('budget_scope'),self.brief.get('budget_unit'),self.cost_changes()]
        return json.dumps(dict(purchase=purchase,limits=limits),sort_keys=True)

''')
    span('    def selection(self,i):','    def stated_items(self,text):',r'''    def selection(self,i):
        return [{k:v for k,v in (data.get(i) or {}).items() if re.search(r'variant|colou?r|size|style|model|option|properties|attributes|specs|specifications|finish|material|shape|texture|condition|pattern',k,re.I)} for data in (self.full,self.rows)]

''')
    edit('            seen.add(targets[0])',r'''            seen.add(targets[0])
            owned = _singular_words(targets[0].name)
            required = [w for w in words-owned if _attribute(w)]
            if required:
                key = self.category_key()
                def matches(i):
                    row = self.rows.get(i) or self.full.get(i) or {}
                    return owned <= _singular_words(str(row.get(key) or row.get('title',''))) and all(_product_fact(self,i,_attribute(w))==_spelling(w) for w in required)
                if not any(matches(i) for i in self.cart_ids()):
                    return False''')
    edit('                    def proven(c):',r'''                    alternatives = []
                    def proven(c):''')
    edit(r'''                        return _condition(self,'if '+c)
                    if not self.stated_items(answer) or any(not proven(p) for c in conditions for p in re.split(r'\s+and\s+',c)):''',r'''                        ok = _condition(self,'if '+c)
                        if ok and ' or ' in c.partition(',')[0]:
                            alternatives.append(c)
                        return ok
                    verified = all(proven(p) for c in conditions for p in re.split(r'\s+and\s+',c))
                    declaration = answer
                    for part in alternatives:
                        declaration = declaration.replace(part,part.replace(' or ',' / ',1),1)
                    if not verified or not self.stated_items(declaration):''')
    edit("if self.__dict__.get('direct_limits') and not self.price_limit() and json.loads(before)[:-4]==json.loads(self.terms(action))[:-4]:",
         "if limits and self.limit_turns[-1][:2]==(self.step,batch[-1][-1]) and not self.price_limit() and json.loads(before)['purchase']==json.loads(self.terms(action))['purchase']:")

    span('            facts = _fact_block(self.full.get(i) or self.rows.get(i) or {})\n            if facts:\n                for n,need in self.needs_now():', '    def order_check(self, allocation=False):', r'''            facts = _fact_block(self.full.get(i) or self.rows.get(i) or {})
            for n,need in self.needs_now():
                if n not in ns and len(self.items)>1:
                    continue
                field = _v16_plain(need)
                conflict = False
                if field and field[1].isalpha():
                    attr,want = field[0],_words(field[1])
                    name = re.escape(_words(self.items[n-1].name))
                    cue = r'\b(?:'+name+r's?|both|all) ' if len(self.items)>1 else r'\b'
                    required = re.search(cue+r'must be (?:made of )?'+re.escape(want)+r'(?=[.!?;]|$)',self.request,re.I)
                    if _attribute(want) and _spelled(_attribute(want))==_spelled(attr):
                        got = _product_fact(self,i,attr)
                        direct = re.search(r'\b'+re.escape(want)+' '+name+r's?\b',self.request,re.I)
                        conflict = (direct or required) and _attribute(got)==_attribute(want) and got!=_spelling(want)
                    elif facts and required:
                        values = _v16_exact(facts,attr)
                        conflict = len(values)==1 and values[0].isalpha() and _words(values[0]) not in ('unknown','unspecified','various','other') and not self.holds_value(values[0],want,attr)
                if conflict or facts and (_shuns_ok(facts,need,True) is False or _c0_broken(facts,need)):
                    yield f'{i} does not meet "{need}"'

''')
    return src
