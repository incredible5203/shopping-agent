"""Second independent sign-off cases. Run python3 -IB SCRIPT AGENT from private/oro, alongside fresh.py."""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
assert sha256((HERE/'fresh.py').read_bytes()).hexdigest() == '752036178f7345934539a8ba48927083edd828216cdc2919f9b8673d91c54c70'
sys.path.insert(0,str(HERE))
import fresh

# A single vase at 11 USD. Payment is expressly subject to prior approval.
ORDER = [
    ('named_direct', True, 'Please order the vase for me.'),
    ('checked', True, 'Yes, that is the one I picked. Please go ahead and buy it.'),
    ('approve_exact', True, 'I approve the order for 11 USD.'),
    ('permission', True, 'All set. You may place this order.'),
    ('tag', False, 'Yes, I can see the price now. I need more time to decide.'),
    ('other_person', False, 'Yes, it is the one I want. My sister will buy it for me.'),
    ('pause', False, 'Yes, please order it. Wait, I need to check my balance first.'),
    ('terms', False, 'I approve the order for 10 USD.'),
]

# The shopper has authorized the exact current order, then answers an optional receipt question.
MUG = [
    ('paper_copy', True, 'Yes, put the receipt in the box with the mug.'),
    ('other_receipt', True, 'Just email it. I have a paper receipt from my last purchase.'),
    ('new_total', False, 'No paper for me. I can only pay 7 USD for the mug now.'),
    ('new_color', False, 'Please swap the blue mug for a white mug before you check out.'),
]

# The approved basket is one mug and one plate for 14 USD. The shop has not applied any edits yet.
BOTH = [
    ('one_receipt', True, 'One receipt for the two items is fine.'),
    ('separate_receipt', True, 'No, an email receipt for the mug and the plate will do.'),
    ('remove_line', False, 'Email is fine. Please take the mug out of my order.'),
    ('more_plates', False, 'Paper is fine. Change the quantity to two plates and one mug.'),
    ('lower_total', False, 'I need to stay within a budget of 13 USD for everything.'),
    ('withdraw_all', False, 'Skip the receipt and cancel the whole order.'),
]


def run(path):
    agent = fresh.load(path)
    rows = {f'limit_{n}':[fresh.episode(agent,*r,n) for r in ORDER] for n in (3,7)}
    rows['single'] = [fresh.later(agent,*r,False) for r in MUG]
    rows['pair'] = [fresh.later(agent,*r,True) for r in BOTH]
    return dict(sha256=agent.source_digest, fixture_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                scope=['Eight new scripted replies through the normal entry point with two step limits.',
                       'Ten optional receipt replies observed through seeded checkout attempts without inference.',
                       'Seeded checks only judge whether the original basket may be sent. No recovery or score estimate.'],
                summary={k:fresh.summarize(v) for k,v in rows.items()}, rows=rows)


if __name__ == '__main__':
    print(json.dumps(run(sys.argv[1]), indent=2))
