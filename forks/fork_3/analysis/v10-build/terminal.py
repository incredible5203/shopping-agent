"""Bind endings to typed operation fields and check duties on both dispatch paths."""


def patch(src: str) -> str:
    def edit(old, new):
        nonlocal src
        assert src.count(old) == 1, old
        src = src.replace(old, new)

    def span(first, after, replacement):
        start = src.index(first)
        edit(src[start:src.index(after, start)], replacement)

    # A role can reserve a terminal tool, but cannot select its operation.
    span('    def ending_args(self, role):', '        schema = self.schemas.get(name, {})\n        errors = []', '''    def ending_args(self, role):
        other = 'buy' if role == 'refuse' else 'refuse'
        name = self.roles.get(role) or self.roles.get(other)
        for key in (role,other):
            args = self.brief.get(key + '_args')
            if args and self.roles.get(key,name) == name and self.ending(name,args) == role:
                return dict(args)
        return self.ending(name,{},role) or {}

    def ending(self, name, args, build=None, probe=False):
        buy, refuse = self.roles.get('buy'), self.roles.get('refuse')
        if not name or not probe and name not in (buy,refuse):
            return
''')
    span('        roles, hints = set(), set()', '                    token = ', r'''        roles, hints = set(), set()
        only = set(re.findall(r'\bonly\s+([\w.]+)\s+(?:controls?|determines?)\s+(?:the )?(?:purchase|order|checkout)\b',doc,re.I))
        notes = ('status','note','reason','comment','message')
        selectors = actions + ('order decision','cancel order','action','operation','decision','mode','intent','outcome','choice','kind type')
        def walk(form,data,prefix,scope=True):
            out = {}
            for key,p in (form.get('properties') or {}).items():
                if not isinstance(p,dict):
                    continue
                path, field, value = prefix+key, _words(key), data.get(key)
                if not build and key not in data:
                    if field not in notes and ('default' in p or scope and field in selectors):
                        roles.add(None)
                    continue
                if p.get('properties'):
                    if sub := walk(p,value or {},path+'.',scope and field in selectors+('options','cart','payload')):
                        out[key] = sub
                    continue
                options = p.get('enum',[True,False] if 'boolean' in _kinds(p) else [])
                if not build and options and _dump(value) not in map(_dump,options):
                    roles.add(None)
                if only and only != {path}:
                    continue
                labels = set(map(_words,options))
                named = all(k==key or set(_words(k).split()).issubset(notes) or _words(k) in ('locale','language','reference','currency','units','quantity') for k in form['properties'])
                signal = scope and (field in selectors or named and field not in notes and labels.intersection(orders) and labels.intersection(declines))
                free = not options and not build and type(value) in (str,int) and set(_kinds(p)) & {'string','integer'} and re.fullmatch('[a-zA-Z0-9_-]{1,48}',str(value))
                if free:
                    options = [value]
                if not options and signal:
                    roles.add(None)
                picks = []
                detail = p.get('description') or ''
                question = _words(detail).removeprefix('whether to ')
                for x in options:
                    text = _words(x)
                    votes = set()
                    if not free and text in actions:
                        if signal:
                            votes.add(text in orders)
                        elif scope and not build and field not in notes[1:] and x == value:
                            hints.add(text in orders)
                    if (scope or field in actions and re.fullmatch(r'true (?:buys|purchases|orders) (?:the )?(?:cart|order)\. false (?:ends without buying|declines the order)\.?',detail.lower())) and not free and text in ('yes','no','true','false'):
                        yes = text in ('yes','true')
                        for cue in (field, question):
                            if cue in actions or cue=='cancel order':
                                votes.add((cue in orders) == yes)
                        if m := re.fullmatch('if (true|false),? (.+) otherwise,? (.+)',question):
                            label = m[2 if yes == (m[1]=='true') else 3]
                            if label in actions:
                                votes.add(label in orders)
''')
    edit("label in actions + ('orders the cart'", "label in actions + ('declines the order','orders the cart'")
    edit("re.findall(start+tail, prop.get('description') or '')", "(re.findall(start+tail,detail) if scope else [])")
    edit("                    if build:\n                        if votes == {build == 'buy'}:", """                    if build:
                        if votes == {build == 'buy'}:""")
    span('        result = walk(schema, args, ', '    def is_buy(self, name, args):', r'''        result = walk(schema,args,'')
        if hints-roles or len(roles)>1 or None in roles:
            return
        if build:
            return result
        if roles:
            return 'buy' if True in roles else 'refuse'
        if buy != refuse and not probe:
            return _purpose(self,name)

''')
    edit("        buy, refuse = (self.roles.get('buy'), self.roles.get('refuse'))\n        fresh =", """        buy, refuse = (self.roles.get('buy'), self.roles.get('refuse'))
        if not buy and self.is_buy(refuse,self.ending_args('buy')):
            buy = refuse
        if not refuse and self.is_refuse(buy,self.ending_args('refuse')):
            refuse = buy
        fresh =""")
    # Catch tools assigned a nonterminal role before either controller calls the proxy.
    edit('class Cairn:\n', r'''def _purpose(self,name):
    for text in (name,next((t['function'].get('description') for t in self.tools if t['function']['name']==name),'')):
        s = _words(text)
        if re.search(r'^(decline|refuse|pass (?:on|request|order)|skip (?:request|order|purchase)|no (?:buy|order|purchase))\b|\bwithout (?:a |an )?(?:buy|order|purchas)',s):
            return 'refuse'
        if re.match(r'(buy|order(?! by| history| status)|checkout|check out|pay|purchase(?! history| status)|(?:place|submit|finalize|commit) (?:the |an )?(?:order|purchase|cart))\b',s):
            return 'buy'

def _terminal(self,name,args):
    return name in (self.roles.get('buy'),self.roles.get('refuse')) or _purpose(self,name) or Cairn.ending(self,name,args,probe=True)

class Cairn:
''')
    edit("        if name not in (self.roles.get('buy'), self.roles.get('refuse'), self.roles.get('cart')):", "        if name != self.roles.get('cart') and not _terminal(self,name,args):")
    edit("        if self.is_buy(name, args) and (not self.is_refuse(name, args)):\n            if self.finished", """        role = self.ending(name,args)
        original = role and _dump(args)
        if not role and _terminal(self,name,args):
            return
        if role == 'buy':
            if self.finished""")
    span("        if name == self.roles.get('buy') == self.roles.get('refuse'):\n            role = self.ending(name, args)", "            if ordering:\n", """        if role and (original != _dump(args) or role != self.ending(name,args) or self.gate_due('order' if role=='buy' else 'end')):
            return
        if not self.finished:
            ordering = role == 'buy'
""")
    edit('            reply = self.act(buy, args)\n', '            reply = self.act(buy, args) if self.is_buy(buy,args) else None\n')
    span('        schema = self.schemas.get(name) or {}\n        props = schema.get(\'properties\') or {}\n        out = dict(args)\n', '    def resolve_ids(', r'''        out = dict(args)
        form = self.schemas[name]
        for k,p in (form.get('properties') or {}).items():
            if not isinstance(p,dict) or k not in args and k not in (form.get('required') or []):
                continue
            if 'string' in _kinds(p) and 'enum' not in p and re.search(r'\b(shopper|customer|user)\b',p.get('description') or '',re.I) and set(_words(k).split()).issubset(('message','note','reason','comment')):
                if not args.get(k) or any(i in str(args[k]) for i in self.rows) or self.brief.get('quiet_decline') is not False:
                    out[k] = 'Sorry, nothing in the store meets all of your requirements, so I am not buying anything.'[:p.get('maxLength',200)]
        return out

''')
    edit("            faults: list[str] = []\n            args = _shape(args, self.schemas[name], 'args', faults)", """            intent = self.ending(name,args)
            sent = intent and _dump(self.quiet(name,args) if intent=='refuse' else args)
            faults: list[str] = []
            if not intent and _terminal(self,name,args):
                faults.append('unverified operation')
            args = _shape(args, self.schemas[name], 'args', faults)""")
    edit("            v21_before = self.version\n            reply = self.act(name, args)", """            if intent and (intent != self.ending(name,args) or sent != _dump(args)):
                out.append((cid,'Not run: operation changed.'))
                continue
            v21_before = self.version
            reply = self.act(name, args)""")
    start = src.index("            if ending and self.left() > 2:")
    end = src.index("                args = self.quiet(name, args)",start)
    block = src[start:end]
    revised = block.replace("if ending and", "if ending and not closing and", 1)
    revised = revised.replace("if self.is_refuse(name, args)", "if not closing and self.is_refuse(name, args)")
    revised = revised.replace("if KM_LATE_PUSH and", "if not closing and KM_LATE_PUSH and")
    edit(block, """            closing = intent=='refuse' and (self.approval_due() or re.search(r'(?i)please (?:decline|cancel|stop)|^(?:do not buy|leave without buying)',self.request))
            if closing:
                args = self.quiet(name,args)
""" + revised)
    return src
