"""Recognize a sole declared selector with two positively named operations."""


def patch(src):
    marker = '                free = not options and not build'
    assert src.count(marker) == 1
    return src.replace(marker, """                if not prefix and len(form['properties']) == 1 and field not in ('status','note','reason','comment','message'):
                    labels = set(map(_words, options))
                    signal |= bool(labels.intersection(orders) and labels.intersection(declines))
""" + marker)
