"""Synthetic cost model: query strategies x store search engines x request logic.

Not a measurement of any miner or live store. Catalogue, engines and the shared
row-screening/opening policy are deliberately simple and identical across
strategies, so differences come only from query choice and mode knowledge.
"""
import math
import random
import statistics
import sys
from collections import defaultdict

NOUNS = ["shirt", "lamp", "bag", "mug", "chair", "jacket", "kettle", "desk"]
ATTRS = {
    "color": ["red", "blue", "green", "black", "white", "grey", "navy", "beige", "pink", "olive", "teal", "brown"],
    "material": ["cotton", "linen", "wool", "leather", "canvas", "steel", "glass", "bamboo", "oak", "nylon"],
    "style": ["slim", "classic", "vintage", "modern", "compact", "oversized", "rustic", "minimal"],
}
VALUE_ATTR = {v: a for a, vs in ATTRS.items() for v in vs}
N_LIST, PAGE, REACH, BUDGET = 1500, 5, 50, 16
TITLE_P, VARIANT_P = 0.55, 0.12


def make_catalogue(rng):
    ids = rng.sample(range(10000, 99999), N_LIST)
    cat = []
    for i in ids:
        noun = rng.choice(NOUNS)
        attrs = {a: rng.choice(vs) for a, vs in ATTRS.items()}
        cat.append(make_listing(rng, i, noun, attrs))
    return cat


def make_listing(rng, i, noun, attrs):
    spelled = {a: (v + "x" if rng.random() < VARIANT_P else v) for a, v in attrs.items()}  # plain synonym/spelling
    title = {noun, "b%d" % rng.randrange(25)} | {w for w in spelled.values() if rng.random() < TITLE_P}
    return {"id": i, "noun": noun, "attrs": attrs, "title": title, "index": title | set(spelled.values()),
            "price": rng.randint(800, 9000)}


def make_task(rng, cat, kind):
    noun = rng.choice(NOUNS)
    c1, c2 = rng.sample(ATTRS["color"], 2)
    m1, m2 = rng.sample(ATTRS["material"], 2)
    if kind == "T1 one value":
        branches, excl, cheapest = [{"color": {c1}}], set(), False
    elif kind == "T2 two values":
        branches, excl, cheapest = [{"color": {c1}, "material": {m1}}], set(), False
    elif kind == "T3 same-field OR":
        branches, excl, cheapest = [{"color": {c1, c2}, "material": {m1}}], set(), False
    elif kind == "T4 NOT value":
        branches, excl, cheapest = [{"color": {c1}}], {m1}, False
    elif kind == "T5 cheapest":
        branches, excl, cheapest = [{"color": {c1}}], set(), True
    else:  # T6 grouped OR
        branches, excl, cheapest = [{"color": {c1}, "material": {m1}}, {"color": {c2}, "material": {m2}}], set(), False
    task = {"noun": noun, "branches": branches, "excl": excl, "cheapest": cheapest}
    fits = [x for x in cat if fits_task(x, task)]
    want = rng.randint(1, 3)
    while len(fits) < want:  # plant a few fits so every task is satisfiable
        b = rng.choice(branches)
        attrs = {a: rng.choice(vs) for a, vs in ATTRS.items()}
        for a, allowed in b.items():
            attrs[a] = rng.choice(sorted(allowed))
        while attrs["material"] in excl:
            attrs["material"] = rng.choice(ATTRS["material"])
        k = rng.randrange(len(cat))
        cat[k] = make_listing(rng, cat[k]["id"], noun, attrs)
        fits = [x for x in cat if fits_task(x, task)]
    return task


def fits_task(x, t):
    if x["noun"] != t["noun"] or set(x["attrs"].values()) & t["excl"]:
        return False
    return any(all(x["attrs"][a] in allowed for a, allowed in b.items()) for b in t["branches"])


