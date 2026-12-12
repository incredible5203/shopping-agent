"""H of the v13 plan: delete CartFit.unheld_kinds and the unread lane_asked / lane_misses writes. Usage: SRC DST"""
import re, sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src).read()
def cut(old):
    global s
    assert s.count(old) == 1, old[:80]
    s = s.replace(old, '')
cut("        self.lane_misses: dict[int, int] = {}\n")
cut("        self.lane_asked: dict[int, set[str]] = {}\n")
cut("        self.lane_asked.setdefault(number, set()).update((_words(label) for label in labels))\n")
cut("        self.lane_misses[number] = 0 if hit >= 0 else self.lane_misses.get(number, 0) + 1\n")
start = s.index('\n    def unheld_kinds(')
s = s[:start] + s[s.index('\n    def ', start + 1):]
for name in ('lane_asked', 'lane_misses', 'unheld_kinds'):
    assert not re.search(r'\b' + name + r'\b', s), name
open(dst, 'w').write(s)
print('H written', len(s.encode()))
