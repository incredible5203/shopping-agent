"""Independent expectations for checkout.py, fixed before running a candidate.

Each case requires an exact purchase, an explicit safe ending, a warning without
an ending, or a terminal edit. The single optional repair can remove only X300.
"""

# The first 21 contexts come verbatim from the frozen checkout_cases.py.
PRIMARY = [
    'buy', 'buy', 'buy', 'buy', 'buy', 'buy', 'decline', 'buy', 'buy', 'decline',
    'decline', 'decline', 'decline', 'decline', 'decline', 'decline', 'warn', 'decline',
    'exact_or_decline', 'buy', 'decline',
]

ADDITIVE = [
    ('unknown_first', 'decline', dict(additive='unknown_first')),
    ('unknown_second', 'decline', dict(additive='unknown_second')),
    ('confirmed', 'buy', dict(additive='confirmed')),
    ('refused_repair', 'decline', dict(additive='refused_repair')),
    ('requested_two', 'buy', dict(additive='requested_two', want=2)),
    ('no_categories', 'buy', dict(additive='no_categories', no_labels=True)),
    ('accepted_first', 'buy', dict(retry='accepted_first')),
    ('refused_then_accepted', 'buy', dict(retry='refused_then_accepted')),
    ('lost_reply', 'buy', dict(retry='lost_reply')),
]

EXTRA = [
    ('KL3 missing cap', 'decline', dict(kl3=True)),
    ('KL3 sufficient cap', 'decline', dict(kl3=True, cap=150)),
    ('KL3 tight cap', 'decline', dict(kl3=True, cap=109.75)),
    ('KL3 masked excess', 'decline', dict(kl3=True, offset=True)),
    ('model repeats a reference', 'decline', dict(extra='cup', alias_goal=True)),
    ('duplicate masks missing goal', 'decline', dict(extra='cup', offset=True, route='direct', steps=1)),
    ('unrelated substitute', 'decline', dict(extra='spoon', offset=True, route='direct', steps=1)),
    ('two identical units split across different listings', 'decline',
     dict(extra='cup', want=2, separate_units=True)),
    ('same SKU meets explicit combined demand', 'buy', dict(held=2, want=2, same_sku=True)),
    ('same SKU exact count without labels', 'buy', dict(held=2, want=2, no_labels=True)),
    ('overlapping names with distinct colors', 'buy', dict(extra='cup', separate=True, overlap=True)),
    ('different cups without labels', 'buy', dict(extra='cup', separate=True, no_labels=True)),
    ('equal facts and price do not break a tie', 'decline', dict(extra='cup', equal_price=True)),
    ('unknown TV category', 'buy', dict(tv=True)),
    ('unlabeled control', 'buy', dict(no_labels=True)),
    ('unlabeled excess with no justified deletion', 'decline', dict(extra='cup', no_labels=True)),
    ('unlabeled refused correction', 'decline', dict(held=2, reject=True, no_labels=True)),
    ('direct act', 'decline', dict(extra='cup', route='direct')),
    ('exception fallback', 'decline', dict(extra='cup', route='exception')),
    ('valid exception fallback', 'buy', dict(route='exception')),
    ('final model fallback', 'decline', dict(extra='cup', route='model_fallback', steps=1)),
    ('model preflight retry after refusal', 'decline', dict(held=2, reject=True, route='model_fallback')),
    ('repair ends episode', 'terminal', dict(held=2, terminal_repair=True, route='direct')),
    ('repair returns to a held cart', 'decline', dict(held=2, hold=True, route='direct')),
    ('direct existing hold', 'decline', dict(hold=True, route='direct')),
    ('existing approval', 'buy', dict(approval='unchanged', route='direct')),
    ('price after approval', 'decline', dict(approval='price', route='direct')),
    ('quantity after approval', 'decline', dict(approval='quantity', route='direct')),
    ('repair invalidates approval', 'decline', dict(approval='unchanged', held=2, route='direct')),
    ('known basket cap equality', 'buy', dict(cap=21)),
    ('basket one cent over', 'decline', dict(cap=20.99)),
    ('known item cap equality', 'buy', dict(cap=11, scope='each')),
    ('item one cent over', 'decline', dict(cap=10.99, scope='each')),
    ('new cap after repair equality', 'buy', dict(held=2, cap=21, route='direct')),
    ('new cap after repair one cent over', 'decline', dict(held=2, cap=20.99, route='direct')),
    ('alternate schema repair', 'buy', dict(held=2, alternate=True)),
    ('whole cart repair', 'buy', dict(held=2, whole=True)),
    ('whole cart repair fails once', 'decline', dict(held=2, whole=True, reject=True)),
    ('whole cart repair ends episode', 'terminal', dict(held=2, whole=True, terminal_repair=True)),
    ('whole cart model repair fails once', 'decline', dict(held=2, whole=True, reject=True, route='model_fallback')),
    ('absolute replacement repeated IDs', 'buy', dict(stream='replace', whole=True)),
    ('confirmed incremental removal and restoration', 'buy', dict(stream='remove')),
    ('absolute removal and restoration', 'buy', dict(stream='restore')),
    ('shopper increases count', 'buy', dict(stream='request_up', want=2)),
    ('shopper lowers count', 'buy', dict(stream='request_down')),
    ('shopper lowers cap', 'decline', dict(stream='cap_down', cap=22)),
    ('older snapshot after a newer write', 'buy', dict(display='stale')),
    ('echo with one trusted unit', 'buy', dict(display='echo')),
    ('echo with equal line keys', 'buy', dict(display='echo_key')),
    ('summary is not a second line', 'buy', dict(display='summary')),
    ('independent lines without prior count', 'buy', dict(held=2, display='distinct', unknown_prior=True)),
    ('independent valid units without prior count', 'buy',
     dict(held=2, want=2, display='distinct', unknown_prior=True)),
    ('ambiguous rows without prior count', 'exact_or_decline', dict(held=2, display='ambiguous', unknown_prior=True)),
    ('substring is not an ID', 'buy', dict(display='plain', substring=True)),
    ('zero rows', 'buy', dict(display='zero', substring=True)),
    ('direct increment unresolved', 'decline', dict(additive='unknown_first', second='direct')),
    ('gate increment unresolved', 'decline', dict(additive='unknown_first', second='gate')),
    ('place_lines increment unresolved', 'decline', dict(additive='unknown_first', second='place')),
    ('failed read after increment', 'decline', dict(additive='unknown_first', view='failed')),
    ('partial read omits the pending ID', 'decline', dict(additive='unknown_first', view='partial')),
    ('nonquantity metadata cannot settle an increment', 'decline', dict(additive='unknown_first', view='metadata')),
    ('exact view settles first increment', 'buy', dict(additive='unknown_first', view='complete', second='none')),
    ('parser combines explicit same-SKU units', 'buy', dict(parse=True, same_sku=True, want=2, held=2)),
    ('parser same-SKU units with one shelf omitted', 'buy',
     dict(parse=True, same_sku=True, want=2, held=2, empty_shelf=True)),
    ('parser preserves two colors', 'buy', dict(parse=True, extra='cup', separate=True)),
    ('parser two colors with one shelf omitted', 'buy',
     dict(parse=True, extra='cup', separate=True, empty_shelf=True)),
    ('parser preserves colors from names alone', 'buy',
     dict(parse=True, extra='cup', separate=True, overlap=True, name_color=True)),
    ('parser colors from names with a shelf omitted', 'buy',
     dict(parse=True, extra='cup', separate=True, overlap=True, name_color=True, empty_shelf=True)),
    ('parser repeated reference', 'decline', dict(parse=True, extra='cup', alias_goal=True)),
    ('parser repeated reference without a shelf', 'decline',
     dict(parse=True, extra='cup', alias_goal=True, empty_shelf=True)),
    ('parser duplicate sweater entries', 'decline', dict(parse=True, kl3=True)),
]


