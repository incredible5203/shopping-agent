"""Address independently reproduced billing and single-purpose operation defects."""


def patch(src, positive=False):
    def edit(old, new):
        nonlocal src
        assert src.count(old) == 1, old
        src = src.replace(old,new)

    if positive:
        # Keep the original cart rows intact. Require a monetary field, not a
        # substring of a physical measurement, to establish a payable total.
        edit(r"        total = r'\b(?:total|subtotal|due|payable|balance)\b'",
             r"""        money = r'(?:cart|basket|order|grand|running|current|final|net|gross|line|items?|sub|product|merchandise|price|cost|amount|to|pay|paid|payable|total|due|balance|usd|us|dollars?|cents?|eur|gbp)'
        total = r'^(?:'+money+r' )*(?:total|subtotal|due|payable|balance)(?: '+money+r')*$'""")
    else:
        # Count, volume and weight summaries do not establish an amount payable.
        edit("        top = {_words(k):v for k,v in seen.items()}", r"""        metric = r'\b(count|qty|quantit(?:y|ies)|units?|volume|weight|pieces?|number|line count|items|lines)\b'
        def measure(k):
            return re.search(metric,k) and not re.search(r'\b(cost|price|amount|due|fee|tax|charge|discount)\b',k) and k not in ('lines','items')
        top = {_words(k):v for k,v in seen.items() if not measure(_words(k))}""")
        edit("                if any(v is h for h in layers+lists):",
             "                if measure(k) or any(v is h for h in layers+lists):")
    edit("(?:place|submit|finalize|commit) (?:the |an )?(?:order|purchase|cart)",
         "complete (?:the |an )?(?:order|purchase)|(?:place|submit|finalize|commit) (?:the |an )?(?:order|purchase|cart)")
    # Fill an absent required explanation only on an explicit decline. A supplied
    # merchant argument still has to validate against the complete contract.
    edit("        return self.ending(name,{},role) or {}", """        if role=='refuse' and name!=self.roles.get('buy') and _purpose(self,name)==role:
            fixed = self.quiet(name,self.brief.get('refuse_args') or {})
            if self.ending(name,fixed)==role:
                return fixed
        return self.ending(name,{},role) or {}""")
    edit("            if 'string' in _kinds(p) and 'enum' not in p and re.search(",
         """            if _words(k)=='reason' and k not in args and not p.get('description') and p.get('type')=='string' and not p.get('enum'):
                out[k] = 'No order placed.'[:p.get('maxLength',200)]
            if 'string' in _kinds(p) and 'enum' not in p and re.search(""")
    return src
