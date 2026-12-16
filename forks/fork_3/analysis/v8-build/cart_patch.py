"""Increment B. Reconcile cart evidence and guard every outgoing increment."""
from __future__ import annotations


def patch(src: str) -> str:
    def swap(old, new):
        nonlocal src
        assert src.count(old) == 1, (old, src.count(old))
        src = src.replace(old, new)

    def methods(first, last, body):
        nonlocal src
        start = src.index('    def ' + first + '(')
        stop = src.index('    def ' + last + '(', start)
        src = src[:start] + body + '\n' + src[stop:]

    # A replacement is last-row-wins, including when its last row removes an ID.
    swap('for i, c in lines if c and c > 0', 'for i, c in dict(lines).items() if c and c > 0')
    swap('def _receipt_read(seen, known, prices):', '''def _receipt_read(seen, known, prices, prior=None):
    groups = {}
    row_key = r'(?:cart )?(?:row|line) (?:key|id)'
'''.rstrip())
    swap('        node, depth, inside, parent = stack.pop()', '''        node, depth, inside, parent = stack.pop()
        if re.search(RECEIPT_META, _words(parent)) or _words(parent) in ('echo', 'history', 'previous', 'summary'):
            continue''')
    swap('            ids = [v for v in node.values() if isinstance(v, str) and v in known]',
         '''            key = next((k for k in node if re.fullmatch(row_key, _words(k))), None)
            ids = {v for k, v in node.items() if k != key and isinstance(v, str) and v in known and not re.search(RECEIPT_META, _words(k))}
            if not ids and key and isinstance(node[key], str) and node[key] in known:
                ids = {node[key]}
                key = None''')
    swap('            if len(ids) == 1 and nums and (not re.search(RECEIPT_META, _words(parent))):\n                price = prices.get(ids[0])',
         '''            if len(ids) > 1 and nums:
                for ident in ids:
                    lines.setdefault(ident, []).append(None)
            if len(ids) == 1 and nums:
                ident = ids.pop()
                price = prices.get(ident)''')
    swap('for k, c in node.items() if isinstance(c, int) and (not isinstance(c, bool)) and (not re.search(RECEIPT_PRICE',
         'for k, c in node.items() if k != key and _words(k) not in ("subtotal", "tax", "total price", "line total") and isinstance(c, int) and (not isinstance(c, bool)) and (not re.search(RECEIPT_PRICE')
    swap('                lines.setdefault(ids[0], []).append(keep[0][1] if len(keep) == 1 else None)',
         '''                units = keep[0][1] if len(keep) == 1 and keep[0][1] >= 0 else None
                label = node.get(key)
                groups.setdefault((ident, inside), []).append((label, units))''')
    swap('            listed = True\n            kids, inner = ([(parent, v) for v in node], True)',
         '''            listed += 1
            kids, inner = ([(parent, v) for v in node], listed)''')
    swap('    return (flag, lines, failed, listed)', '''    for (ident, frame), rows in groups.items():
        counts = [n for _, n in rows]
        units = None
        if None not in counts:
            if len(rows) == 1:
                units = counts[0]
            elif frame and all(type(k) in (str, int) and k != '' for k, n in rows):
                if len(dict(rows)) == len(set(rows)):
                    units = sum(dict(rows).values())
            elif len(set(counts)) == 1:
                last = (prior or {}).get(ident)
                if last in (counts[0], sum(counts)):
                    units = last
        lines.setdefault(ident, []).append(units)
    return (flag, lines, failed, bool(listed))''')
    # Only the parent list establishes that distinct line keys refer to one cart.
    # On a write, a successful receipt can also expose an unrequested line.
    swap('''        if i in expect or whole:
            if None in found or len(set(found)) != 1:
                return ('unknown', {})
            stated[i] = found[0]
        elif view and None not in found and len(set(found)) == 1:
            stated[i] = found[0]''',
         '''        if None in found or len(set(found)) != 1:
            return ('unknown', {})
        stated[i] = found[0]''')
    swap('''            for i in expect:
                pend.pop(i, None)
                if i in stated:''',
         '''            changed = {i: n for i, n in stated.items() if i not in expect and n != prior.get(i, 0)}
            if changed:
                self.note_stated(changed, False)
            for i in expect:
                pend.pop(i, None)
                if i in stated:''')
    # A partial response that does not mention a changed ID cannot clear its write.
    swap("""            if lines or (view and listed):
                return ('refused', {})""", """            if lines:
                return ('unknown', {})""")
    swap('    have = [i for i in expect if i in lines]',
         '''    have = [i for i in expect if i in lines]
    if len(have) < len(expect):
        if view or isinstance(seen, dict) and any(v and _words(k) in ('partial', 'is partial', 'has more', 'next page', 'next cursor') for k, v in seen.items()):
            return ('unknown', {})''')
    swap('    if whole and any((expect[i] > 0 and i not in lines for i in expect)):',
         '    if any((expect[i] > 0 and i not in lines for i in expect)):')
    swap('            expect.update({i: 0 for i in prior if i not in after})',
         """            expect.update({i: 0 for i in prior.keys() | self.__dict__.get('cart_pending', {}).keys() if i not in after})""")
    swap("""        if verdict == 'unknown' and expect and look and view and (view in self.schemas) and (self.left() > self.tail() + 1):
            faults: list[str] = []""",
         """        refreshed = False
        read = self.__dict__.get('v8_repairing') and self.__dict__.get('v8_read')
        if verdict == 'unknown' and expect and look and not read and view in self.schemas and self.left() > self.tail() + 1:
            refreshed = self.v8_read = True
            faults: list[str] = []""")
    swap("        if verdict == 'taken' and (not stated) and any((i in short for i in expect)):",
         """        if verdict == 'taken' and not stated and any(i in short or i in pend and not whole and not self.cart_sets(name) for i in expect):""")
    swap("                pend[i] = (self.step, units)", """                pend[i] = (self.step, units)
            if refreshed and hasattr(self, 'repair_mark'):
                self.__dict__.setdefault('pending_reads', set()).add(self.repair_mark())""")
    methods('held_units', 'record_of', '''    def held_units(self, ident: str) -> int:
        self.settle_pending()
        return self.cart_lines.get(ident, 0)

    def cart_ids(self) -> list[str]:
        self.settle_pending()
        ids = self.cart_lines
        if self.cart_view is not None and self.cart_seen_at >= self.cart_at:
            ids = dict.fromkeys((*self.rows, *ids))
        return [i for i in ids if self.cart_lines.get(i, 0) > 0]
''')
    methods('settle_pending', 'approval_due', '''    def settle_pending(self) -> None:
        at = self.cart_seen_at
        if self.cart_view is None or at < self.cart_at or at <= self.__dict__.get('view_applied', -2):
            return
        self.view_applied = at
        pend = self.__dict__.setdefault('cart_pending', {})
        prior = {i: n for i, n in self.cart_lines.items() if i not in pend}
        prices = {i: self.price_of(i) for i in prior.keys() | pend.keys()}
        got = _receipt_read(self.cart_view, self.rows, prices, prior)
        if got is None:
            return
        for ident, counts in got[1].items():
            if ident in got[2] or ident in pend and at <= pend[ident][0]:
                continue
            if None in counts or len(set(counts)) != 1:
                pend.setdefault(ident, (at, None))
                continue
            if counts[0]:
                self.cart_lines[ident] = counts[0]
            else:
                self.cart_lines.pop(ident, None)
            pend.pop(ident, None)
            (self.__dict__.get('cart_short') or {}).pop(ident, None)
''')
    # act is common to model calls, gate edits, fallback, and direct cart placement.
    start = src.index('    def act(')
    at = src.index('\n', start) + 1
    src = src[:at] + '''        if name == self.roles.get('cart'):
            self.settle_pending()
            pend = self.__dict__.get('cart_pending')
            if pend and not self.cart_sets(name):
                spec = self.schemas.get(name, {}).get('properties') or {}
                _, ids, whole, remove = _cart_after({}, spec, self.rows, False, args)
                if not whole and not remove and set(ids).intersection(pend):
                    return None
''' + src[at:]
    return src
