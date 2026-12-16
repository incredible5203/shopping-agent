"""Generate the v8 demand check and share it across the existing checkout paths."""


def sub(src, before, after, count=1):
    assert src.count(before) == count, (before, src.count(before))
    return src.replace(before, after)


def block(src, start, end, replacement):
    i = src.index(start)
    return src[:i] + replacement + src[src.index(end, i + len(start)):]


CHECK = r'''    def order_check(self):
        fixes, issues = [], []
        held = {i: self.held_units(i) for i in self.cart_ids() if (self.held_units(i) or 0) > 0}
        if not held or not self.items:
            return issues, fixes
        goals = dict(enumerate(self.items, 1))
        key = self.category_key()
        labels = {i: str(self.rows.get(i, {}).get(key) or '') for i in held}
        owner = {}
        def same(n, m):
            a, b = goals[n], goals[m]
            return _words(a.name) == _words(b.name) and not (a.shelf and b.shelf and _words(a.shelf) != _words(b.shelf))
        for i, label in labels.items():
            direct = [n for n, g in goals.items() if _words(label) and _words(label) in (_words(g.name), _words(g.shelf))]
            matches = direct or [n for n, item in goals.items() if self.owns(item, label)]
            kind = _roots(label)
            variants = [n for n, g in goals.items() if kind and kind < _roots(g.name) and _words(g.name) in _words(self.request)]
            if len(variants) > 1:
                facts = self.full.get(i) or self.rows.get(i) or {}
                values = _roots(' '.join(str(v) for d in facts.values() if isinstance(d, dict) for v in d.values()))
                described = [n for n in variants if _roots(goals[n].name) - kind <= values]
                matches = described if len(described) == 1 else variants
            if matches:
                matches = [n for n in goals if n in matches or any(same(n, m) for m in matches)]
                if len(matches) > 1:
                    fields = {(_words(k), _words(v)) for d in (self.full.get(i) or self.rows.get(i) or {}).values() if isinstance(d, dict) for k, v in d.items()}
                    def supports(n):
                        wants = [(_words(k), _words(v)) for m, need in self.needs_now() if m == n for k, _, v in [need.partition(':')] if v]
                        return bool(wants) and (all(w in fields for w in wants) or self.states_needs(i, n))
                    exact = [n for n in matches if supports(n)]
                    if len(exact) == 1 and all(any(m == n for m, _ in self.needs_now()) for n in matches):
                        matches = exact
                    elif all(same(n, matches[0]) and goals[n].musts == goals[matches[0]].musts and goals[n].told == goals[matches[0]].told for n in matches):
                        matches = matches[:1]
            owner[i] = matches
        placed = {n: [i for i in held if owner[i] == [n]] for n in goals}
        splits = 0
        requested = {n: g.qty for n, g in goals.items()}
        for n, item in goals.items():
            peers = [m for m in goals if same(n, m) and goals[m].musts == item.musts and goals[m].told == item.told]
            if n != peers[0]:
                continue
            merged = list(self.__dict__.get('item_sources', {}).values()).count(n)
            if len(peers) > 1 or merged > 1:
                for m in peers[1:]:
                    requested[m] = 0
                pattern = r'\b(?:buy|get|order|need|want|and|plus) (two|three|four|five|[1-9]\d?) (?:(?:units?|copies) of (?:the )?same |identical |matching )(?:[a-z]+ ){0,2}' + re.escape(_words(item.name)) + r's?\b'
                found = re.findall(pattern, _words(self.request))
                if len(set(found)) == 1 and all(goals[m].qty == 1 for m in peers):
                    requested[n] = int(found[0]) if found[0].isdigit() else ('two','three','four','five').index(found[0]) + 2
            lines = placed[n]
            if len(lines) > 1:
                if sum(held[i] for i in lines) == requested[n] and sum(q > 1 for q in requested.values()) == 1 and re.search(r'\byou (?:may|can) split [^.;!?]{0,40}across (?:different |multiple )?listings\b', self.request, re.I):
                    splits += len(lines) - 1
                    continue
                issues.append((tuple(lines), n, 'keep one listing for ' + item.name))
            elif lines:
                i = lines[0]
                if held[i] != requested[n] and not self.sold_out(i) and not any(n in m and len(m) > 1 for m in owner.values()):
                    fixes.append((i, held[i], requested[n]))
        total = sum(requested.values())
        excess = sum(held.values()) - total
        for i, units in held.items():
            if owner[i]:
                continue
            known = {n for n, g in goals.items() if any(_words(r.get(key) or '') == _words(g.shelf or g.name) for r in self.rows.values())}
            if labels[i] and len(known) == len(goals) and all(placed.values()) and excess > 0 and not any(len(m) > 1 for m in owner.values()):
                fixes.append((i, units, 0))
            elif labels[i] and len(known) == len(goals) and len(goals) > 1 and re.search(r'category|aisle|shelf', _words(key)):
                issues.append(((i,), 0, 'unrelated product ' + i))
            elif len(goals) == 1 and len(held) == 1 and units != total:
                fixes.append((i, units, total))
            elif units > 1 and excess > 0 and len(held) == len(goals) and all(q == 1 for q in requested.values()):
                fixes.append((i, units, 1))
        if excess > sum(have - want for _, have, want in fixes):
            issues.append((tuple(held), 0, 'too many units for the request'))
        if len(held) > sum(q > 0 for q in requested.values()) + splits and not any(w == 0 for _, _, w in fixes):
            issues.append((tuple(held), 0, 'more listings than requested'))
        return issues, [] if issues else fixes

    def count_fixes(self):
        return self.order_check()[1]

'''


