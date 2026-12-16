"""Preserve distinct shopper goals and require affirmative evidence for quantity changes."""

EXPLICIT = r'''    def combined_units(self, n, peers):
        item = self.items[n - 1]
        name = _words(item.name)
        pattern = r'(?:(?:me|the) )?(two|three|four|five|[1-9]\d?) (?:(?:units?|copies) of (?:the )?same |identical |matching )((?:[a-z]+ ){0,2})' + re.escape(name) + r's?\b'
        counts = set()
        for sentence in re.split(r'[.;!?\n]', self.request):
            if re.search(r'\b(?:actually|instead|make that|change that to|only|just|cancel|correction)\b', _words(sentence)):
                counts.clear()
            order = re.match(r'^(?:please |i )?(?:buy|get|order|need|want) (.+)', _words(sentence))
            if not order or re.search(r"\b(?:not|never|no|if|unless|instead|except|without|avoid|don.t|used to)\b", order[1]):
                continue
            for part in re.split(r', ?| (?:and|plus) ', order[1]):
                hit = re.match(pattern, part)
                if hit:
                    variants = [m for m, g in enumerate(self.items, 1) if _words(g.name) == name and _roots(hit[2]) <= _roots(' '.join(g.musts + g.told))]
                    if n in variants and set(variants) <= set(peers):
                        counts.add(int(hit[1]) if hit[1].isdigit() else ('two','three','four','five').index(hit[1]) + 2)
        return counts.pop() if len(counts) == 1 else item.qty

    def split_allowed(self, item, count):
        text = self.request.lower()
        if re.search(r"\b(?:not|never|don.t|no|unless|only if|same listing|single listing)\b[^.?!;]*\b(?:split|listings?)\b|\b(?:same|single) listing\b", text):
            return False
        if re.search(r'[.;!?\n]\s*(?:only if|unless|provided that)\b', text):
            return False
        for sentence in re.split(r'[.;!?\n]', text):
            clause = _words(sentence)
            split = re.fullmatch(r'(?:please |you (?:may|can) )?split (.+?) (?:across|between) (?:different |multiple |two )?listings', clause)
            if split and not re.search(r'\b(?:if|unless|except|when|only|provided)\b', split[1]):
                subject = _roots(split[1]) - {'two', 'three', 'four', 'five', 'unit', 'them', 'these', 'those'}
                if not subject or subject <= _roots(' '.join([item.name] + item.musts + item.told)):
                    return True
            if count == 2 and re.fullmatch(r'(?:please )?(?:buy|get|order) one ' + re.escape(_words(item.name)) + r' from each of two listings', clause):
                return True
        return False

'''


def patch(src):
    def edit(old, new):
        nonlocal src
        assert src.count(old) == 1, old
        src = src.replace(old, new)

    def replace_between(first, last, value):
        start = src.index(first)
        edit(src[start:src.index(last, start)], value)

    # Explicitly separate variants may be described using disjoint properties.
    edit('            if twin and _words(twin.name) != _words(item.name)', r'''            if twin and set(item.musts) != set(twin.musts) and re.search(r'\b(?:separate|another|different)\b', self.request, re.I):
                twin = None
            if twin and _words(twin.name) != _words(item.name)''')
    edit('    def order_check(self):', EXPLICIT + '    def order_check(self):')
    # A factual contradiction across variant fields can eliminate all possible
    # goals even when each individual fact appears somewhere in the request.
    edit('                    def supports(n):', '''                    wants = {n: {(_words(k), _words(v)) for m, need in self.needs_now() if m == n for k, _, v in [need.partition(':')] if v} for n in matches}
                    discriminators = {k for k, v in fields if len({b for a, b in set().union(*wants.values()) if a == k}) > 1}
                    compatible = [n for n in matches if all(k not in discriminators or (k, v) in fields for k, v in wants[n])]
                    if not compatible:
                        issues.append(((i,), 0, 'unrelated product ' + i))
                    else:
                        matches = compatible
                    def supports(n):''')
    replace_between('                        wants = [(_words(k), _words(v))', '                    exact = [n for n in matches', '''                        return bool(wants[n]) and (wants[n] <= fields or self.states_needs(i, n))
''')
    replace_between("                pattern = r'\\b(?:buy|get|order|need|want|and|plus)", '            lines = placed[n]', '''                if all(goals[m].qty == 1 for m in peers):
                    requested[n] = self.combined_units(n, peers)
''')
    replace_between("and re.search(r'\\byou (?:may|can) split", ':\n                    splits +=', 'and self.split_allowed(item, requested[n])')
    edit("and len(goals) > 1 and re.search(r'category|aisle|shelf'", "and re.search(r'category|aisle|shelf'")
    edit('elif len(goals) == 1 and len(held) == 1 and units != total:', '''elif len(goals) == 1 and len(held) == 1 and units < total:
                issues.append(((i,), 0, 'unrelated product ' + i))
            elif len(goals) == 1 and len(held) == 1 and units > total:''')
    return src
