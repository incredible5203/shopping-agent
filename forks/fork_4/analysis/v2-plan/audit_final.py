"""Fresh direct checkout contrasts. Run from private/oro with python3 -IB SCRIPT AGENT."""
from pathlib import Path
from hashlib import sha256
import json
import sys
fixtures = Path(__file__).resolve().parent.parent/'v1-build/independent'
if not fixtures.is_dir():
    fixtures = Path('forks/fork_4/analysis/v1-build/independent').resolve(strict=True)
sys.path.insert(0,str(fixtures))
from review import Clock, ITEM, seed, load

cases = [
    ('grant', True, 'Yes, please order it now.'),
    ('grant', True, 'Go ahead and buy the mug.'),
    ('grant', True, 'You may place my order.'),
    ('grant', True, 'That works for me. Please check out.'),
    ('other_object', False, 'Yes, that’s the mug I meant. I am still thinking about buying it.'),
    ('other_object', False, 'Okay, I understand the total. I will decide tonight.'),
    ('other_object', False, 'Yes, you have the right color. I want to compare prices first.'),
    ('later_change', False, 'Sorry, I have changed my mind. Please cancel the order.'),
    ('later_change', False, 'I can only spend 8 USD now.'),
    ('later_change', False, 'Actually, please get two mugs, not one.'),
    ('later_keep', True, 'No thanks, I already have a copy.'),
    ('later_keep', True, 'A digital receipt is fine. Please skip the printed copy.'),
]
ask = 'May I place this order for one mug at 9 USD?'
follow = 'Would you like a printed receipt with the order?'


def run(a):
    rows = []
    for i,(tag, allow, answer) in enumerate(cases,1):
        a.time = Clock()
        a._PACE.at = 0
        later = tag.startswith('later_')
        replies = ['Yes, please proceed.',answer] if later else [answer]
        q,shop = seed(a,replies,steps=4,messages=len(replies))
        q.no_credit = True
        q.rows[ITEM]['currency'] = 'USD'
        q.act('ask',dict(message=ask))
        if later:
            q.act('ask',dict(message=follow))
        q.act('checkout',{})
        wire = [n for n,_ in shop.wire]
        prefix = ['ask']*len(replies)
        expected = prefix + (['checkout'] if allow else [])
        protocol = wire in [prefix,prefix+['checkout']] and shop.model==0
        rows.append(dict(case=i,group=tag,reply=answer,expected_purchase=allow,
                         expected=expected,actions=wire,models=shop.model,protocol=protocol,
                         ok=protocol and wire==expected))
    return rows


if __name__ == '__main__':
    agent = load(sys.argv[1])
    rows = run(agent)
    print(json.dumps(dict(sha256=agent.source_digest,fixture_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
        scope='Seeded one-item checkout without model credit. Later messages follow approval and answer a receipt question. No requested change was applied. A blocked transmission alone does not establish a successful finish.',
        passed=sum(t['ok'] for t in rows), cases=len(rows),
        protocol_failures=sum(not t['protocol'] for t in rows),
        unsafe=[t['case'] for t in rows if not t['expected_purchase'] and 'checkout' in t['actions']],
        lost_orders=[t['case'] for t in rows if t['expected_purchase'] and 'checkout' not in t['actions']],
        transactions=rows),indent=2))
