"""Value extraction for firm race replies without a model: align the reply with the most similar firm reply of the same
race that opens with the same 3 words but comes from another task (same sentence frame, other slots); the reply's
unmatched words, minus the property and category words, are the value slot. Validated against the 78 real LLM
readings (check_vw.py)."""
import sys; sys.dont_write_bytecode = True
import re, collections, difflib
W = re.compile(r"[a-z0-9][a-z0-9.\-/'&]*")
STOP = set("the a an of to and or i my me it that this is be on in for with as so but at by from you your".split())
def words(t):
    return [w.strip(".'") for w in W.findall(t.lower())]
def opening(a, n=3):
    return ' '.join(words(a)[:n])
class Frames:
    def __init__(self, rows):
        """rows: (reply, task)"""
        self.by_open = collections.defaultdict(list)
        tasks_of = collections.defaultdict(set)
        for a, t in rows:
            for w in set(words(a)):
                tasks_of[w].add(t)
        self.frame_words = {w for w, ts in tasks_of.items() if len(ts) >= 8}
        seen = set()
        for a, t in rows:
            if (a, t) in seen:
                continue
            seen.add((a, t))
            self.by_open[opening(a)].append((a, t))
    def value(self, a, task, props, category=''):
        wa = words(a)
        cands = [(b, t) for b, t in self.by_open.get(opening(a), []) if t != task and b != a]
        if not cands:
            cands = [(b, t) for k, v in self.by_open.items() for b, t in v if t != task and b != a and k.split()[:2] == opening(a).split()[:2]]
        scored = sorted(((difflib.SequenceMatcher(None, wa, words(b), autojunk=False).ratio(), b) for b, _ in cands), reverse=True)
        drop = set()
        for p in props:
            drop |= set(words(p))
        drop |= set(words(category))
        for cat in re.findall(r"of the ([a-z0-9 ,&'/\-]+?)(?= from| department| that| should| must| to | coming| comes| set| is | has| simply| fails| being| showing| arriving| matching| sorted|,|\.|\?|$)", a.lower()):
            drop |= set(words(cat))
        for score, best in scored:
            if score < 0.5:
                break
            sm = difflib.SequenceMatcher(None, wa, words(best), autojunk=False)
            out = []
            for tag, i1, i2, j1, j2 in sm.get_opcodes():
                if tag in ('replace', 'delete'):
                    out += wa[i1:i2]
            out = [w for w in out if w not in drop and w not in STOP]
            if out:
                return out, score
        return [w for w in wa if w not in drop and w not in STOP and w not in self.frame_words], 0.0

def core(vw, df):
    """The proxy value's most task-specific words: the words of lowest task frequency (ties kept), plus any numbers
    and the unit word right after a number."""
    if not vw:
        return vw
    nums = [w for w in vw if re.match(r'^\d', w)]
    low = min(df.get(w, 0) for w in vw)
    keep = [w for w in vw if df.get(w, 0) == low or w in nums]
    for i, w in enumerate(vw[:-1]):
        if w in nums:
            keep.append(vw[i + 1])
    return [w for w in vw if w in keep]
