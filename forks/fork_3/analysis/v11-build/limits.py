"""Stage B. Reconcile scoped limits independently of the search category cache."""


def patch(src: str) -> str:
    def change(before, after, count=1):
        nonlocal src
        assert src.count(before) == count, before
        src = src.replace(before, after)

    change('def _terms(obj, text):', '''def _terms(obj, text, trace=None):
    bounds = {}''')
    change('2 if _roots(w) <= words else 1', '1+len(_roots(w)) if _roots(w) <= words else 1')
    change('        if scores and max(scores):', '''        if scores and max(scores):
            scores = [(v,len(words&_roots(' '.join(x.musts+x.told)))) for v,x in zip(scores,obj.items)]''')
    change(r"\b(?:and|but)\b(?=\s+(?:for\b|the\b|my\b|i\b))",
           r"\b(?:and|but|with)\b(?=\s+(?:for|the|my|i|a|an|spend|keep|under|at most|no more|less than)\b)")
    # A directed cap can name the target between the comparator and the price.
    # Preserve the target words and unit quantifier for the existing scope reader.
    change(r'(?:budget|maximum|limit|cap)(?: (?:of|for ',
           r'(?:budget|maximum|limit|cap)(?: (?:of|for (?:[\w-]+ ){1,8}(?:is|of|must be)|for ')
    change(r"(\$?)(\d+(?:\.\d+)?)\s*(%|us cents?|cents?|usd|(?:us )?dollars?|eur|gbp|percent)?",
           r"((?:[$€£]|(?:usd|eur|gbp)\s*)?)(\d+(?:\.\d+)?)\s*((?:%|us cents?|cents?|usd|(?:us )?dollars?|eur|gbp|percent))?")
    # Natural-unit amendments keep whole numbers integral in outgoing ledgers.
    change('            amount = float(cap[3])', '''            amount = float(cap[3])
            if not unit and cap[1].startswith('limit') and amount.is_integer():
                amount = int(amount)''')
    change("unit = cap[4] or cap[2]", "unit = cap[4] or cap[2].strip()")
    change("not unit and not cap[1].startswith(('spend','budget'))",
           r"not unit and (not cap[1].startswith(('spend','budget')) and not (cap[1].startswith('limit') and re.search(r'\b(?:new|spending) limit\b',part) and 'in total' in part) or re.match(r'(?:minutes?|hours?|days?|seconds?|steps?|calls?|turns?|messages?|kg|g|lbs?|units?|items?)\b',part[cap.end():]))")
    change("""            elif unit in ('eur','gbp') or not amount<float('inf'):
                amount = None""",
           r"""            elif 'cent' in unit and re.search(r'(?i)\b(?:usd|us dollars?)\b',str(obj.brief.get('budget_unit'))) and not _cents_budget(obj):
                amount /= 100
            elif unit in ('eur','gbp','€','£') or not amount<float('inf'):
                amount = None""")
    start = src.index('            n = goal(part)\n', src.index('def _terms('))
    stop = src.index("        obj.__dict__.setdefault('amendments',{}).update(changes)", start)
    src = src[:start] + r'''            n = goal(part)
            each = bool(re.search(r'\b(?:each|apiece|per (?:unit|item))\b',part) or n and ' per ' in part)
            if re.search(r'\b(?:whole order|basket|cart|total|altogether|overall|entire order|combined|both together|everything|in all)\b',part):
                n = 0
            elif not n and not each and len(obj.items)>1 and not re.search(r'\b(?:my|the|new) (?:budget|limit|cap)\b',part):
                n = ref
            key = n or 0,each
            rule = amount,cap[1] in ('under','below','less than')
            if trace is not None:
                trace.append((part,cap.span(),unit,key,rule))
            old = bounds.get(key)
            if not old or amount is None or old[0] is not None and (amount,-rule[1]) < (old[0],-old[1]):
                bounds[key] = rule
    yield from bounds.items()

def _budget_reply(obj,value):
    text = obj.__dict__.get('limit_fallback',True)
    if type(text) is bool:
        return text
    text = re.sub(r'(?<=\d),(?=\d{3}\b)','',text.lower())
    figures = re.findall(r'\d+(?:\.\d+)?',text)
    if not figures:
        return bool(re.search(r'\b(?:(?:set|change|update|raise|lower) (?:my |the )?|new )(?:budget|spending limit)\b',text))
    if len(figures)!=1 or not _v22_number(value) or float(figures[0])!=value:
        return False
    if re.search(r'\b(?:might|maybe|perhaps|unchanged|no change|not sure|each|per)\b|\d\s*(?:%|minutes?|hours?|days?|steps?|calls?|messages?|grams?|kg|lbs?|units?|items?)\b',text):
        return False
    return bool(re.search(r'\b(?:can (?:spend|pay|afford)|spending (?:cap|limit)|not (?:one|a) (?:cent|penny) more|new budget)\b',text))

def _update_limits(obj, text):
    spans = []
    changes = dict(_terms(obj,text,spans))
    obj.direct_limits = changes
    obj.limit_fallback = text
    if changes:
        obj.__dict__.setdefault('limit_turns',[]).append((obj.step,text,spans))
        if not re.search(r'(?i)\b(?:new|instead|now|change|replace|raise|lower|my budget|spend)\b',text) or re.search(r'(?i)\b(?:if|provided|unless)\b',text):
            active = dict(_terms(obj,obj.request))
            active.update(obj.__dict__.get('amendments',{}))
            for key,(a,b) in changes.items():
                if key in active:
                    c,d = active[key]
                    if a is not None and (c is None or (a,-b) > (c,-d)):
                        changes[key] = c,d
''' + src[stop:]
    change('        if (0,False) in changes:', '''        if obj.brief.get('budget_scope')=='each' and changes.get((0,True),(None,))[0] is not None:
            obj.budget = changes[0,True][0]
        if (0,False) in changes:''')
    change('budget = edits.get((0,False),(None,))[0]', "budget = edits.get((0,self.brief.get('budget_scope')=='each'),(None,))[0]",2)
    change("if not self.__dict__.pop('direct_limits',None) and _v22_number(heard.get('budget'))",
           "if not self.__dict__.pop('direct_limits',None) and _budget_reply(self,heard.get('budget')) and _v22_number(heard.get('budget'))",2)
    change("if edits else _note_budget(self, got.get('budget'), lines)",
           "if edits else _note_budget(self, got.get('budget'), lines) if _budget_reply(self,got.get('budget')) else None",2)
    change('        for (n,each),(cap,strict) in risks.items():', '''        owners = self.order_check(True) if any(n>0 for n,_ in risks) else None
        for (n,each),(cap,strict) in risks.items():''')
    change('    def order_check(self):','    def order_check(self, allocation=False):')
    change('        placed = {n: [i for i in held if owner[i] == [n]] for n in goals}',
           '''        if allocation:
            return owner
        placed = {n: [i for i in held if owner[i] == [n]] for n in goals}''')
    change('''                lines = [i for i in held if not n or _v22_owner(self,i) == n]
                if not lines:
                    if any(not _v22_owner(self,i) for i in held):
                        return 'verify the item budget'
                    continue
                payable = None if only is not None or any(costs[i] is None for i in lines) else max(costs[i] for i in lines) if each else sum(costs[i]*held[i] for i in lines)''',
           '''                lines = held
                if n:
                    if not isinstance(owners,dict) or not all(owners.values()):
                        return 'verify the item budget'
                    lines = {}
                    for i,ns in owners.items():
                        if n not in ns:
                            continue
                        q = held[i]
                        if len(ns)>1:
                            if q!=sum(self.items[j-1].qty for j in ns) or any(set(ns)&set(other) for k,other in owners.items() if k!=i):
                                return 'verify the item budget'
                            q = self.items[n-1].qty
                        lines[i] = q
                    if not lines:
                        continue
                payable = None if only is not None or any(costs[i] is None for i in lines) else max(costs[i] for i in lines) if each else sum(costs[i]*lines[i] for i in lines)''')
    return src
