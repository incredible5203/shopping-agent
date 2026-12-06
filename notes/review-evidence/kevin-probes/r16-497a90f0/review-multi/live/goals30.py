"""Faithful minimal encodings of all 30 real qualifying goal_texts (raw/win/problems.json).
Field names are plausible observed-fact names (the live facts dict uses free-text keys, e.g. 'material').
Each quote is asserted verbatim in its goal."""
import re
from live_h import GOALS, listing

CHEAP = 'the cheapest one gets the lead role'
# idx: (kind, item_quote, [(field, op, value, unit, quote)], search)
SPEC = {
 0: ('router', 'Routers', [('input voltage', 'eq', '5V', None, 'the input voltage has to read 5V')], 'router'),
 1: ('cola', 'a cola', [('dietary need', 'eq', 'halal', None, "it's got to be halal")], 'cola'),
 2: ('multipacks and sharing bags', 'multipacks and sharing bags', [('packaging type', 'eq', 'plastic bottles', None, 'the packaging type should be plastic bottles')], 'multipack'),
 3: ('dining room set', 'a dining room set', [('table feature', 'eq', 'bench seating', None, 'with bench seating as the table feature')], 'dining room set'),
 4: ('prescription glasses', 'prescription glasses', [('frame', 'eq', 'rimless', None, 'with a rimless frame')], 'prescription glasses'),
 5: ("men's sneakers", "men's sneakers", [('toe style', 'eq', 'round toe', None, 'the toe style must be round toe')], 'sneakers'),
 6: ('cola', 'a cola', [('pack type', 'eq', 'single pack', None, "it's the single pack type I want")], 'cola'),
 7: ('sweatshirt or hoodie', 'a sweatshirt or hoodie', [('material', 'eq', '100% cotton', None, 'the material must be 100% cotton')], 'hoodie'),
 8: ('maternity bottoms', 'maternity bottoms', [('occasion', 'eq', 'formal', None, 'for a formal occasion')], 'maternity bottoms'),
 9: ('dining room set', 'Dining room sets', [('material', 'eq', 'plastic', None, "the material's got to be plastic")], 'dining room set'),
 10: ('lollipops & hard candy', 'lollipops & hard candy', [('packaging type', 'eq', 'jar', None, 'the packaging type should be a jar')], 'lollipop'),
 11: ('dress', 'dresses & jumpsuits', [('style', 'eq', 'elegant', None, "the style's got to be elegant")], 'dress'),
 12: ('shirt', 'Shirts', [('collar', 'eq', 'square neck', None, "the collar's got to be a square neck")], 'shirt'),
 13: ('smart TV', 'a smart TV', [('screen size', 'ge', 43, 'inches', 'the screen has to measure 43 inches or bigger')], 'smart tv'),
 14: ("men's sneakers", "men's sneakers", [('style', 'eq', 'walking shoes', None, 'in the walking shoes style'), ('color', 'ne', 'black', None, 'Cross off anything with color black')], 'sneakers'),
 15: ('router', 'a router', [('input voltage', 'eq', '5v', None, "the input voltage's got to read 5v"), ('plug type', 'ne', '2 pin', None, 'Cross off anything with plug type 2 pin')], 'router'),
 16: ('dining room set', 'dining room sets', [('table base', 'eq', 'solid', None, 'the table base is solid')], 'dining room set'),
 17: ('cola', 'a sugar free cola', [('dietary need', 'eq', 'sugar free', None, 'the dietary need on it is sugar free')], 'cola'),
 18: ('shirt', 'a shirt', [('fabric', 'eq', 'polyester', None, "it's got to be polyester")], 'shirt'),
 19: ('fall/winter footwear', 'the fall/winter footwear range', [('pattern', 'eq', 'embroidery', None, "the pattern's got to be embroidery"), ('material', 'ne', 'leather', None, 'Cross off anything with material leather')], 'footwear'),
 20: ("women's sweater or cardigan", "women's sweaters and cardigans", [('fit', 'eq', 'regular', None, 'in a regular fit')], 'sweater'),
 21: ('sweatshirt or hoodie', 'sweatshirts and hoodies', [('size', 'eq', 'large', None, 'the size is large'), ('sleeve length', 'ne', 'short', None, 'Cross off anything with sleeve length short')], 'hoodie'),
 22: ("women's sweater or cardigan", "a brown women's sweater or cardigan", [('colour', 'eq', 'brown', None, 'Brown is the colour that counts here')], 'sweater'),
 23: ('sweatshirt or hoodie', 'a sweatshirt or hoodie', [('color', 'eq', 'blue', None, 'a sweatshirt or hoodie in blue')], 'hoodie'),
 24: ('mary janes', 'mary janes', [('color', 'eq', 'brown', None, 'mary janes in brown'), ('material', 'ne', 'leather', None, 'Cross off anything with material leather')], 'mary janes'),
 25: ('jam or marmalade', 'a jam or marmalade', [('pack type', 'eq', 'large serve', None, 'in the large serve pack type')], 'jam'),
 26: ('shirt', 'a shirt', [('style', 'eq', 'basic', None, 'a shirt in a basic style')], 'shirt'),
 27: ("women's sweater or cardigan", "a women's sweater or cardigan", [('material', 'eq', 'polyester', None, "it's got to be polyester")], 'sweater'),
 28: ('fall/winter footwear', 'Fall/winter footwear', [('closure', 'eq', 'slip-on', None, "I'll take slip-on only")], 'footwear'),
 29: ('prescription glasses', 'a pair of prescription glasses', [('power range', 'eq', '+/- 6.00', None, 'the power lenses go up to +/- 6.00'), ('lens color', 'one_of', ['clear', 'multicolor'], None, "it's clear or multicolor, nothing else")], 'prescription glasses'),
}

