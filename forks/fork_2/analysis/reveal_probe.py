"""Within-task probe on race 48: placed orders where the shopper revealed a firm requirement, against those without.

A revealed requirement is a shopper reply that states a firm value ("Set color to burgundy in your search, as that part
is not open for bargaining", "I require ...", "exactly ..."). Listing records returned by detail tools are excluded from
the replies. Every effect is a mean over tasks that have both groups, so task difficulty is held fixed.
Input: the compact race-48 episode directory (22 agents, one JSON per episode, built from public feedback).
Usage: python3 -I reveal_probe.py COMPACT_DIR
"""
import collections, glob, json, re, statistics as st, sys
REVEAL = re.compile(r"(?i)not open for bargaining|\bset [a-z' ]{2,40} (?:of the [a-z' &]+ )?to\b|\bI (?:require|need|insist)\b|\bmust (?:be|have)\b|\bexactly\b")
APPROVE = re.compile(r"(?i)\b(?:ok(?:ay)? to|approve|approval|confirm|go ahead|shall i|should i|proceed|place (?:the|your) order|check ?out)\b")
TOTAL = re.compile(r"(?i)\btotal\b|\d[\d,.]*\s*(?:cents|¢|\$|usd|dollars)")


def within(rs, g, o):
    by = collections.defaultdict(lambda: ([], []))
    for r in rs:
        by[r['task']][0 if g(r) else 1].append(o(r))
    d = [st.mean(a) - st.mean(b) for a, b in by.values() if a and b]
    return {'tasks': len(d), 'effect': round(st.mean(d), 3) if d else None,
            'episodes': [sum(len(a) for a, b in by.values() if a and b), sum(len(b) for a, b in by.values() if a and b)]}


rows = []
for p in glob.glob(sys.argv[1] + '/*.json'):
    e = json.load(open(p))
    tools = e.get('tools') or []
    m = [x for x in e.get('messages') or [] if ' | ' not in x['reply'] and not re.match(r'^[a-z_ ]{2,30}: ', x['reply'])]
    n = len(tools)
    rows.append({'task': e['task_id'], 'pm': e['failure_category'] == 'process_requirement_missed', 'passed': e['passed'],
                 'placed': e['termination_code'] == 'placed_order', 'reveal': any(REVEAL.search(x['reply']) for x in m),
                 'approval_last': any(x['at'] >= n - 4 and APPROVE.search(x['text']) for x in m),
                 'total_last': any(x['at'] >= n - 4 and TOTAL.search(x['text']) for x in m)})
placed = [r for r in rows if r['placed']]
print(json.dumps({
    'placed_orders': len(placed),
    'revealed_vs_not__process_missed': within(placed, lambda r: r['reveal'], lambda r: r['pm']),
    'revealed_vs_not__passed': within(placed, lambda r: r['reveal'], lambda r: r['passed']),
    'approval_message_near_checkout__process_missed': within(placed, lambda r: r['approval_last'], lambda r: r['pm']),
    'total_message_near_checkout__process_missed': within(placed, lambda r: r['total_last'], lambda r: r['pm']),
}, indent=1))
