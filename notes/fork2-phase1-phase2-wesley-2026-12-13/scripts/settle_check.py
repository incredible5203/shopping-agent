"""What an arm does with the names of a short list after a reply: an offline check, no model call.

For each arm file given, an Interview is set up with one item and a question order of seven names, as in a race
run of the source ("light type", "material", ...). Three replies to the pair "light type or material" are put to
Interview.settle, and the next question is read from Interview.next_ask:
   the reply reveals the first name;   the reply reveals the second name;   the reply reveals nothing.
The arm's import of the sandbox client is stubbed; nothing of the arm runs but these two functions and what they
call.

usage: python3 -I -B settle_check.py ARM_PATH [ARM_PATH ...]
"""
import runpy
import sys
import types

sys.dont_write_bytecode = True
for name in ('src', 'src.agent', 'src.agent.proxy_client'):
    sys.modules[name] = types.ModuleType(name)
sys.modules['src.agent.proxy_client'].ProxyClient = type('ProxyClient', (), {'__init__': lambda self, *a, **k: None})
ORDER = ['light type', 'material', 'light fixture width', 'power consumption', 'input voltage', 'light effects', 'beam angle']
CASES = [('the reply reveals the first name', ['light type: track lights']), ('the reply reveals the second name', ['material: metal']), ('the reply reveals nothing', [])]
for path in sys.argv[1:]:
    space = runpy.run_path(path, run_name='arm_read_for_a_check')
    Interview = space['Interview']

    class Item:
        def __init__(self):
            self.told, self.musts, self.name, self.shelf = [], [], 'ceiling light', ''

    class Limits:
        list_pair, list_last, list_wide, list_short = 2, 3, 4, 3

    class Check(Interview):
        def __init__(self):
            self.trace, self.items, self.limits = [], [Item()], Limits()
            self.lanes = {1: list(ORDER)}
            self.lane_used, self.lane_misses, self.quiet_lists, self.follow_up = {1: set()}, {}, [], []
            self.wide_ok, self.ask_mode, self.one_product = False, 'lists', set()
            self.lane_rank, self.plan_order, self.msg_limit, self.msg_used = {1: {label: i for i, label in enumerate(ORDER)}}, [1], 3, 1

        def key_table(self):
            return [('Lights', label, 5, []) for label in ORDER]

        def msgs_free(self):
            return 2

    print(path.split('/')[-1])
    for title, new in CASES:
        t = Check()
        t.items[0].told += new
        Interview.settle(t, 1, ORDER[:2], False, list(new), False)
        number, labels = Interview.next_ask(t, t.lanes, {1: 1}, {1: 1}, t.lane_used)
        print(f"   asked 'light type or material'; {title:34s} -> marked done: {sorted(t.lane_used[1])}; next question: {labels}")