def budget_of(text):
    m = re.search(r'(\d+) US cents', text)
    sent = [s for s in re.split(r'(?<=[.!?])\s+', text) if m.group(0) in s][0].rstrip('.')
    return int(m.group(1)), sent

def cheapest_quote(text):
    return CHEAP if CHEAP in text else None

def contract(idx, acts, *, budget_quote=None, strict=False, complete=True):
    text = GOALS[idx]['goal_text']; kind, iq, preds, _ = SPEC[idx]
    assert iq in text, (idx, iq)
    value, sent = budget_of(text)
    bq = budget_quote or sent
    assert bq in text, (idx, bq)
    ps = []
    for n, (field, op, val, unit, quote) in enumerate(preds):
        assert quote in text, (idx, quote)
        ps.append({'key': 'p%d' % (n + 1), 'item': '1', 'field': field, 'op': op, 'value': val, 'unit': unit, 'hard': True, 'quote': quote})
    cq = cheapest_quote(text)
    obj = {'mode': 'lexicographic', 'scope': 'item', 'criteria': [{'field': '@price', 'direction': 'min'}], 'quote': cq} if cq else {'mode': 'none', 'scope': 'item', 'criteria': []}
    c = {'complete': complete, 'unresolved': [] if complete else ['narrative context not mapped to any tool'],
         'items': [{'key': '1', 'kind': kind, 'quote': iq, 'quantity': 1, 'generic': False}], 'predicates': ps,
         'budget': {'value': value, 'unit': 'US cents', 'quote': bq, 'strict': strict}, 'same_seller': None,
         'question_limit': {'value': 3, 'quote': 'Total of 3 messages from your side, no more'},
         'objective': obj, 'duties': [], 'clarifications': [], 'requires_quote': False, 'actions': acts}
    return c

def catalog(idx):
    """One fitting in-stock listing under budget, one decoy failing the first predicate, one over budget."""
    text = GOALS[idx]['goal_text']; kind, iq, preds, search = SPEC[idx]
    value, _ = budget_of(text)
    good = {}; bad = {}
    for field, op, val, unit, quote in preds:
        if op == 'eq':
            good[field] = val; bad[field] = 'other'
        elif op == 'ne':
            good[field] = 'grey' if field == 'color' else 'other'; bad[field] = val
        elif op == 'ge':
            good[field] = str(val + 7) + ' inches'; bad[field] = str(val - 11) + ' inches'
        elif op == 'one_of':
            good[field] = val[0]; bad[field] = 'tinted'
    name = search.title() + ' ' + kind
    p1 = max(1, value - max(1, value // 10))
    return [listing('p-a1', name + ' A', kind.title(), p1, True, **good),
            listing('p-b2', name + ' B', kind.title(), max(1, value // 2), True, **bad),
            listing('p-c3', name + ' C', kind.title(), value + 5, True, **good)]
