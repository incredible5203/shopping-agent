"""Scoped spending amendments and checkout allocation, independent of discovery."""


def condition(src):
    marker = 'def _terms(obj, text, trace=None):'
    if 'def _condition(obj,text):' in src:
        return src
    assert src.count(marker) == 1
    return src.replace(marker, r'''def _condition(obj,text):
    text = text.lower()
    parts = re.split(r'\b(?:if|provided(?: that)?|as long as|unless)\b',text)
    if len(parts)!=2 or 'unless' in text:
        return
    m = re.match(r' (?:the )?([\w -]+?) is ([\w -]+)(?=[.,;!]|$)',parts[1])
    if not m or re.search(r'\b(?:and|or|not)\b',m[0]):
        return
    key = obj.category_key()
    matches = []
    for i,q in obj.cart_lines.items():
        row = {**(obj.full.get(i) or {}),**(obj.rows.get(i) or {})}
        if q and (m[1]=='it' or _roots(m[1]) and _roots(m[1]) <= _roots(str(row.get(key) or row.get('title','')))):
            attrs = [_words(v) for k,d in row.items() if _words(k) in ('properties','attributes','specifications','specs') and isinstance(d,dict) for v in d.values()]
            matches.append(_words(m[2]) in attrs if attrs else None)
    if len(matches)==1:
        return matches[0]

''' + marker)


