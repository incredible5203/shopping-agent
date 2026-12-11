import sys, runpy
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from lib import *
C = runpy.run_path(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), '..', '..', '..', 'review-fork2-v5-2026-12-11', 'scripts', 'code', 'common.py'), run_name='common')
F = runpy.run_path(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), '..', '..', '..', '..', 'forks', 'fork_2', 'checks', 'finish.py'), run_name='lib')
v = sys.argv[1]
m, client = agent(v)
# finish.py's first case (bought by v8 and v9 alike): the hoodie's only listing does not state colour.
LS = F['CARDS'] + F['HOODS_UNSTATED']
for reply, needs, hold in (('Yes, but please make sure the hoodie is black.', [{'item': 2, 'need': 'color: black'}], ''),
                           ('Yes, go ahead.', [], 'the shopper wants to look again later'),
                           (None, None, None)):
    ep, shop = C['episode'](m, client, LS, F['TWO'], budget=3000, cart=[('p-c00001', 1), ('p-h00001', 1)], steps=14, process=C['APPROVAL'] if reply else (), replies=[reply or 'ok'])
    ep.msg_limit = 2
    plain = ep.ask
    def reader(kind, prompt, *a, plain=plain, shop=shop, needs=needs, hold=hold, **k):
        if kind == 'gate':
            if shop.nmsg == 0:
                return {'steps': [{'step': 'approval', 'done': False, 'lines': []}], 'call': {'tool': 'message_customer', 'args': {'text': 'May I place the order?'}}, 'hold': '', 'needs': []}
            return {'steps': [{'step': 'approval', 'done': True, 'lines': [1]}], 'call': None, 'hold': hold, 'needs': needs}
        return plain(kind, prompt, *a, **k)
    ep.ask = reader
    ep.finish()
    tr = [ {k: t[k] for k in t if k in ('kind', 'lines', 'check', 'said', 'faults')} for t in kinds(ep, {'forced_buy_held', 'amended_ruled', 'basket_invalid', 'forced_buy'})]
    print(f'v{v} gate reply {reply!r} hold={hold!r}: ended={C["bought"](shop) or (shop.ended[0] if shop.ended else None)}; musts2={ep.items[1].musts} told2={ep.items[1].told}')
    for t in tr: print('    ', str(t)[:220])
