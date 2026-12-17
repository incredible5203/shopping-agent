"""Lossless terminal arguments and purpose checks. v10 checkout transformation."""


def patch(src: str) -> str:
    def edit(old, new):
        nonlocal src
        assert src.count(old) == 1, old
        src = src.replace(old, new)

    edit("        s = _words(text)\n        if re.search(r'^(decline", r"""        s = _words(text)
        if re.search(r'^(?:order (?:the )?(?:results|listings|items) by|(?:browse|find|search|list|view|look up|read)\b.*\bwithout (?:buying|purchasing|placing))',s):
            continue
        if re.search(r'\bno (?:order|purchase) will be (?:placed|made)\b',s):
            return 'refuse'
        if re.search(r'^(decline""")
    edit("if re.match(r'(buy|order(?! by| history| status)", "if re.match(r'((?:finish|conclude|end)(?: the (?:session|visit))? by (?:placing|submitting) (?:the |an )?order|buy|order(?! by| history| status)")
    edit("    def ending(self, name, args, build=None, probe=False):", r"""    def ending(self, name, args, build=None, probe=False):
        def valid(v,p):
            if 'const' in p and _dump(v)!=_dump(p['const']) or 'enum' in p and all(_dump(v)!=_dump(x) for x in p['enum']):
                return False
            for key in ('oneOf','anyOf','allOf'):
                if key in p:
                    forms = p[key]
                    matched = 0
                    for branch in forms:
                        bad = []
                        if isinstance(branch,dict) and _dump(_shape(v,branch,'',bad))==_dump(v) and not bad and valid(v,branch):
                            matched += 1
                    if not matched or matched!=(len(forms) if key=='allOf' else 1):
                        return False
            if isinstance(v,str) and 'pattern' in p:
                try:
                    return bool(re.search(p['pattern'],v))
                except (TypeError,re.error):
                    return False
            if isinstance(v,dict):
                return all(valid(x,(p.get('properties') or {}).get(k) or {}) for k,x in v.items())
            return not isinstance(v,list) or all(valid(x,p.get('items') or {}) for x in v)""")
    edit("if not build and (not isinstance(args, dict) or _dump(_shape(args, schema, '', errors))", "if not build and (not isinstance(args, dict) or not valid(args,schema) or _dump(_shape(args, schema, '', errors))")
    old = src[src.index("        for k,p in (form.get('properties') or {}).items():", src.index('    def quiet(')):src.index('        return out\n', src.index('    def quiet('))]
    edit(old,r"""        for k,p in (form.get('properties') or {}).items():
            if k in args or k not in (form.get('required') or []) or not isinstance(p,dict) or p.get('type')!='string' or any(a in p for a in ('enum','const','pattern')):
                continue
            doc = _words(p.get('description') or '')
            if _words(k)=='reason' and (not doc or re.search(r'\b(why|explain|reason|declin\w*|shopper|customer)\b',doc)) or _words(k) in ('message','note','comment') and re.search(r'\b(shopper|customer|user)\b',doc):
                for text in ('No order placed.','I am ending this request without placing an order.','I will not place an order.'):
                    if p.get('minLength',0)<=len(text)<=p.get('maxLength',200):
                        out[k] = text
                        break
""")
    return src
