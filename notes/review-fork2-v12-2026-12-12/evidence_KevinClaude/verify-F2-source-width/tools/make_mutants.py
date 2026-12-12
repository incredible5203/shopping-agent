"""Build one-edit variants of fork_2 v12 / v8 for testing what checks/source_width.py can tell apart.
Each edit must apply exactly once. Our own construction (not copied from the earlier review's mutants)."""
import sys
from pathlib import Path

W = Path(sys.argv[1])
V12 = (W / 'agents' / 'agent_v12.py').read_text()
V8 = (W / 'agents' / 'agent_v8.py').read_text()

def edit(src, pairs, name):
    out = src
    for old, new in pairs:
        n = out.count(old)
        assert n == 1, (name, n, old[:80])
        out = out.replace(old, new)
    (W / 'agents' / f'{name}.py').write_text(out)
    print('built', name, len(out))

NEXT12 = "            return (number, live[number][:self.list_now() if self.listing else 1])\n"
FOLLOW = "            first = next((label for label in labels if _words(label) not in used), None)\n"
FOLLOW_INSERT = "                self.follow_up.insert(0, (number, [first], False))\n"
# v12 variants
edit(V12, [("        self.list_last = 3\n", "        self.list_last = 2\n")], 'w_last2')          # width on the last message 2, not 3
edit(V12, [("        self.list_pair = 2\n", "        self.list_pair = 3\n")], 'w_pair3')          # normal width 3, not 2
edit(V12, [(NEXT12, "            return (number, live[number][:self.list_now() if self.listing else 1][::-1])\n")], 'o_reverse')  # labels in reverse lane order
edit(V12, [(NEXT12, "            return (number, live[number][1:1 + (self.list_now() if self.listing else 1)] or live[number][:1])\n")], 'o_skip1')  # skip the lane's first label
edit(V12, [("        for number in sorted(live, key=lambda n: (found.get(n, 0) > 0, spent.get(n, 0), first.get(n, len(first) + n))):\n",
            "        for number in sorted(live, key=lambda n: (found.get(n, 0) > 0, spent.get(n, 0), -first.get(n, len(first) + n))):\n")], 'i_reverse')  # items in reverse plan order
edit(V12, [(FOLLOW, "            first = next((label for label in labels[::-1] if _words(label) not in used), None)\n")], 'f_last')  # follow-up re-asks the last label
edit(V12, [(FOLLOW_INSERT, "                pass\n")], 'f_none')  # no follow-up at all (nothing marked used)
edit(V12, [(FOLLOW_INSERT, "                used.add(_words(first))\n")], 'f_none_used')  # no follow-up, first label marked used
# v8 variants: which v8 change makes which failure
edit(V8, [("        if len(self.items) > 1 and self.coverage_short():\n            return 1\n", ""),
          ("            if self.follow_up and (not (len(self.items) > 1 and self.coverage_short(self.follow_up[0][0]))):\n", "            if self.follow_up:\n")], 'v8_c1only')   # P-D removed, A' kept
edit(V8, [("            return (number, self.lead_first(live[number], -(-max(1, self.msgs_free()) // len(live)), self.lane_asked.get(number, set())))\n",
           NEXT12)], 'v8_c2only')   # A' reverted, P-D kept
