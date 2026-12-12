"""Does M1's gate item 2 ("more held-back properties never asked under v8 than v12 in several-item tasks") depend on
the shopper? Runs fork_2 v8 and v12's own interviewers OFFLINE (finish.py harness: model calls refused, no network)
over synthetic several-item stores with random points/decoys, under several scripted shoppers. Never runs the source
or the control copy. Usage: python3 -I sim_g2.py AGENT_PATH OUT.json"""
import json, random, re, runpy, sys
CHECKS = '/work/_tensor/oro/private/oro/forks/fork_2/checks'
lib = runpy.run_path(f'{CHECKS}/finish.py', run_name='lib')
PACING = 'Kindly ask only one thing at a go; my mind is already juggling the practice roster.'
NOPREF = 'No special demand on that matter, so carry on.'
CONFUSED = 'Sorry, that went right past me, could you put it another way?'
SHELVES = {
    'Cardigans': {'color': ['blue', 'brown', 'grey', 'red'], 'material': ['wool', 'cotton', 'acrylic', 'silk'], 'fit': ['regular', 'loose', 'slim', 'oversized'], 'neckline': ['v neck', 'crew', 'shawl', 'mock'], 'pattern': ['plain', 'cable', 'striped', 'argyle']},
    'Hoodies': {'color': ['black', 'red', 'grey', 'navy'], 'material': ['cotton', 'fleece', 'polyester', 'blend'], 'closure': ['zip', 'pullover', 'button', 'snap'], 'size': ['small', 'medium', 'large', 'xl'], 'hood type': ['lined', 'unlined', 'drawstring', 'fixed']},
    'Scarves': {'color': ['red', 'green', 'navy', 'cream'], 'material': ['silk', 'wool', 'cashmere', 'linen'], 'length': ['long', 'short', 'medium', 'extra long'], 'pattern': ['plain', 'check', 'paisley', 'dot'], 'edge finish': ['fringe', 'hemmed', 'rolled', 'raw']},
    'Beanies': {'color': ['black', 'white', 'grey', 'olive'], 'material': ['wool', 'acrylic', 'cotton', 'alpaca'], 'style': ['cuffed', 'slouchy', 'fitted', 'pom'], 'lining': ['fleece', 'none', 'satin', 'thermal'], 'knit': ['rib', 'cable', 'waffle', 'plain']},
}
Q = re.compile(r'^What (.+?) would you like for the (.+?)(?:, for example .*)?\?$')


def parse(text):
    hit = Q.match(text.strip())
    if not hit:
        return None, []
    return hit.group(2), [p.strip() for p in re.split(r',\s*|\s+or\s+', hit.group(1)) if p.strip()]


def make_task(rng, count, d_decoy):
    shelves = list(SHELVES)[:count]
    rng.shuffle(shelves)
    points, decoys = {}, {}
    while not any(points.values()):
        for shelf in shelves:
            props = list(SHELVES[shelf])
            points[shelf] = {rng.choice(props)} if rng.random() < 0.5 else set()
            decoys[shelf] = {p for p in props if p not in points[shelf] and rng.random() < d_decoy}
    return shelves, points, decoys


def reply_for(shopper, persona, rng, shelf, props, points, decoys):
    """Returns (reply class, property answered or None)."""
    if shelf is None:
        return 'confused', None
    subj = [p for p in props if p in points[shelf] or p in decoys[shelf]]
    if len(props) >= 2:
        if shopper == 'overpace':
            return 'pacing', None
        if shopper == 'persona' and persona and rng.random() < 0.6:
            return 'pacing', None
        if shopper == 'plan_pacing' and len(subj) >= 2:
            return 'pacing', None
    if not subj:
        return ('nopref' if shopper == 'nopref_pool' else 'confused'), None
    first = subj[0]
    if shopper == 'persona' and not persona and props.index(first) > 0 and rng.random() < 0.5:
        return 'confused', None
    return ('requirement' if first in points[shelf] else 'nopref'), first


