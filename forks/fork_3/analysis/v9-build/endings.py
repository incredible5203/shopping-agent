"""Resolve a shared terminal operation from its declared arguments before dispatch."""

ENDINGS = r'''    def ending_args(self, role):
        name = self.roles.get('buy')
        fixed = self.brief.get(role + '_args')
        if not name or name != self.roles.get('refuse'):
            return dict(fixed or {})
        for args in (fixed, self.brief.get('buy_args' if role == 'refuse' else 'refuse_args')):
            if args and self.ending(name, args) == role:
                return dict(args)
        return self.ending(name, {}, role)

    def ending(self, name, args, build=None):
        buy, refuse = self.roles.get('buy'), self.roles.get('refuse')
        if name != buy or name != refuse:
            return 'buy' if name == buy else 'refuse' if name == refuse else None
        schema = self.schemas.get(name, {})
        errors = []
        if not build and (not isinstance(args, dict) or _dump(_shape(args, schema, '', errors)) != _dump(args) or errors):
            return None
        doc = next((t['function'].get('description') or '' for t in self.tools if t['function']['name'] == name), '')
        orders = ('buy', 'purchase', 'checkout', 'check out', 'place order', 'submit order', 'submit purchase', 'order', 'commit')
        declines = ('decline', 'no order', 'end without buying', 'refuse', 'cancel', 'no purchase', 'no buy', 'stand down', 'pass')
        roles = set()

        def walk(form, data, prefix):
            out = {}
            for key, prop in (form.get('properties') or {}).items():
                if not isinstance(prop, dict) or not build and key not in data:
                    continue
                path = prefix + key
                value = data.get(key)
                if prop.get('properties'):
                    if sub := walk(prop, value or {}, path + '.'):
                        out[key] = sub
                    continue
                field = _words(key)
                options = prop.get('enum', [True, False] if 'boolean' in _kinds(prop) else [])
                signal = field in orders + declines + ('action','operation','decision','mode','intent','outcome','choice')
                picks = []
                for x in options:
                    if not build and (type(x) != type(value) or x != value):
                        continue
                    text = _words(x)
                    votes = set()
                    if text in orders + declines and field not in ('note','reason','comment','message'):
                        votes.add(text in orders)
                    if field in orders + declines and (type(x) is bool or text in ('yes', 'no')):
                        votes.add((field in orders) == (x is True or text == 'yes'))
                    token = '(?i:' + str(x) + ')' if type(x) is bool else re.escape(str(x))
                    pattern = r"(?:^|[.;\n])\s*" + re.escape(path) + r"""\s*(?:=\s*['"]?|in\s*\[['"]?)""" + token + r"""['"]?\]?\s+"""
                    for phrase in re.findall(pattern + r'([^.;\n]+)', doc):
                        label = _words(phrase)
                        if label in orders + declines + ('orders the cart', 'purchases the cart', 'ends without buying'):
                            votes.add(label in orders + ('orders the cart', 'purchases the cart'))
                    if sum(str(y) == str(x) for y in options) > 1:
                        votes.clear()
                    if build:
                        if votes == {build == 'buy'}:
                            picks.append(x)
                    else:
                        roles.update(votes or ({None} if signal else set()))
                if len(picks) == 1:
                    out[key] = picks[0]
            return out

        result = walk(schema, args, '')
        if build:
            if not result:
                self.ending_block = build
            return result
        return 'buy' if roles == {True} else 'refuse' if roles == {False} else None

'''

GATE = '''        if name == self.roles.get('buy') == self.roles.get('refuse'):
            role = self.ending(name, args)
            if not role or self.gate_due('order' if role == 'buy' else 'end'):
                self.ending_block = role or 'unknown'
                return None
'''


def patch(src: str) -> str:
    start = src.index('    def ending_args(self, role, mode_only=False):')
    stop = src.index('    def is_buy(self, name, args):', start)
    old = "        if name not in (self.roles.get('buy'), self.roles.get('refuse')) or self.ending(name, args):"
    assert src.count(old) == 1
    src = (src[:start] + ENDINGS + src[stop:]).replace(old, GATE + old)
    check = "        _shape(self.quiet(refuse, self.ending_args('refuse')), self.schemas.get(refuse), 'args', faults)"
    assert src.count(check) == 1
    return src.replace(check + "\n        return not faults",
                       "        args = " + check.strip() + "\n        return not faults and self.is_refuse(refuse, args)")
