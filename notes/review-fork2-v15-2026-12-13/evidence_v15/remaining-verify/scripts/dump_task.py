"""Dump the tail of runs of a task for train and sasu from the cache. Usage: dump_task.py CACHE TASK FROMSTEP"""
import sys, pickle, json
sys.dont_write_bytecode = True
d = pickle.load(open(sys.argv[1], 'rb')); runs = d['runs']
TRAIN, SASU = '06b1d546-b2a6-7e6d-8000-5092ead76fef', '06b18422-cab0-7988-8000-c61201e76116'
task = sys.argv[2]; frm = int(sys.argv[3])
SKIP = {'listings_query', 'ItemsQuery', 'query_listings'}
def sj(x, n):
    s = json.dumps(x, ensure_ascii=False); return s if len(s) <= n else s[:n] + '...'
for name, aid in (('train', TRAIN), ('sasu', SASU)):
    for r in runs:
        if r['aid'] != aid or r['task'] != task: continue
        print('=' * 80); print(name, r['val'][:6], r['verdict'], r.get('fail'), r.get('term'), 'steps', r.get('bsteps'))
        for e in r['ev']:
            if e[0] < frm and e[1] not in ('BuyerSay', 'message', 'ask_shopper', 'HoldToBasket', 'stash_to_basket', 'hold_item', 'TaskWrapUp', 'order_end', 'order_item', 'pass_request'): continue
            if e[1] in SKIP: print(f'  [{e[0]}] {e[1]} {sj(e[2], 120)}'); continue
            print(f'  [{e[0]}] {e[1]} {sj(e[2], 200)} -> {sj(e[3], 300)}')
