"""Classify store/shopper notes returned on checkout or decline calls (races 49-51)."""
import collections, re, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/v8defects/scripts')
from common import *  # noqa

BUDGET = re.compile(r"\d[\d,]*(?:\.\d+)?\s*(?:usd[- ]?cents|cents|usd|dollars?|bucks|quid|pounds?|\$)|\$\s*\d|\blimit\b|\bbudget\b|spend|sum of|in total|work to|keep (?:it|to)|pitch it", re.I)
STOCK = re.compile(r"\bgone\b|none (?:left|remaining)|no more|last (?:one|of)|been taken|\btaken\b|sold out|sold\b|bare|run dry|cleared out|grabbed|run aground|unavailable|out of stock|no stock|none to be had|empty|dead as|shelves|beaten us", re.I)
PRICE = re.compile(r"price|dearer|cheaper|costs? different|\bamount\b|sticker|charging|ticket|marked (?:higher|differently)|crept|swung|moved|wobbled|gone up|higher|bigger sum|fiddl|tweaked|different money|dollar", re.I)
RELAX = re.compile(r"\blet\b.*\bgo\b|\bdrop\b|leave .* out|out of it|set .* aside|to one side|\bscrap\b|loosen|no need to worry|don't trouble|daft to fuss|waving goodbye|not wedded|off the checklist|\brub\b.*\boff\b|not worth the fuss|can manage|happy to leave|no longer|any more", re.I)


def classify(text):
    t = str(text)
    if re.search(r"\d[\d,]*\s*(?:usd[- ]?cents|cents|usd)", t, re.I):
        return {'budget'}
    if PRICE.search(t) or re.search(r"more money|gone up in price", t, re.I):
        return {'reprice'}
    if STOCK.search(t):
        return {'stockout'}
    if RELAX.search(t) or re.search(r"^dropping\b", t, re.I):
        return {'relax'}
    return {'other'}


if __name__ == '__main__':
    eps = load()
    byclass = collections.defaultdict(collections.Counter)
    for e in eps:
        for s in e['steps']:
            if s['notes'] and ROLE.get(s['tool']) in ('buy', 'decline'):
                for n in s['notes']:
                    for c in classify(n):
                        byclass[c][re.sub(r'\d+', 'N', n)[:150]] += 1
    for c, cnt in byclass.items():
        print('==', c, sum(cnt.values()), 'distinct', len(cnt))
        for t, n in cnt.most_common(400):
            print(f'  {n:4d} {t}')
