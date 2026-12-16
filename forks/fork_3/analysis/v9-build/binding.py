"""Preserve a unique two-sided selector and its validated, required annotation."""


def patch(src):
    def edit(old, new):
        nonlocal src
        assert src.count(old) == 1, old
        src = src.replace(old, new)

    edit(",'kind','kind type','action type','operation type','order action','checkout mode','order mode','purchase decision'", "")
    edit("        roles, hints = set(), set()", """        roles, hints = set(), set()
        notes = ('status','note','reason','comment','message')""")
    edit("if not prefix and len(form['properties']) == 1 and field not in ('status','note','reason','comment','message'):",
         "if field not in notes and all(k == key or _words(k) in notes for k in form['properties']):")
    edit("x == value and field == 'status' and text in", "x == value and not free and field not in notes[1:] and text in")
    edit("and not self.is_refuse(name, dict(args, **{key:''})):",
         "and (not self.is_refuse(name, {**args,key:''}) or key in schema.get('required', []) and args == self.brief.get('refuse_args') and not any(i in value for i in self.rows)):")
    start = src.index("        roles, hints = set(), set()")
    end = src.index("    def is_buy(", start)
    body = src[start:end].replace('orders + declines', 'actions')
    return src[:start] + "        actions = orders + declines\n" + body + src[end:]
