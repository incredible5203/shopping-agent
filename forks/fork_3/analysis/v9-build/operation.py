"""Keep terminal controls distinct from incidental fields and decline messages."""


def patch(src):
    def edit(old, new):
        nonlocal src
        assert src.count(old) == 1, old
        src = src.replace(old, new)

    edit("        roles = set()\n\n        def walk(form", """        roles, hints = set(), set()

        def walk(form""")
    edit("'finish without buying')", "'finish without buying', 'leave without ordering', 'end without ordering')")
    edit("'outcome','choice')", "'outcome','choice','kind','kind type','action type','operation type','order action','checkout mode','order mode','purchase decision')")
    edit("                if not isinstance(prop, dict) or not build and key not in data:", """                if not build and key not in data and isinstance(prop, dict) and 'default' in prop and _words(key) in orders + declines + ('action','operation','decision','mode'):
                    roles.add(None)
                if not isinstance(prop, dict) or not build and key not in data:""")
    edit("                picks = []\n                for x in options:", """                free = not options and not build and type(value) in (str,int) and bool(set(_kinds(prop)) & {'string','integer'}) and re.fullmatch('[a-zA-Z0-9_-]{1,48}', str(value))
                if free:
                    options = [value]
                if not options and signal:
                    roles.add(None)
                picks = []
                for x in options:""")
    edit("if text in orders + declines and field not in ('note','reason','comment','message'):", """if not build and x == value and field == 'status' and text in orders + declines:
                        hints.add(text in orders)
                    if signal and not free and text in orders + declines:""")
    edit("if cue in orders + declines and text in", "if not free and cue in orders + declines and text in")
    edit("        return 'buy' if roles == {True}", """        if hints - roles:
            return None
        return 'buy' if roles == {True}""")
    edit("            text = str(value or '')\n            named = any((ident in text", """            if name == self.roles.get('buy') == self.roles.get('refuse') and key in args and self.is_refuse(name, args) and not self.is_refuse(name, dict(args, **{key:''})):
                continue
            text = str(value or '')
            named = any((ident in text""")
    edit("            if not faults:\n                if self.left() >= 2:\n                    go, said = self.gate('end')",
         "            if not faults and self.is_refuse(refuse, args):\n                if self.left() >= 2:\n                    go, said = self.gate('end')")
    edit("reply = self.act(buy, args) if go else None", "reply = self.act(buy, args) if go and self.is_buy(buy, args) else None")
    return src
