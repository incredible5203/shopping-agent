"""Read stated spending constraints independently from checkout and revisions."""
def patch(src):
    code = r'''def _terms(obj, text):
    def goal(part):
        words = {w for w in _roots(re.sub(r"[^a-z0-9 ]"," ",part)) if not w.isdigit()}
        scores = [max((2 if _roots(w) <= words else 1) if words & _roots(w) else 0 for w in (x.name,x.shelf or '')) for x in obj.items]
        if scores and max(scores):
            return scores.index(max(scores))+1 if scores.count(max(scores)) == 1 else -1
    text = re.sub(r'(?i)\bzero(?=\s+(?:us )?(?:cents?|dollars?|usd)\b)','0',text)
    text = re.sub(r'(?<=\d),(?=\d{3}\b)','',text.lower())
    text = re.sub(r'\band\s+(?=\d+(?:\.\d+)?\s*(?:us )?(?:cents?|dollars?|usd)\b)','; at most ',text)
    for segment in re.split(r'[;\n]|\balso\b,?',text):
        ref = goal(segment)
        for part in re.split(r'[!?]|\.(?!\d)|\b(?:and|but)\b(?=\s+(?:for\b|the\b|my\b|i\b))',segment):
            cap = re.search(r'\b(total is(?: exactly)?|owe|pay(?: up to)?|spend(?: up to)?|at most|up to|no more than|below|under|less than|(?:budget|maximum|limit|cap)(?: (?:of|for (?:the )?(?:whole )?(?:order|cart)|is|to|now|amount|total)){0,4}|(?:(?:must|does|do|can|will|should) not|cannot|mustn\x27t|doesn\x27t|won\x27t) (?:exceed|go (?:over|above))|at or below|no higher than|max)\s*[:=]?\s*(\$?)(\d+(?:\.\d+)?)\s*(%|us cents?|cents?|usd|(?:us )?dollars?|eur|gbp|percent)?(?![\d.]\d)',part)
            if not cap:
                continue
            unit = cap[4] or cap[2]
            if cap[1].startswith('total is') and not re.search(r'\b(?:if|provided|when|unless|must|only|long as)\b',part) or unit in ('%','percent') or not unit and not cap[1].startswith(('spend','budget')):
                continue
            amount = float(cap[3])
            if unit in ('$','usd','dollar','dollars','us dollar','us dollars') and _cents_budget(obj):
                amount = _cents_of(amount)
            elif unit in ('eur','gbp') or not amount<float('inf'):
                amount = None
            n = goal(part)
            if re.search(r'\b(?:whole order|basket|cart|total|altogether|overall|entire order)\b',part) or 'combined' in part and not n:
                n = 0
            elif not n and len(obj.items)>1 and not re.search(r'\b(?:my|the|new) (?:budget|limit|cap)\b',part):
                n = ref
            each = bool(re.search(r'\b(?:each|per (?:unit|item))\b',part) or n and ' per ' in part)
            yield (n or 0,each),(amount,cap[1] in ('under','below','less than'))

def _update_limits(obj, text):
    changes = dict(_terms(obj,text))
    obj.direct_limits = changes
    if changes:
        obj.__dict__.setdefault('amendments',{}).update(changes)
        if (0,False) in changes:
            limit = changes[0,False][0]
            if limit is not None:
                obj.budget = limit
                obj.brief['budget_scope'] = 'total'
    return changes

'''
    marker = 'def _note_budget('
    assert src.count(marker) == 1
    src = src.replace(marker, code+marker)
    before = "            sent.append((number, text, words))"
    assert src.count(before) == 2
    src = src.replace(before, "            _update_limits(self,words)\n"+before)
    heard = "if isinstance(heard.get('budget'), (int, float)) and (not isinstance(heard.get('budget'), bool)) and (heard['budget'] > 0):"
    assert src.count(heard) == 2
    src = src.replace(heard, "if not self.__dict__.pop('direct_limits',None) and _v22_number(heard.get('budget')) and 0 <= heard['budget'] < float('inf'):")
    src = src.replace("            self.budget = heard['budget']", """            self.budget = heard['budget']
            self.__dict__.setdefault('amendments',{})[0,False] = self.budget,False""")
    # Keep both note engines' existing change notification and version checks.
    old = "        budget = _note_budget(self, got.get('budget'), lines)"
    assert src.count(old) == 2
    src = src.replace(old, """        previous = self.budget
        edits = _update_limits(self, ' '.join(lines))
        self.budget = previous
        budget = edits.get((0,False),(None,))[0] if edits else _note_budget(self, got.get('budget'), lines)""")
    for test in ('> 0','>= 0'):
        check = f"and (budget {test}) and (budget != self.budget):"
        assert src.count(check) == 1
        src = src.replace(check,"and 0 <= budget < float('inf') and (budget != self.budget):\n            if not edits:\n                self.__dict__.setdefault('amendments',{})[0,False] = budget,False")
    first = src.index('    def price_limit(self):')
    last = src.index('    def fees(self):',first)
    replacement = r'''    def price_limit(self):
        held = {i:n for i,n in self.cart_lines.items() if n}
        if not held:
            return ''
        risks = dict(_terms(self,self.request))
        risks.update(self.__dict__.get('amendments',{}))
        if _v22_number(self.budget):
            key = (0,self.brief.get('budget_scope') == 'each')
            if key not in risks or risks[key][0] is not None and self.budget < risks[key][0]:
                risks[key] = self.budget,False
        if not risks:
            return ''
        only = self.total_only() if hasattr(self,'total_only') else None
        costs = {i:self.price_of(i) for i in held}
        for (n,each),(cap,strict) in risks.items():
            if n < 0:
                return 'verify the item budget'
            if n or each:
                lines = [i for i in held if not n or _v22_owner(self,i) == n]
                if not lines:
                    if any(not _v22_owner(self,i) for i in held):
                        return 'verify the item budget'
                    continue
                payable = None if only is not None or any(costs[i] is None for i in lines) else max(costs[i] for i in lines) if each else sum(costs[i]*held[i] for i in lines)
            else:
                payable = only if only is not None else None if None in costs.values() else sum(costs[i]*held[i] for i in held) + self.fees()
            if payable is None or cap is None or payable > cap + 1e-9 or strict and payable >= cap - 1e-9:
                return 'verify the item budget' if n else 'the updated prices exceed the budget'
        return ''

'''
    src = src[:first]+replacement+src[last:]

    old = "and (budget >= 0):\n            self.budget = budget"
    assert src.count(old)==1
    return src.replace(old,"and 0 <= budget < float('inf'):\n            self.budget = budget")