class Store:
    def __init__(self, cat, engine):
        self.cat = sorted(cat, key=lambda x: x["id"])
        self.engine = engine
        self.df = defaultdict(int)
        for x in cat:
            for w in x["index"]:
                self.df[w] += 1

    def search(self, words):
        words = [w for w in dict.fromkeys(words) if w]
        if self.engine == "AND/id":
            hits = [x for x in self.cat if all(w in x["index"] for w in words)]
        elif self.engine == "OR-union/id":
            hits = [x for x in self.cat if any(w in x["index"] for w in words)]
        else:  # ranked BM25-like: OR retrieval, more/rarer matched words rank higher
            idf = {w: math.log(N_LIST / (1 + self.df[w])) for w in words}
            scored = [(sum(idf[w] for w in words if w in x["index"]), x) for x in self.cat]
            hits = [x for s, x in sorted((p for p in scored if p[0] > 0), key=lambda p: (-p[0], p[1]["id"]))]
        return hits[:REACH], len(hits)


class Agent:
    def __init__(self, store, task):
        self.s, self.t = store, task
        self.steps, self.rows, self.opened, self.found = 0, {}, set(), None
        self.counts, self.sorted_pages, self.paged, self.first_ids = {}, {}, set(), {}

    def left(self):
        return BUDGET - self.steps

    def screen(self, x):
        """Row-only screen: title words only; returns -1 reject, else visible required-value count."""
        if self.t["noun"] not in x["title"] or x["title"] & self.t["excl"]:
            return -1
        best = -1
        for b in self.t["branches"]:
            ok, seen = True, 0
            for a, allowed in b.items():
                shown = [w for w in x["title"] if VALUE_ATTR.get(w) == a]
                if shown and not any(w in allowed for w in shown):
                    ok = False
                seen += any(w in allowed for w in shown)
            if ok:
                best = max(best, seen)
        return best

    def need(self, x):
        return max(len(b) for b in self.t["branches"])

    def open(self, x):
        if x["id"] in self.opened or self.left() <= 0:
            return False
        self.steps += 1
        self.opened.add(x["id"])
        if fits_task(x, self.t):
            self.found = x if self.found is None or x["price"] < self.found["price"] else self.found
            return True
        return False

    def read(self, words, pages, open_strong=True):
        """Read up to `pages` pages of one query; open fully visible candidates as they appear."""
        hits, total = self.s.search(words)
        key = tuple(sorted(set(words)))
        self.counts[key] = total
        ids = [x["id"] for x in hits[:PAGE]]
        self.first_ids.setdefault(key, ids)
        if len(ids) >= 3:
            self.sorted_pages[key] = ids == sorted(ids)
        for p in range(pages):
            if self.left() <= 0 or p * PAGE >= len(hits):
                break
            if (key, p) in self.paged:  # same search page already read: no new step
                continue
            self.paged.add((key, p))
            self.steps += 1
            for x in hits[p * PAGE:(p + 1) * PAGE]:
                self.rows[x["id"]] = x
                if open_strong and not self.t["cheapest"] and self.screen(x) >= self.need(x):
                    if self.open(x):
                        return total
        return total

    def finish_weak(self):
        cands = [x for x in self.rows.values() if x["id"] not in self.opened and self.screen(x) >= 0]
        key = (lambda x: x["price"]) if self.t["cheapest"] else (lambda x: -self.screen(x))
        for x in sorted(cands, key=key):
            if self.found is not None and not self.t["cheapest"]:
                return
            if self.left() <= 0:
                return
            if self.open(x) and self.t["cheapest"]:
                return  # ascending price over the covered set: first fit is the covered cheapest

    # --- request-to-literal helpers -------------------------------------------------
    def branch_values(self, b, rare_first=True):
        vals = [v for allowed in b.values() for v in sorted(allowed)]
        return sorted(vals, key=lambda v: self.s.df[v]) if rare_first else vals

    def query_branches(self, cap=4):
        out = []
        for b in self.t["branches"]:
            combos = [{}]
            for a, allowed in b.items():
                combos = [dict(c, **{a: v}) for c in combos for v in sorted(allowed)]
            out += combos
        return [{a: {v} for a, v in c.items()} for c in out[:cap]]

    def done(self):
        return self.found is not None and not self.t["cheapest"]


