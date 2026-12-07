"""LIVE-M2: the live-shaped hoodie task end to end with an IDEAL scripted model for MULTI: the careful compile
(careful_M0.json), listing interpretation that marks membership from the actual aisle/title and compares the actual
`material` fact, and reply interpretation that reads 'Yes.' as yes and 'No preference.' as no preference. Shopper: 'Yes.' to
purchase questions, 'No preference.' to anything else. Recorded catalogue of episode dec573ac (t-32cbbe307e); among the
opened records the in-stock, 100% cotton sweatshirts under 8300 US cents are p-b015bb8aa16a (4818) and p-63588f714e46
(5109); p-f1dd99609db5 (3500) is a jogger in the same aisle. Cart/checkout/decline tools are ASSUMED (live_world.py)."""
import json, sys, os, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import live_world as L
H = os.path.dirname(os.path.abspath(__file__))
G = {g['task_id']: g['goal_text'] for g in json.load(open(os.path.join(H, 'live_goals.json')))}
COMPILE = json.load(open(os.path.join(H, os.environ.get('M_COMPILE', 'careful_M0.json'))))
NOT_KIND = ('jogger', 't-shirt', 'longsleeve', 'shirt womens')
def relate(ctx):
    o = ctx.get('observation') or {}; src = str(ctx.get('source'))
    if not isinstance(o, dict) or 'id' not in o: return {'meanings': [], 'values': [], 'bindings': []}
    name = o.get('name', ''); member = o.get('aisle_name') == 'Sweatshirts and Hoodies' and not any(w in name.casefold() for w in NOT_KIND)
    meanings = [{'item': k, 'id': o['id'], 'sku': '', 'member': member, 'source': src, 'quote': name} for k in (ctx.get('items') or {})]
    values = []
    for pk, p in (ctx.get('predicates') or {}).items():
        actual = (o.get('facts') or {}).get(p.get('field'))
        if isinstance(actual, str) and isinstance(p.get('value'), str):
            values.append({'item': p['item'], 'id': o['id'], 'sku': '', 'field': p['field'], 'actual': actual, 'expected': p['value'],
                           'relation': 'equal' if actual.strip().casefold() == p['value'].casefold() else 'different', 'source': src, 'quote': actual})
    return {'meanings': meanings, 'values': values, 'bindings': []}
def interpret(ctx):
    reply = ctx.get('reply'); text = reply.get('value') if isinstance(reply, dict) and 'value' in reply else reply
    text = text if isinstance(text, str) else json.dumps(text)
    ans = 'yes' if re.match(r'\s*yes\b', text, re.I) else 'unknown'
    out = {'reply': {'answer': ans, 'quote': text}, 'revisions': [], 'unresolved': []}
    if ctx.get('kind') == 'preference': out['clarification'] = {'status': 'no_preference', 'quote': text}
    return out
def answer(i, p):
    sysmsg = p['messages'][0]['content']; ctx = json.loads(p['messages'][-1]['content'])
    if sysmsg.startswith('Extract a shopping'): return COMPILE
    if sysmsg.startswith('Interpret an actually opened listing'): return relate(ctx)
    return interpret(ctx)
for label, path in [t.split('=', 1) for t in sys.argv[1].split(',')]:
    m = L.load(path, 'im_' + label)
    w = L.LiveWorld(G['t-32cbbe307e'], 'dec573ac-93cf-440c-9e94-68378ad0ea00', shopper=lambda t: 'Yes.' if t.startswith('May I buy') else 'No preference.')
    try: proxy, events, _ = L.run(m, w, answer); err = None
    except Exception as e: proxy, events, err = None, [], repr(e)[:200]
    print(json.dumps({'target': label, 'bought': w.bought, 'calls': [c['name'] + ('(' + json.dumps(c.get('args'))[:60] + ')' if c['name'] in ('find_goods', 'put_in_trolley', 'detail_product') else '') for c in w.calls],
                      'messages': w.messages, 'model_calls': len(proxy.requests) if proxy else None,
                      'stop': [(e.get('event'), e.get('reason') or e.get('outcome')) for e in events if e.get('event') in ('blocked', 'episode', 'question_blocked')][-3:], 'error': err}, ensure_ascii=False), flush=True)
