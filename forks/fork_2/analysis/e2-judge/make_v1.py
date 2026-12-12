"""V1 of the v13 plan (E2): remove the ruled_out veto's checkout actions, and the code they leave without a caller or
without effect. Usage: python3 -I make_v1.py SRC DST"""
import re, sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src).read()

def cut(old, new=''):
    global s
    assert s.count(old) == 1, old[:90]
    s = s.replace(old, new)

def drop_method(name):
    global s
    start = s.index(f'\n    def {name}(')
    nxt = s.index('\n    def ', start + 1)
    deco = s.rfind('\n', 0, start)
    s = s[:start] + s[nxt:]

# 1. the late_ruled_decline block in the checkout path
i = s.index("        if ending and self.is_buy(name, args) and 1 <= self.left() <= max(self.limits.hold_steps, self.tail() + 2) and self.roles.get('refuse'):\n            stuck = self.ruled_lines(read=True)")
j = s.index("        if self.is_refuse(name, args) and self.order_proven('refuse call'):", i)
s = s[:i] + s[j:]
# 2. ruled_hold in the buy path
cut("""        ruled = self.ruled_hold()
        if ruled:
            return ruled + ('' if self.finished else '\\nCart now: ' + self.cart_text())
""")
# 3. finish's swap_ruled stop
cut("""        if whole and holding:
            _, stuck, _ = self.swap_ruled(1, loose=True)
            if stuck:
                self.trace.append({'kind': 'ruled_finish', 'lines': stuck})
                whole = False
            if self.finished or self.left() <= 0:
                return ''
""")
# 4. settled_back's call (it only acts on lines swap_ruled swapped)
cut("""            back = self.settled_back(name, args)
            if back:
                return 'Not run (no step used): ' + back
""")
for name in ('swap_ruled', 'settled_back', 'ruled_hold', 'ruled_note'):
    drop_method(name)
cut("""        self.ruled_held: dict[str, int] = {}
        self.ruled_swapped: dict[str, str] = {}
""")
cut("RULED_HOLDS = 2\n")
for name in ('swap_ruled', 'settled_back', 'ruled_hold', 'ruled_note', 'ruled_held', 'ruled_swapped', 'RULED_HOLDS', 'late_ruled_decline', 'ruled_finish'):
    assert not re.search(r'\b' + name + r'\b', s), name
open(dst, 'w').write(s)
print('V1 written', len(s.encode()))
