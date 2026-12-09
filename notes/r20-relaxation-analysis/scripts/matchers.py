import sys, json, re
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from load import *
from bought import REC
SPEC = json.load(open(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), '..', 'task-structure.json')))
NEG = {'not', 'no', 'non', 'without', 'free', 'faux', 'anti', 'except'}
def stem(w):
    w = w.lower()
    for suf in ('ed', 'ery', 'ing', 'ies', 'es', 's', 'y'):
        if len(w) > 4 and w.endswith(suf): return w[:-len(suf)]
    return w
def words(s): return re.findall(r"[a-z0-9]+(?:\.[0-9]+)?", str(s).lower())
def plural_fold(ws): return [w[:-1] if len(w) > 3 and w.endswith('s') and not w.endswith('ss') else w for w in ws]
def keyfold(k): return ' '.join(words(k.replace('_', ' ')))
def variants(facts, field):
    f = keyfold(field)
    return {k: v for k, v in (facts or {}).items() if keyfold(k) == f}
def x0_strict(facts, field, op, value):
    """Approximation of X0 R1: one agreed value for the field label; eq = equal folded words; contains = word containment."""
    var = variants(facts, field)
    if not var or len({json.dumps(v) for v in var.values()}) != 1: return None
    actual = list(var.values())[0]
    a, n = plural_fold(words(actual)), plural_fold(words(value))
    if op == 'eq': return a == n if a and n else None
    if op == 'contains': return set(n) <= set(a) and not ((set(a) - set(n)) & NEG)
    return None
def items(v):
    return [x.strip() for x in re.split(r'[,;/|]|\band\b', str(v)) if x.strip()]
def prov(facts, field, op, value):
    """Provenance-checked: the value occurs as a whole item (comma/slash list) or whole-word phrase, stem-folded, in some
    variant of the named field; no negation marker in that item; variants are a union (any item may carry it)."""
    var = variants(facts, field)
    if not var: return None
    n = [stem(w) for w in words(value)]
    for v in var.values():
        for it in items(v):
            a = [stem(w) for w in words(it)]
            if not a: continue
            joined = ' ' + ' '.join(a) + ' '
            if (' ' + ' '.join(n) + ' ') in joined and not (set(a) - set(n)) & NEG:
                return True
    return False
def loose(rec, field, op, value):
    text = ' '.join([str(rec.get('name')), str(rec.get('about_text'))] + [f'{k} {v}' for k, v in (rec.get('facts') or {}).items()])
    return set(stem(w) for w in words(value)) <= set(stem(w) for w in words(text))
rows = []
for t, s in SPEC.items():
    if not s['req'] or s['req'][0][1] not in ('eq', 'contains'): continue
    field, op, value = s['req'][0]
    for label, ids in (('accepted', s.get('accepted', [])), ('rejected_rnm', s.get('rejected', [])), ('not_best(eligible)', s.get('rejected_not_best', [])), ('needs_not_found', s.get('rejected_needs', []))):
        for i in ids:
            r = REC.get(i, {})
            aisle_ok = (r.get('aisle_name') or '').lower().rstrip('s') == s['aisle'].lower().rstrip('s')
            rows.append((t, label, i, aisle_ok, x0_strict(r.get('facts'), field, op, value), prov(r.get('facts'), field, op, value), loose(r, field, op, value), json.dumps({k: v for k, v in variants(r.get('facts'), field).items()})[:90]))
if __name__ == "__main__":
  for r in rows: print(r)
summ = collections.Counter()
for t, label, i, a, x, p, l, _ in rows:
    summ[(label, 'aisle', a)] += 1; summ[(label, 'x0', x)] += 1; summ[(label, 'prov', p)] += 1; summ[(label, 'loose', l)] += 1
if __name__ == "__main__":
  for k in sorted(summ, key=str): print(k, summ[k])
