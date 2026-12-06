"""Shared hidden-need catalogues (pure data; used by the X0 and X1 probes).

Three in-budget, in-stock webcams A<B<C by price (1500/1900/2400, budget 3000); only B meets the hidden need.
`loc` says where the distinguishing property lives: product `facts`, variant `options`, variant
`attributes` sub-dict, or the title only. Every catalogue also carries a uniform fact `condition: new`.
"""
import copy
PRICES = {'A': 1500, 'B': 1900, 'C': 2400}
LOCS = {
    # loc: (field shown to shopper, values A/B/C, hidden value, stated-need phrase)
    'facts':   ('microphone',   ('none', 'built-in', 'none'), 'built-in', 'with a built-in microphone'),
    'options': ('options',      ('black', 'white', 'grey'),   'white',    'in white'),
    'vattr':   ('cable_length', ('1.5m', '3m', '2m'),         '3m',       'with a 3m cable'),
    'title':   ('microphone',   None,                         'built-in microphone', 'with a built-in microphone'),
}
TITLES = {'A': 'Webcam HD 1080p USB', 'B': 'Webcam HD 1080p USB with built-in microphone', 'C': 'Webcam HD 1080p USB autofocus'}

def catalogue(loc, *, id_key='product_id', extra=None):
    """extra: {field: (vA, vB, vC)} additional product-level facts (for two-property cases)."""
    field, vals, hidden, _ = LOCS[loc]
    out = []
    for i, k in enumerate('ABC'):
        facts = {'condition': 'new'}
        var = {'sku': 'w%s-a' % k.lower(), 'price': PRICES[k], 'currency': 'PHP', 'in_stock': True, 'options': 'black'}
        title = 'Webcam %s 1080p USB' % {'A': 'HD', 'B': 'Pro', 'C': 'Studio'}[k]
        if loc == 'facts': facts[field] = vals[i]
        elif loc == 'options': var['options'] = vals[i]
        elif loc == 'vattr': var['attributes'] = {field: vals[i]}
        elif loc == 'title': title = TITLES[k]
        for f, v in (extra or {}).items(): facts[f] = v[i]
        out.append({id_key: 'w' + k.lower(), 'title': title, 'brand': 'Acme', 'facts': facts, 'variants': [var]})
    return out

def hidden(loc):
    field, _, value, _ = LOCS[loc]
    return {('title:' + field) if loc == 'title' else field: value}

def stated(loc):
    field, _, value, phrase = LOCS[loc]
    if loc == 'title':
        return {'field': '@title', 'op': 'contains', 'value': value, 'quote': phrase}
    return {'field': field, 'op': 'eq', 'value': value, 'quote': phrase}
