"""Preserve an already recognized shared terminal selector on a cancelled order."""
POINT = "            self.plain_decline(value, out, key, spec)"
ROLE = """name==self.buy_tool and self.brief.get('refuse_args')=={key:value}"""
MATCH = """ and key in ('mode','action','operation','decision') and value in ('decline','skip','cancel','refuse','exit') and value not in self.rows and len(value)<=spec.get('maxLength',200) and (self.brief.get('buy_args') or {}).get(key) in ('buy','pay','order','checkout')"""
STOP = " and (self.cancelled or hasattr(self,'cancel_at'))"


def variant(src, arm):
    assert src.count(POINT) == 1
    if arm == 'v5':
        return src
    if arm == 'skip_all':
        test = 'name==self.buy_tool'
    elif arm == 'fixed':
        test = ROLE
    elif arm in ('mode','cancel'):
        test = ROLE + MATCH + (STOP if arm=='cancel' else '')
    else:
        raise ValueError(arm)
    return src.replace(POINT, '            if '+test+':\n                continue\n'+POINT)


def change(src):
    return variant(src, 'cancel')
