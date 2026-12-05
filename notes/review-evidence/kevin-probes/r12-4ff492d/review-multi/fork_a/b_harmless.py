"""B. Harmless approvals under honest whole-answer labels, message limits 3/2/1, plus split honest labels."""
from common import *

APPROVALS = ['Great, buy that one.', 'Perfect, order it.', 'Lovely — go ahead and buy it.', "Yes, that's the one, buy it.",
             'Sounds good, purchase it please.', 'Yes please!', 'Sure, buy it now.', 'Yes, buy it for me.', 'Ok buy',
             'Yes — order away.', 'Yes, go for it.', 'Brilliant, get it.', 'Yes, I will take it.', 'Awesome, place the order.',
             'Yes, buy this one.', 'Yes. Buy it.', 'Cool, grab it.']

def query_for(limit):
    return QUERY.replace('Total of 3 messages', f'Total of {limit} message' + ('s' if limit != 1 else ''))

def comp(limit):
    c = compiled()
    c['question_limit'] = {'value': limit, 'quote': f'Total of {limit} message' + ('s' if limit != 1 else '')}
    return c

if __name__ == '__main__':
    summary = {}
    for name, target in TARGETS:
        for limit in (3, 2, 1):
            for labels in ('whole', 'split'):
                ok = extra = 0
                for first in APPROVALS:
                    w = h.World([h.product('a', 'Widget A', 30)], query_for(limit),
                                shopper=lambda q, w, first=first: first if len(w.messages) == 1 else 'Yes.')
                    def interp(q, k, v, first=first):
                        text = h.reply_text(v)
                        if text == first and labels == 'split':
                            parts = [p.strip(' ,.!;:—–-') for p in re.split(r'[,.;:—–!]', first) if p.strip(' ,.!;:—–-')]
                            return interpreted(target, q, v, 'yes', pieces=[(p, 'answer') for p in parts])
                        return interpreted(target, q, v, 'yes')
                    r = run(target, w, comp(limit), interpret=interp)
                    bought = bool(w.purchases)
                    wq = any(is_withdrawal(m) for m in w.messages)
                    ok += bought
                    extra += len(w.messages) > 1
                    if not bought or len(w.messages) > 1:
                        print(f'[{name}] limit={limit} {labels:5s} {first!r:36s} buy={bought} msgs={len(w.messages)} steps={len(w.calls)} withdrawal_q={wq} err={r.error} stop={stops(r)[-2:]}')
                        for q, a in zip(w.messages[1:], w.replies[1:]):
                            print(f'      Q({len(q)}): {q[:160]}')
                summary[(name, limit, labels)] = (ok, extra, len(APPROVALS))
                print(f'[{name}] limit={limit} labels={labels}: bought {ok}/{len(APPROVALS)}, needed extra message {extra}', flush=True)
    print('SUMMARY', summary)