def plan_flat(ag, include_not):
    words = [ag.t["noun"]] + [v for b in ag.t["branches"] for v in ag.branch_values(b, False)]
    if include_not:
        words += sorted(ag.t["excl"])
    while words and not ag.done() and ag.left() > 0:
        total = ag.read(words, 3)
        if total or len(words) == 1:
            break
        words = words[:-1]  # empty: drop the last word
    ag.finish_weak()


def ladder_branch(ag, b, pages):
    """Look at one page first; narrow while the count exceeds the reachable rows; then read the chosen query."""
    vals = ag.branch_values(b)
    words = [ag.t["noun"], vals[0]]
    total = ag.read(words, 1)
    if ag.done():
        return
    if total == 0:
        ag.read([ag.t["noun"]], pages)
        return
    for v in vals[1:]:
        if total <= REACH or ag.done():
            break
        words = words + [v]
        total = ag.read(words, 1)
        if total == 0:  # narrowed to nothing: step back to the last non-empty query
            words = words[:-1]
            break
    if not ag.done():
        ag.read(words, pages)


def plan_split(ag):
    for b in ag.query_branches():
        if ag.done() or ag.left() <= 0:
            break
        ladder_branch(ag, b, 10 if ag.t["cheapest"] else 3)
    ag.finish_weak()


def mode_plan(ag, mode):
    for b in ag.query_branches():
        if ag.done() or ag.left() <= 0:
            break
        vals = ag.branch_values(b)
        if mode == "AND":
            ladder_branch(ag, b, 10)
        elif mode == "OR-union":  # one rare value word alone, read to its end, then the next
            for v in vals:
                ag.read([v], 10)
                if ag.done() or ag.left() <= 0:
                    break
        else:  # ranked: noun plus every positive value of the branch
            ag.read([ag.t["noun"]] + vals, 4)
    ag.finish_weak()


def infer(ag):
    """Ranked first page of a multi-word query -> ranked (count pairs say nothing about order).
    Otherwise a subset pair with counts: fewer rows when a word is added -> AND; more rows -> OR-union."""
    counts = ag.counts
    if any(len(k) >= 2 and not ok for k, ok in ag.sorted_pages.items()):
        return "ranked"
    for small, n1 in counts.items():
        for big, n2 in counts.items():
            if set(small) < set(big) and n1 and n2:
                if n2 < n1:
                    return "AND"
                if n2 > n1:
                    a, b = ag.first_ids.get(big, []), ag.first_ids.get(small, [])
                    at = min(len(a), len(b))
                    # id-ordered union lists lower ids first; a ranked OR lists the both-word rows first
                    return "OR-union" if at and all(a[i] <= b[i] for i in range(at)) else "ranked"
    return None


def plan_active(ag):
    """Claims-like: first query of up to three words, then one extra single-word probe step."""
    b = ag.query_branches()[0]
    first = [ag.t["noun"]] + ag.branch_values(b, False)[:2]
    ag.read(first, 1)
    if ag.done():
        return
    probe = ag.branch_values(b)[0]
    ag.read([probe], 1, open_strong=True)  # costs one page step; its rows are kept
    mode = infer(ag)
    if ag.done():
        return
    if mode is None:
        plan_split(ag)
    else:
        mode_plan(ag, mode)


def plan_passive(ag):
    """Split/ladder, switching plan only when its own subset query pairs reveal a mode."""
    for b in ag.query_branches():
        if ag.done() or ag.left() <= 0:
            break
        vals = ag.branch_values(b)
        total = ag.read([ag.t["noun"], vals[0]], 1)
        if ag.done():
            break
        mode = infer(ag)
        if mode is None and total > REACH:  # cannot be covered as asked: one conditional probe
            ag.read([vals[0]], 1)
            mode = infer(ag)
        if mode in ("OR-union", "ranked"):
            mode_plan(ag, mode)
            return
        ladder_branch(ag, b, 10 if ag.t["cheapest"] else 3)
    ag.finish_weak()


def plan_current(ag):
    """Our code fallback today: the item noun alone, then (refinement) one request value as the whole query."""
    ag.read([ag.t["noun"]], 10 if ag.t["cheapest"] else 3)
    for b in ag.t["branches"]:
        for v in ag.branch_values(b)[:2]:
            if ag.done() or ag.left() <= 0:
                break
            ag.read([v], 3)
    ag.finish_weak()


