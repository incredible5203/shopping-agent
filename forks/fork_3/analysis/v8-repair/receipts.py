"""Reconcile cart snapshots and write outcomes in the pinned fork_3 v8 source."""


def patch(src: str) -> str:
    def swap(before, after):
        nonlocal src
        assert src.count(before) == 1, (before, src.count(before))
        src = src.replace(before, after)

    # Keep one interpretation of the action enum across planning, repair and
    # the pending-increment checks. Preserve positional fallback for opaque names.
    swap('def _cart_after(cart, spec, rows, sets, args):', '''def _cart_modes(options):
    off = next((o for o in options if re.search('remov|delet|drop|clear|take|discard|minus|subtract|decre', str(o), re.I)), options[1])
    return next((o for o in options if o != off), options[0]), off


def _cart_after(cart, spec, rows, sets, args):''')
    swap('(value in options[1:])', 'value == _cart_modes(options)[1]')
    swap("v in spec[k]['enum'][1:]", "len(spec[k]['enum']) > 1 and v == _cart_modes(spec[k]['enum'])[1]")
    swap("""                options = [str(o) for o in props[mode]['enum']]
                off = next((o for o in options if re.search('remov|delet|drop|clear|take', o, re.I)), options[1])
                on = next((o for o in options if o != off), options[0])""",
         """                on, off = _cart_modes(props[mode]['enum'])""")
    for n in (0, 1):
        swap(f"props[mode]['enum'][{n}]", f"_cart_modes(props[mode]['enum'])[{n}]")

    # A previous cart or a recommendation is not a statement of current holdings.
    swap("_words(parent) in ('echo', 'history', 'previous', 'summary')",
         r"re.search(r'\b(?:echo|history|previous|prior|before|summary|recommend\w*|suggest\w*)\b', _words(parent))")
    # Ignore all quantities on a partial page, including quantities for IDs we
    # recognize. Another row for the same ID may be on the next page.
    swap('''            if not inside and (bad or list(node.values()) == [False]):
                return None
            if bad:
                failed |= set(ids)''', '''            if any(v and _words(k) in ('partial', 'is partial', 'has more', 'next page', 'next cursor') or v is False and _words(k) in ('complete', 'is complete') for k, v in node.items()):
                return False, {}, set(), False
            if not inside and (bad or list(node.values()) == [False]):
                return None
            if bad:
                failed.update(ids)
                continue''')
    swap('''    if failed & set(expect):
        return ('refused', {})
    have = [i for i in expect if i in lines]
    if len(have) < len(expect):
        if view or isinstance(seen, dict) and any(v and _words(k) in ('partial', 'is partial', 'has more', 'next page', 'next cursor') for k, v in seen.items()):
            return ('unknown', {})''', '''    if failed & (expect.keys() | lines.keys()):
        return ('refused' if not lines and expect.keys() <= failed else 'unknown', {})
    have = expect.keys() & lines.keys()
    if view and len(have) < len(expect):
        return ('unknown', {})''')
    # Only an explicitly complete list can prove an older or pending line
    # absent. A quoted ID anywhere on the page prevents inferring a zero when
    # its count is missing. The price map covers prior and pending IDs.
    swap('    return (flag, lines, failed, bool(listed))', '''    if listed and not failed and isinstance(seen, dict) and seen.get('complete') is True:
        shown = _dump(seen)
        for i in prices:
            lines.setdefault(i, [None if _dump(i) in shown else 0])
    return (flag, lines, failed, bool(listed))''')
    return src
