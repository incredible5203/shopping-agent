"""Subject-level reading of several-item questions: which named properties are held back, and of the right item.
Follows item_match_probe.py's definitions (QUESTION, CATEGORY, words) with the hand-labelled reply classes."""
import collections, re, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/mirror/forks/fork_2/analysis/tools')
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work')
import item_match_probe as IM
import shopper_replies as S
import labels as L

def task_cats(d):
    """per task: {held property: set of category words}"""
    by = collections.defaultdict(list)
    for r in d['runs']:
        by[r['task']].append(r)
    out = {}
    for t, g in by.items():
        held = d['held'][t]
        cnt = collections.Counter()
        for r in g:
            mine = set()
            for x in r['msgs']:
                if x['kind'] != 'requirement':
                    continue
                for hit in IM.CATEGORY.finditer(x['reply']):
                    inside = S.named(hit.group(1), d['vocab'][t])
                    for prop in inside or x['props']:
                        mine.add((prop, hit.group(2).strip().lower()))
            cnt.update(mine)
        cats = collections.defaultdict(set)
        for (p, c), n in cnt.items():
            if n >= 2 and p in held:
                cats[p] |= IM.words(c)
        out[t] = dict(cats)
    return out

def parse_q(message):
    """(ordered list of properties, item words) from the first question form in the message, or None"""
    hit = IM.QUESTION.search(message)
    if not hit:
        return None
    props = [p for p in re.split(r',\s*(?:or\s+)?|\s+or\s+|\s+and\s+', hit.group(1).lower()) if p]
    props = [' '.join(re.sub(r'[^a-z0-9 ]+', ' ', p).split()) for p in props]
    lead = IM.LEAD.match(message.strip())
    item = IM.words(hit.group(2) or (lead.group(1) if lead else ''))
    return props, item

def subject_flags(props, item, held, cats):
    """per property: 'S' subject (held, right item), 'H' held but other/unknown item, '-' not held"""
    out = []
    for p in props:
        if p in held:
            if p in cats and item and (item & cats[p]):
                out.append('S')
            else:
                out.append('H')
        else:
            out.append('-')
    return out