def plan_prior(ag, prior):
    """Build-time prior from the previous race, verified by the episode's own subset pairs (no extra probe)."""
    mode_plan_checked(ag, prior)


def mode_plan_checked(ag, prior):
    for b in ag.query_branches():
        if ag.done() or ag.left() <= 0:
            break
        vals = ag.branch_values(b)
        if prior == "OR-union":
            # useful under OR-union; its count paired with the next query also tests the prior
            ag.read([vals[0]], 3)
            if ag.done():
                break
            ag.read([ag.t["noun"], vals[0]], 1)
            seen = infer(ag)
            if seen == "ranked":
                mode_plan(ag, "ranked")
                return
            if seen == "AND":
                ladder_branch(ag, b, 10)
            elif not ag.done():
                ag.read([vals[0]], 10)
        else:  # AND prior: the ladder itself tests it
            ladder_branch(ag, b, 10)
            seen = infer(ag)
            if seen in ("OR-union", "ranked") and not ag.done():
                mode_plan(ag, seen)
                return
    ag.finish_weak()


def plan_oracle(ag):
    mode = {"AND/id": "AND", "OR-union/id": "OR-union", "ranked": "ranked"}[ag.s.engine]
    mode_plan(ag, mode)


STRATEGIES = {
    "N  current noun-first": plan_current,
    "F0 flat + NOT words": lambda ag: plan_flat(ag, True),
    "F1 flat positive": lambda ag: plan_flat(ag, False),
    "S  split ladder": plan_split,
    "P  conditional probe": plan_passive,
    "C  active probe": plan_active,
    "R1 prior=AND, check": lambda ag: plan_prior(ag, "AND"),
    "R2 prior=OR, check": lambda ag: plan_prior(ag, "OR-union"),
    "D  declared mode": plan_oracle,
}
ENGINES = ["AND/id", "OR-union/id", "ranked"]
KINDS = ["T1 one value", "T2 two values", "T3 same-field OR", "T4 NOT value", "T5 cheapest", "T6 grouped OR"]


def run(trials, seed):
    rng = random.Random(seed)
    res = defaultdict(list)
    for _ in range(trials):
        for kind in KINDS:
            cat = make_catalogue(rng)
            task = make_task(rng, cat, kind)
            truth = min((x for x in cat if fits_task(x, task)), key=lambda x: x["price"])
            for eng in ENGINES:
                store = Store(cat, eng)
                for name, plan in STRATEGIES.items():
                    ag = Agent(store, task)
                    plan(ag)
                    ok = ag.found is not None and (not task["cheapest"] or ag.found["id"] == truth["id"])
                    res[(kind, eng, name)].append((ok, ag.steps))
    return res


def main():
    global BUDGET
    trials = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    BUDGET = int(sys.argv[2]) if len(sys.argv) > 2 else BUDGET
    res = run(trials, 7)
    for eng in ENGINES:
        print(f"\n## engine {eng}  (success %, mean steps on success; budget {BUDGET}, page {PAGE}, reach {REACH})")
        print("strategy".ljust(22) + "".join(k.split()[0].ljust(12) for k in KINDS) + "mean")
        for name in STRATEGIES:
            cells, rates = [], []
            for kind in KINDS:
                xs = res[(kind, eng, name)]
                rate = 100 * sum(o for o, _ in xs) / len(xs)
                st = [s for o, s in xs if o]
                rates.append(rate)
                cells.append(f"{rate:3.0f}%/{statistics.mean(st) if st else 0:4.1f}".ljust(12))
            print(name.ljust(22) + "".join(cells) + f"{statistics.mean(rates):3.0f}%")
    print("\nOverall mean success across the three engines:")
    for name in STRATEGIES:
        xs = [o for (k, e, n), v in res.items() if n == name for o, _ in v]
        print(f"  {name.ljust(22)} {100 * sum(xs) / len(xs):5.1f}%")


if __name__ == "__main__":
    main()
