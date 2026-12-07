"""Public-vs-held-out pass-rate table per engine and axis from p11_heldout.results.json."""
import json, re, collections
R = json.load(open('p11_heldout.results.json'))
def sel(pred):
    return [d for d in R if pred(d)]
def rate(rows, eng):
    rs = [d for d in rows if d['engine'] == eng]
    p = sum(d['cls'] == 'pass' for d in rs); w = sum(d['cls'] == 'WRONG' for d in rs)
    return '%d/%d%s' % (p, len(rs), (' (%d WRONG)' % w) if w else '')
ctrl_v0 = lambda d: d['axis'] == 'W' and d['arm'] == 'control' and d['note'] == 'v0'
lines = []
def row(axis, label, pub, ho):
    lines.append('| %s | %s | %s | %s | %s | %s |' % (axis, label, rate(pub, 'X0'), rate(ho, 'X0'), rate(pub, 'X1'), rate(ho, 'X1')))
for cls, f in (('plain', lambda d: not d['cheapest'] and not d['nofit']), ('cheapest', lambda d: d['cheapest'] and not d['nofit']), ('no-fit', lambda d: d['nofit'])):
    row('W wording', cls, sel(lambda d: d['axis'] == 'W' and d['arm'] == 'control' and f(d)), sel(lambda d: d['axis'] == 'W' and d['arm'] == 'heldout' and f(d)))
for s in ('live_plain', 'T1_key_nocomplete', 'T1_teamgrammar', 'T3_key_complete', 'T2_pages_complete', 'T1_key_nocomplete+cartdesc', 'T1_teamgrammar+cartdesc', 'T3_key_complete+cartdesc', 'T2_pages_complete+cartdesc'):
    for cls, f in (('plain', lambda d: not d['cheapest'] and not d['nofit']), ('cheapest+no-fit', lambda d: d['cheapest'] or d['nofit'])):
        row('T ' + s, cls, sel(lambda d: (ctrl_v0(d) or (d['axis'] == 'W' and d['arm'] == 'control' and d['note'] == 'v0')) and f(d)), sel(lambda d: d['axis'] == 'T' and d['arm'] == s and f(d)))
for m in ('U1_dollars_sign', 'U1_dollars_sign+USD', 'U2_plain_cents', 'U3_dollars_words', 'U3_dollars_words+USD', 'U4_euro', 'U5_credits_strict'):
    row('U money', m, sel(lambda d: d['axis'] == 'U' and d['arm'] == 'control'), sel(lambda d: d['axis'] == 'U' and d['arm'] == m))
live = sel(lambda d: d['axis'] == 'R' and re.fullmatch(r'live-indiff\d', d['arm']))
fresh = sel(lambda d: d['axis'] == 'R' and re.fullmatch(r'fresh-indiff\d', d['arm']))
row('R replies', 'indifference: 6 live (public) vs 8 fresh, labelled', live, fresh)
row('R replies', 'same, X0 unlabelled', sel(lambda d: d['axis'] == 'R' and re.fullmatch(r'live-indiff\d-unlab', d['arm'])), sel(lambda d: d['axis'] == 'R' and re.fullmatch(r'fresh-indiff\d-unlab', d['arm'])))
row('R replies', 'identity confirmation: "Yes." vs 5 fresh', sel(ctrl_v0), sel(lambda d: d['axis'] == 'R' and d['arm'].startswith('fresh-confirm')))
row('ALL', 'held-out wording + T3 + fresh replies', sel(lambda d: d['axis'] == 'ALL' and d['arm'] == 'control'), sel(lambda d: d['axis'] == 'ALL' and d['arm'] == 'heldout'))
row('ALL', 'held-out minus 2 blockers (T1g+cartdesc, fresh indifference)', sel(lambda d: d['axis'] == 'ALL' and d['arm'] == 'control'), sel(lambda d: d['axis'] == 'ALL' and d['arm'] == 'heldout-minus-2-blockers'))
print('| axis | arm / class | X0 public | X0 held-out | X1 public | X1 held-out |')
print('|---|---|---|---|---|---|')
print('\n'.join(lines))
print()
print('wrong purchases in all %d p11 runs: %d' % (len(R), sum(d['cls'] == 'WRONG' for d in R)))
print('message-limit exceeded: %d, step limit exceeded: %d, exceptions: %d' % (sum(d['limit_hit'] for d in R), sum(d['over_steps'] for d in R), sum(bool(d['exc']) for d in R)))