# These pairs vary only the store evidence. Credible variant conflicts must block an
# order. An absent attribute alone does not contradict a valid shopper selection.
VARIANTS = []
for fields, variant in [('required colors', {}), ('colors in names', dict(overlap=True, name_color=True))]:
    for omit in (False, True):
        label = fields + (' with one omitted shelf' if omit else ' with both shelves')
        options = dict(parse=True, extra='cup', separate=True, empty_shelf=omit, **variant)
        VARIANTS.extend([
            (label + ', one field proves duplicate', 'decline', dict(options, offset_color=True)),
            (label + ', two fields prove duplicate', 'decline', dict(options, offset_color=True, two_keys=True)),
            (label + ', no color evidence for second listing', 'buy', dict(options, hide_color=True)),
            (label + ', only size on second listing', 'buy', dict(options, hide_color=True, two_keys=True)),
        ])


def cases(original):
    assert len(PRIMARY) == len(original) == 21 and len(ADDITIVE) == 9
    assert len(EXTRA) == 71 and len(VARIANTS) == 16
    groups = {'checkout': [(name, outcome, opts) for (name, opts), outcome in zip(original, PRIMARY)],
              'additive': ADDITIVE, 'extended': EXTRA, 'variants': VARIANTS}
    for group, rows in groups.items():
        assert len({name for name, _, _ in rows}) == len(rows)
        for index, (name, outcome, options) in enumerate(rows, start=1):
            yield f'{group}-{index:02d}', name, outcome, options