def demand(src):
    src = block(src, '    def count_fixes(self)', '    def fix_counts(self,', CHECK)
    # Preserve the input-to-item mapping. Distinguish explicit variants even if the
    # model used a common shelf and did not provide structured field names.
    src = sub(src, '        self.items = merged\n',
              '''        self.item_sources = became
        self.items = merged
''')
    src = sub(src, "            if twin is None:\n                merged.append(item)", """            if twin and _words(twin.name) != _words(item.name) and all(_words(g.name) in _words(self.request) for g in (item, twin)):
                twin = None
            if twin is None:
                merged.append(item)""")
    src = sub(src, '        self.adopt_labels()\n        cat_key = self.category_key()\n        ids = [i for i in self.cart_ids()', '''        self.adopt_labels()
        issues, fixes = self.order_check()
        cat_key = self.category_key()
        ids = [i for i in self.cart_ids()''')
    src = sub(src, '            elif len([i for i in lines if owner[i] == [n]]) > 1:', '            elif any(goal == n and len(ids) > 1 for ids, goal, _ in issues):')
    src = sub(src, '                if owner[i] == [n] and have != item.qty:', '                if owner[i] == [n] and have != item.qty and any(f[0] == i for f in fixes):')
    src = sub(src, '                if not owner[i]:\n                    faults.append', '''                if not owner[i] and (any(i in ids for ids, _, _ in issues) or any(row[0] == i and row[2] == 0 for row in fixes)):
                    faults.append''')
    src = block(src, "        try:\n            out += [f'{i} is held", '        cat = self.category_key()', '''        issues, fixes = self.order_check()
        out += [reason for _, _, reason in issues]
        out += [f'{i} is held at {have} units where {want} are asked' for i, have, want in fixes]
''')
    return src


def authorize(src):
    src = sub(src, "        for number in self.missing_items():", """        if self.order_check()[0]:
            return False
        for number in self.missing_items():""")
    src = sub(src, "def _v21_fix_counts(obj, wrong):\n", '''def _v21_fix_counts(obj, wrong):
    if not wrong or obj.finished or obj.__dict__.get('cart_pending'):
        return []
    mark = obj.repair_mark()
    tried = obj.__dict__.setdefault('count_attempts', set())
    if mark in tried:
        return []
    tried.add(mark)
    obj.v8_repairing = True
    try:
        return _change_units(obj, wrong)
    finally:
        obj.v8_repairing = False


def _change_units(obj, wrong):
''')
    src = sub(src,"    if set(want) - set(lines):\n", "    if any(want[i] for i in set(want) - set(lines)):\n")
    src = sub(src, "    calls = obj.cart_calls(lines, [])\n    if not calls or len(calls) != 1", """    calls = obj.cart_calls(lines, [i for i in want if not want[i]])
    if not calls or len(calls) != 1""")
    src = sub(src, "                calls += [{target: ident, mode: off, count: have}, {target: ident, mode: on, count: want}]",
              """                calls.append({target: ident, mode: off if have > want else on, count: abs(have - want)})""")
    src = sub(src,"        plan = _v16_rescue_plan(obj)", """        if obj.__dict__.get('cart_pending') or any(obj.order_check()) or obj.__dict__.get('count_attempts') and obj.__dict__.get('c0_faults'):
            return (False, '')
        plan = _v16_rescue_plan(obj)""")
    src = sub(src, "            if self.__dict__.get('order_hold') is not None and self.__dict__.get('order_hold') == _cart_sig(self):",
              "            if self.finished or self.__dict__.get('order_hold') == _cart_sig(self):")
    src = sub(src, "\n                faults = [] if self.finished else self.buy_faults()", """
                if self.finished or self.__dict__.get('order_hold') == _cart_sig(self):
                    return None
                faults = self.buy_faults()""")
    src = sub(src, "\n                    faults = [] if self.finished else self.buy_faults()", """
                    if self.finished:
                        return out
                    faults = self.buy_faults()""")
    src = sub(src, "    def buy_repair(self, faults: list[str]) -> None:\n", """    def repair_mark(self):
        return (_cart_sig(self), tuple(sorted((i, v) for i, (_, v) in (self.__dict__.get('cart_pending') or {}).items())), self.budget, tuple((g.name, g.qty) for g in self.items), tuple(self.needs_now()))

    def buy_repair(self, faults: list[str]) -> None:
""")
    src = sub(src, '        if pend and view and view in self.schemas and self.left() > self.tail() + 1:', '''        if pend and view and view in self.schemas and self.left() > self.tail() + 1:
            mark = self.repair_mark()
            seen = self.__dict__.setdefault('pending_reads', set())
            if mark in seen:
                return
            seen.add(mark)
            self.v8_read = True''')
    src = block(src, '        elif pend and cart in self.schemas', '    def part_shelves(self)', '''        if self.finished or pend:
            return
        wrong = self.count_fixes()
        if wrong and self.left() > self.tail() + 2:
            _v21_fix_counts(self, wrong)

''')
    return src
