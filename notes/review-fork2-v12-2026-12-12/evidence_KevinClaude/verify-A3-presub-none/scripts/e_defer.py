import collections, json, re
reps = json.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-A3-presub-none/out/all_replies.json'))
print('replies', len(reps), collections.Counter(r for r, _ in reps))
DEFER = re.compile(r"\b(hold off|hold on a (sec|second|minute|moment)|wait (a|until|till|for)|not (just )?yet|let me (think|check|ask|get back)|i'?ll (get back|come back|let you know|think)|give me (a|some) (minute|moment|sec|second|time)|need (to|more time to) (think|check|ask|decide)|don'?t (order|buy|place|check ?out|purchase) (it |that |them |anything )?(yet|until|just yet)|before you (order|buy|place)|check with (my|her|his)|sleep on it|later)\b", re.I)
CONSENT = re.compile(r"^\W*(yes|yeah|yep|sure|go ahead|go for it|please do|do it|sounds good|that'?s fine|okay|ok|fine by me|approved?)\b|\b(go ahead|go for it|place (the|my|that) order|you can order|please order|buy (it|them)|order (it|them))\b", re.I)
REFUSE = re.compile(r"^\W*(no|nope|nah)\b(?!\s+(bother|matter|preference|fuss|idea|worries|need))|\b(don'?t|do not|please don'?t) (order|buy|place|check ?out|purchase|go ahead)\b|\bcancel\b", re.I)
c = collections.Counter(); ex = collections.defaultdict(collections.Counter)
for r, t in reps:
    for name, rx in [('defer', DEFER), ('consent', CONSENT), ('refuse', REFUSE)]:
        if rx.search(t):
            c[(r, name)] += 1
            ex[name][t[:150]] += 1
print(dict(c))
for name in ex:
    print('==', name, 'distinct', len(ex[name]))
    for t, v in ex[name].most_common(40):
        print('   ', v, t)
