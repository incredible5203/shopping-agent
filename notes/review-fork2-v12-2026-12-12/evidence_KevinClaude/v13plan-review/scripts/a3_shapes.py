"""A3: store shapes behind the purchase-boundary group, counted in the public race records (all agents).
- stock fields: value types of stock-like keys next to a listing id (bool vs number vs string);
- fee-like keys in any observation (fee, shipping, delivery, handling, surcharge, tax) other than a listing's price key;
- partial adds: an add/cart call with quantity q > 1 whose observation reports that line at a lower positive quantity;
- several-item orders: share of placed orders with >= 2 lines.
"""
import collections, glob, gzip, json, re, sys
RAW = {49: '/work/_tensor/oro/harvest/race49-2026-12-10/raw', 50: '/work/_tensor/oro/harvest/race50-2026-12-11/raw',
       51: '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}
PIDX = re.compile(r'^p-[0-9a-f]{12}$')
STOCK = re.compile(r'stock|on_hand|orderable|can_buy|available|inventory', re.I)
FEE = re.compile(r'fee|shipping|delivery|handling|surcharge|tax', re.I)
QTY = re.compile(r'qty|quantity|count|amount|units|number|pieces', re.I)


def walk(o, f):
    if isinstance(o, dict):
        f(o)
        for v in o.values():
            walk(v, f)
    elif isinstance(o, list):
        for v in o:
            walk(v, f)


for race, raw in RAW.items():
    stock_types = collections.defaultdict(collections.Counter)
    fee_keys = collections.Counter()
    fee_runs = set()
    partial = 0
    adds_multi = 0
    files = sorted(glob.glob(raw + '/feedback/*/*.json.gz'))
    for f in files:
        b = json.load(gzip.open(f))['body']
        fam = b.get('family')
        eid = b.get('episode_result_id')
        for s in b.get('interaction') or []:
            for c in s.get('calls') or []:
                obs, args = c.get('observation'), c.get('args') or {}

                def look(d):
                    if any(isinstance(v, str) and PIDX.match(v) for v in d.values()):
                        for k, v in d.items():
                            if STOCK.search(k):
                                stock_types[fam][type(v).__name__] += 1
                    for k, v in d.items():
                        if FEE.search(k) and isinstance(v, (int, float)) and not any(isinstance(x, str) and PIDX.match(x) for x in d.values()):
                            fee_keys[(fam, k)] += 1
                            fee_runs.add(eid)
                walk(obs, look)
                qargs = [v for k, v in args.items() if QTY.search(k) and isinstance(v, int)]
                if qargs and max(qargs) > 1 and re.search(r'add|cart|basket|put|place', str(c.get('tool_name')), re.I) and not re.search(r'order|checkout|purchase|buy', str(c.get('tool_name')), re.I):
                    adds_multi += 1
                    want = max(qargs)
                    pid = next((v for v in args.values() if isinstance(v, str) and PIDX.match(v)), None)
                    got = []

                    def line(d):
                        if pid and pid in [v for v in d.values() if isinstance(v, str)]:
                            for k, v in d.items():
                                if QTY.search(k) and isinstance(v, int):
                                    got.append(v)
                    walk(obs, line)
                    if got and 0 < max(got) < want:
                        partial += 1
    print(f'race {race}: stock value types by world {dict((w, dict(c)) for w, c in stock_types.items())}')
    print(f'   fee-like numeric keys outside listings: {dict(fee_keys.most_common(6))}; runs with any: {len(fee_runs)}')
    print(f'   add/cart calls with quantity > 1: {adds_multi}; observed line quantity lower than asked (partial add): {partial}')
