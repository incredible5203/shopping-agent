import collections, json, pickle, re, sys
D = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-A3-presub-none/out/eps_mine.pkl', 'rb'))
rows = D['rows']
def text(s):
    t = s.get('msg')
    if not t:
        t = ' '.join(str(v) for v in s['args'].values() if isinstance(v, str))
    return t or ''
# my own approval reading: the message asks leave to order/buy/checkout, or asks the shopper to approve/confirm the order/basket/cart/picks
APPROVE = re.compile(
    r"\b(shall|should|may|can|could) i\b[^?.]{0,60}\b(order|check ?out|place|purchase|buy|proceed|go ahead|finali[sz]e|complete)\b"
    r"|\b(ok(ay)?|alright|all right|fine|happy|good)\b[^?.]{0,30}\b(to|if i|for me to)\b[^?.]{0,30}\b(order|check ?out|place|purchase|buy|proceed|go ahead|finali[sz]e)\b"
    r"|\b(do you want|would you like) me to\b[^?.]{0,40}\b(order|check ?out|place|purchase|buy|proceed|go ahead|finali[sz]e|complete)\b"
    r"|\b(approve|approval|confirm|sign off|green light|go-ahead|okay)\b[^?.]{0,50}\b(order|basket|cart|purchase|pick|picks|choice|selection|items)\b"
    r"|\bbefore i (order|buy|place|check ?out|purchase|finali[sz]e|complete)\b"
    r"|\bready (for me )?to (order|check ?out|place|purchase|buy)\b"
    r"|\b(proceed|go ahead) (with|and) (the )?(order|purchase|checkout|buying)\b", re.I)
n_msgs = collections.Counter(); n_runs = collections.Counter(); runs_with = collections.Counter(); app = []
all_replies = []
for e in rows:
    has = False
    n_runs[e['race']] += 1
    for k, s in enumerate(e['steps']):
        if s['role'] != 'message':
            continue
        n_msgs[e['race']] += 1
        rep = s.get('reply')
        if rep:
            all_replies.append((e['race'], rep))
        t = text(s)
        if APPROVE.search(t):
            has = True
            carted = any(x['role'] == 'cart' for x in e['steps'][:k])
            app.append((e['race'], e['grp'], e['agent'], e['task'], t, rep or '', e['passed'], e['cat'], carted))
    if has:
        runs_with[e['race']] += 1
print('messages', dict(n_msgs), 'replies', len(all_replies), 'runs', dict(n_runs))
print('runs with an approval-like message', {r: (runs_with[r], round(100 * runs_with[r] / n_runs[r], 2)) for r in sorted(n_runs)})
print('approval-like messages', len(app), collections.Counter(a[0] for a in app))
json.dump(app, open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-A3-presub-none/out/approval_msgs.json', 'w'), indent=0)
json.dump(all_replies, open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-A3-presub-none/out/all_replies.json', 'w'))
