"""R7 reply-form classification (method level): X0 _reply_polarity / X1 sentence_vote, reviewed vs current.
True = approval/yes, False = no, None = unresolved. Also X0's new condition-ledger trigger (_conditional_statement)."""
from common7 import X0, X1, old_path, load

FORMS = ['Yes.', 'Not a problem, go ahead', 'No problem, but please hurry', 'Yes, please proceed.', 'Okay, buy it.', 'Yes, go ahead.', 'Sure, go ahead.',
         'Go ahead.', 'Yes, that works for me.', "Yes, that's fine.", 'Yes! Go ahead.', 'Yep, buy it.', 'OK, buy it.', 'Yes, I confirm.', 'Sounds good, go ahead.',
         'Yes please, go ahead and buy it.', "Yes, that's within my budget.", 'Absolutely.', 'Yes, buy it.', "Yeah, that's the one.", 'Yes, please proceed with the purchase.']
HIDDEN = ['LED, please.', 'It must be LED.', 'I need an LED bulb.', 'LED, not halogen.', 'LED, but nothing too bright.', 'No preference, I just need it to work.',
          "LED. I'd also prefer a USB power source.", "LED only, I don't want halogen."]

if __name__ == '__main__':
    x0o, x0n, x1o, x1n = load(old_path('x0')), load(X0), load(old_path('x1')), load(X1)
    print('%-42s %-6s %-6s | %-6s %-6s' % ('approval reply', 'X0 v3', 'X0 v4', 'X1 v1', 'X1 v2'))
    n = {'x0': 0, 'x1': 0}
    for f in FORMS:
        a, b, c, d = x0o._reply_polarity(f), x0n._reply_polarity(f), x1o.sentence_vote(f), x1n.sentence_vote(f)
        n['x0'] += b is True; n['x1'] += d is True
        print('%-42r %-6s %-6s | %-6s %-6s' % (f, a, b, c, d))
    print('accepted as approval: X0 v4 %d/%d, X1 v2 %d/%d' % (n['x0'], len(FORMS), n['x1'], len(FORMS)))
    print('--- X0 v4 condition-ledger trigger on hidden-need answers (_conditional_statement and polarity None)')
    for h in HIDDEN:
        print('%-42r conditional=%s polarity=%s' % (h, x0n._conditional_statement(h), x0n._reply_polarity(h)))
