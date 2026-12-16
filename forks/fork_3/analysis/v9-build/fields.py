"""Recognize compound annotation names by words without accepting operation fields."""


def patch(src):
    def edit(old, new):
        nonlocal src
        assert src.count(old) == 1, old
        src = src.replace(old, new)

    edit("all(k == key or _words(k) in notes for k in form['properties'])",
         "all(k == key or set(_words(k).split()).issubset(notes) for k in form['properties'])")
    edit("signal |= bool(labels.intersection(orders) and labels.intersection(declines))",
         "signal = signal or labels.intersection(orders) and labels.intersection(declines)")
    edit("and bool(set(_kinds(prop)) & {'string','integer'}) and", "and set(_kinds(prop)) & {'string','integer'} and")
    edit("if not build and key not in data and isinstance(prop, dict) and 'default' in prop and _words(key) in actions + ('action','operation','decision','mode'):",
         "if not build and key not in data and isinstance(prop, dict) and 'default' in prop and _words(key) not in notes:")
    edit("'mode','intent','outcome','choice')", "'mode','intent','outcome','choice','kind type')")
    return src
