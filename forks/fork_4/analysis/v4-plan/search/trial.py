"""Route category arguments without rewriting basket ownership."""
def apply(source, arm='H'):
    if arm=='global':
        anchor="        self.key_memo['category'] = (self.rows_rev, best[1] if best else None)"
        assert source.count(anchor)==1
        return source.replace(anchor,"""        for label in ('category','department','shelf','aisle'):
            if any(row.get(label) for row in self.rows.values()):
                best = (0,label)
                break
"""+anchor)
    anchor='        lines = self.priced_lines(cat_key, cart)'
    assert source.count(anchor)==1
    if arm=='loose':
        body="""        if shelf in ('department','category','shelf','aisle'):
            cat_key=shelf
"""
    elif arm=='H':
        body="""        if cat_key in ('title','brand','name') and shelf in ('department','category','shelf','aisle') and any(isinstance(r.get(shelf),str) and r[shelf].strip() for r in self.rows.values()):
            cat_key=shelf
"""
    else:
        raise ValueError(arm)
    return source.replace(anchor,body+anchor)


def transform(source):
    return apply(source)
