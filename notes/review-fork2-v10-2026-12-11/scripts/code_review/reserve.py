"""Interview message budget (msgs_free at the start) under keep_messages, v8 vs v10."""
import runpy, sys
import os as _os
ROOT = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..'))
LIB = runpy.run_path(ROOT + '/forks/fork_2/checks/finish.py', run_name='lib')
L = LIB['listing']
def step(text, when, msgs, reply):
    return {'step': text, 'when': when, 'messages': msgs, 'reply': reply, 'conditional': False}
APP = step("get the shopper's approval of the basket before ordering", 'order', 1, True)
TOT = step("tell the shopper the order total before ordering", 'order', 1, False)
BRAND = step("tell the shopper the brand of the chosen item before ordering", 'order', 1, False)
ADDR = step("confirm the delivery address with the shopper before ordering", 'order', 1, True)
SHOW = step("show the shopper what the shelf offers", 'choose', 1, True)
CONFIGS = {
    'approval only': [APP],
    'approval + total': [APP, TOT],
    'approval + brand': [APP, BRAND],
    'total + brand': [TOT, BRAND],
    'approval + total + brand': [APP, TOT, BRAND],
    'show + approval + total': [SHOW, APP, TOT],
}
for v in sys.argv[1:]:
    m, client = LIB['load'](f'{ROOT}/forks/fork_2/agent_v{v}.py')
    for name, proc in CONFIGS.items():
        row = []
        for limit in (2, 3, 4, 5, 6):
            ep, store = LIB['episode'](m, client, [L('p-1', 'Hoodies', 100, {'color': 'black'})], [('hoodie', 'Hoodies', 1, [])])
            ep.process = [dict(p) for p in proc]
            ep.msg_limit = limit
            ep.reserve = 0; ep.held = 0
            ep.keep_messages()
            row.append(f'{limit}:{ep.msgs_free()}(r{ep.reserve},h{ep.held})')
        print(f'v{v} {name:28s}', '  '.join(row))