def patch(src):
    src = condition(src)

    def change(before, after, count=1):
        nonlocal src
        assert src.count(before) == count, before
        src = src.replace(before, after)

    def section(start, end, after):
        nonlocal src
        i = src.index(start)
        j = src.index(end, i)
        src = src[:i] + after + src[j:]

    change('        words = {w for w in _roots(re.sub(r"[^a-z0-9 ]"," ",part)) if not w.isdigit()}', '        words = _roots(re.sub(r"[^a-z0-9 ]"," ",part))')
    change("len(words&_roots(' '.join(x.musts+x.told)))", "len(words&_roots(' '.join(t for t in x.musts+x.told if t not in x.dropped)))")
    change('            n = goal(part)', '            n = goal(part[:cap.start(3)]+part[cap.end(3):])')
    change('    for segment in re.split(r\'[;\\n]', r'''    text = re.sub(r"\b(?:do not|don.t|cannot|can.t|never) (?:spend|pay) (?:more than|over|above)\b",'the budget is',text)
    text = re.sub(r'(\d(?: [a-z]+){0,4}),\s*(?=(?:the|for|at most|no more|less than|under|below|spend|keep|my|a)\b)',r'\1; ',text)
    text = re.sub(r'\band (?=(?:the |a |an )?[\w -]{1,60}\b(?:combined|together)\b)','& ',text)
    for segment in re.split(r'[;\n]''')
    change('|owe|pay(?: up to)?|spend(?: up to)?|at most|', '|owe|can afford|pay(?: up to)?|spend(?: up to)?|at most|')
    change('overall|entire order|combined|both together|everything|in all)', 'overall|entire order|everything)')
    change('            elif not n and not each and len(obj.items)>1', r'''            elif re.search(r'\b(?:combined|together|in all)\b',part):
                group = tuple(i for i,g in enumerate(obj.items,1) if any(_roots(s) and _roots(s)<=_roots(part) for s in (g.name,g.shelf or '')))
                if len(group)>1 and ('&' in part or n==-1):
                    n = group if len(group)<len(obj.items) else 0
                elif not n:
                    n = 0
            elif not n and not each and len(obj.items)>1''')
    # A conditional cap is evaluated against the current held product, never
    # stored as an unconditional scalar. Leave price predicates to the cap reader.
    change("    if type(text) is bool:\n        return text\n    text = re.sub(r'(?<=\\d)", r'''    lower = _v22_number(value) and _v22_number(obj.budget) and value<obj.budget
    if type(text) is bool:
        return text and lower
    text = re.sub(r'(?<=\d)''')
    change("    if not figures:\n        return bool(re.search(", "    if not figures:\n        return lower and bool(re.search(")
    change("might|maybe|perhaps|unchanged|no change|not sure|each|per", "might|maybe|perhaps|unchanged|no change|not sure|each|per|if|unless|provided|when|assuming")
    change("not cap[1].startswith(('spend','budget'))", "not cap[1].startswith(('spend','budget','can afford'))")
    change('steps?|calls?|turns?|messages?|kg|g|lbs?', 'steps?|calls?|turns?|messages?|kg|grams?|g|lbs?')
    change('    spans = []\n    changes = dict(_terms(obj,text,spans))', r'''    spans = []
    raw = text.lower().strip()
    if re.search(r"\b(?:(?:do not|don.t|cannot|can.t|never|not to) (?:raise|change|increase|spend|pay|afford|update|set|go)(?! (?:more than|over|above))|unchanged|no change|might|maybe|perhaps)\b",raw):
        obj.direct_limits = {}
        obj.limit_fallback = False
        return {}
    cond = re.search(r'\b(?:if|provided(?: that)?|as long as|unless) [^.,;!?]*? is [a-z -]+(?=,|$|[.!?]$)',raw)
    changes = dict(_terms(obj,raw[:cond.start()]+raw[cond.end():] if cond else text,spans))''')
    change('    obj.limit_fallback = text\n', '''    obj.limit_fallback = False if cond else text
''')
    section("        if not re.search(r'(?i)\\b(?:new|instead|now|change|replace|raise|lower|my budget|spend)", "        obj.__dict__.setdefault('amendments',{}).update(changes)", r'''        pending = obj.__dict__.setdefault('conditional_caps',{})
        active = dict(_terms(obj,obj.request))
        active.update(obj.__dict__.get('amendments',{}))
        if _v22_number(obj.budget):
            active.setdefault((0,obj.brief.get('budget_scope')=='each'),(obj.budget,False))
        for key,(a,b) in changes.items():
            override = any(k==key and r==(a,b) and re.search(r'\b(?:new (?:total )?(?:limit|budget|cap)|instead|change|replace|raise|lower|my (?:total )?budget is|spend|can (?:go up to|afford|pay))\b',part) and not re.search(r'\b(?:if|provided|unless|assuming|when|subject to)\b',part) for part,_,_,k,r in spans)
            if not override and key in active:
                c,d = active[key]
                if a is not None and (c is None or (a,-b) > (c,-d)):
                    changes[key] = c,d
            pending.pop(key,None)
        if cond:
            pending.update({key:(rule,text) for key,rule in changes.items()})
            return {}
''')
    change("sorted(self.__dict__.get('amendments',{}).items())", "sorted(self.__dict__.get('amendments',{}).items(),key=str)")
    change('sorted((limits or {}).items())','sorted((limits or {}).items(),key=str)')
    change('    def price_limit(self):', '    def price_limit(self,owners=None):')
    change('        if not risks:\n            return \'\'\n        only = self.total_only()', '''        for key,(rule,text) in self.__dict__.get('conditional_caps',{}).items():
            applies = _condition(self,text)
            if applies or applies is None and (key not in risks or rule[0] is None or risks[key][0] is not None and (rule[0],-rule[1])<(risks[key][0],-risks[key][1])):
                risks[key] = rule
        if not risks:
            return ''
        only = self.total_only()''')
    change('        owners = self.order_check(True) if any(n>0 for n,_ in risks) else None', '''        if owners is None and any(n for n,_ in risks):
            owners = self.order_check(True)''')
    change("            if n < 0:\n                return 'verify the item budget'", "            if n == -1:\n                return 'verify the item budget'")
    change('                    for i,ns in owners.items():\n                        if n not in ns:', '''                    targets = n if isinstance(n,tuple) else (n,)
                    for i,ns in owners.items():
                        if not set(targets).intersection(ns):''')
    change('                            q = self.items[n-1].qty\n                        lines[i] = q', '''                            q = sum(self.items[j-1].qty for j in ns if j in targets)
                        lines[i] = q''')

    # Share the allocation across the three checkout checks. Keep owner_of untouched.
    change('        limit = self.price_limit()\n', '''        owners = {}
        issues, fixes = self.order_check(owners)
        limit = self.price_limit(owners)
''')
    change('        issues, fixes = self.order_check()\n        out +=', '        out +=')
    section('        cat = self.category_key()\n        for ident in self.cart_ids():\n            if (self.held_units(ident) or 0) <= 0:\n                continue\n            label = str((self.rows.get(ident) or {}).get(cat) or \'\') if cat else \'\'\n            owners = [1] if len(self.items) == 1 else', '        if self.approval_due() and not self.approval_matches', '''        out.extend(self.allocation_faults(owners))
''')
    change('    def order_check(self, allocation=False):', r'''    def allocation_faults(self,owners):
        for i,ns in owners.items():
            facts = _fact_block(self.full.get(i) or self.rows.get(i) or {})
            if facts:
                for n,need in self.needs_now():
                    if n not in ns and len(self.items)>1:
                        continue
                    field = _v16_plain(need)
                    conflict = False
                    if field and field[1].isalpha() and re.search(r'\bmust be (?:made of )?'+re.escape(field[1])+r'(?=[.!?;]|$)',self.request,re.I):
                        values = _v16_exact(facts,field[0])
                        conflict = len(values)==1 and values[0].isalpha() and _words(values[0]) not in ('unknown','unspecified','various','other') and not self.holds_value(values[0],field[1],field[0])
                    if conflict or _shuns_ok(facts,need,True) is False or _c0_broken(facts,need):
                        yield f'{i} does not meet "{need}"'

    def order_check(self, allocation=False):''')
    change('                    discriminators = {k for k, v in fields if len({b for a, b in set().union(*wants.values()) if a == k}) > 1}', '''                    values = set().union(*wants.values())
                    discriminators = {k for k,v in fields if len({b for a,b in values if a==k})>1 and not any(_v16_number(b) for a,b in values if a==k)}''')
    section('                    def supports(n):\n', 'all(same(n, matches[0])', '                    if ')
    change('        if allocation:\n            return owner', '''        open_goals = {n for ns in owner.values() if len(ns)>1 for n in ns}
        if open_goals and all(owner.values()):
            trial = {i:[] if open_goals.intersection(ns) else ns for i,ns in owner.items()}
            left = {i:held[i] for i in held if not trial[i]}
            choices = {n:[i for i in left if n in owner[i] and not any(self.allocation_faults({i:[n]}))] for n in goals if n in open_goals}
            ordered = sorted(choices,key=lambda n:len(choices[n]))
            work = 256
            def assign(k):
                nonlocal work
                if k==len(ordered):
                    return not any(left.values()) and not self.price_limit(trial)
                n = ordered[k]
                q = goals[n].qty
                for i in choices[n]:
                    if work<=0:
                        return False
                    work -= 1
                    if left[i]>=q:
                        left[i] -= q
                        trial[i].append(n)
                        if assign(k+1):
                            return True
                        trial[i].pop()
                        left[i] += q
                return False
            if assign(0):
                owner = trial
            else:
                issues.append((tuple(held),0,'verify the allocation'))
        if allocation is True:
            return owner
        if isinstance(allocation,dict):
            allocation.update(owner)''')
    return src