def run_case(m, client, shelves, points, decoys, messages, shopper, rng):
    listings = []
    for s, shelf in enumerate(shelves):
        values = SHELVES[shelf]
        for n in range(4):
            listings.append(lib['listing'](f'p-{s}{n}0000', shelf, 900 + 100 * n, {k: v[n] for k, v in values.items()}))
    items = [(shelf.lower().rstrip('s'), shelf, 1, []) for shelf in shelves]
    ep, store = lib['episode'](m, client, listings=listings, items=items, budget=10000, steps=60)
    said = {}
    persona = rng.random() < 0.35
    sent = []
    original = store.respond

    def respond(body):
        action = body.get('action') or {}
        if action.get('name') == 'message_customer':
            text = str((action.get('args') or {}).get('text') or '')
            item, props = parse(text)
            shelf = next((sh for sh in shelves if item and (item == sh.lower().rstrip('s') or item == sh.lower())), None)
            kind, prop = reply_for(shopper, persona, rng, shelf, props, points, decoys)
            if kind == 'requirement':
                value = SHELVES[shelf][prop][0]
                reply = f'I am firm that the {prop} of the {shelf.lower()} must be {value}.'
            else:
                reply = {'pacing': PACING, 'nopref': NOPREF, 'confused': CONFUSED}[kind]
            sent.append({'text': text, 'shelf': shelf, 'props': props, 'kind': kind, 'prop': prop})
            store.step += 1
            return {'observation': {'value': reply}, 'finished': False, 'step': store.step}
        return original(body)
    client.handler = respond

    def hear(batch, models=None, sizes=None):
        last = sent[-1] if sent else None
        if not last:
            return {}
        number = shelves.index(last['shelf']) + 1 if last['shelf'] else 1
        if last['kind'] == 'pacing':
            return {'crowded': [1]}
        if last['kind'] == 'requirement':
            return {'needs': [{'item': number, 'need': f"{last['prop']}: {SHELVES[last['shelf']][last['prop']][0]}"}]}
        if last['kind'] == 'nopref':
            return {'free': [{'item': number, 'property': last['prop'] or (last['props'][0] if last['props'] else '')}], 'needs': []}
        return {'needs': []}
    ep.hear = hear
    ep.msg_limit = messages
    ep.msg_used = 0
    error = None
    try:
        ep.interview()
    except Exception as exc:
        error = f'{type(exc).__name__}: {exc}'[:160]
    named = {(s['shelf'], p) for s in sent if s['shelf'] for p in s['props']}
    pts = {(sh, p) for sh in shelves for p in points[sh]}
    heard = {(s['shelf'], s['prop']) for s in sent if s['kind'] == 'requirement'}
    return {'points': len(pts), 'never': len(pts - named), 'heard': len(pts & heard), 'sent': len(sent),
            'single': sum(len(s['props']) == 1 for s in sent), 'pacing': sum(s['kind'] == 'pacing' for s in sent),
            'confused': sum(s['kind'] == 'confused' for s in sent), 'persona': persona, 'error': error,
            'items_asked': len({s['shelf'] for s in sent if s['shelf']})}


def main():
    m, client = lib['load'](sys.argv[1])
    out = []
    for shopper in ('plan_pacing', 'plan_one', 'persona', 'nopref_pool', 'overpace'):
        for d_decoy in (0.2, 0.4, 0.6):
            for count in (2, 3, 4):
                for messages in (2, 3):
                    for seed in range(40):
                        rng = random.Random(hash((shopper, d_decoy, count, messages, seed)) & 0xffffffff)
                        rng = random.Random(f'{shopper}|{d_decoy}|{count}|{messages}|{seed}')
                        task = make_task(random.Random(f'task|{d_decoy}|{count}|{seed}'), count, d_decoy)
                        res = run_case(m, client, *task, messages, shopper, rng)
                        res.update({'shopper': shopper, 'decoy': d_decoy, 'count': count, 'messages': messages, 'seed': seed})
                        out.append(res)
    json.dump(out, open(sys.argv[2], 'w'))
    print(len(out), 'cases; errors', sum(1 for r in out if r['error']))


if __name__ == '__main__':
    main()
