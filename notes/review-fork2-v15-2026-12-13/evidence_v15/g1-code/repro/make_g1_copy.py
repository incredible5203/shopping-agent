"""Apply G1 (the v15 plan) to the working source: the shopper-message budget returned to the source.

1. `keep_messages` reserves the order stage's messages only, in the source's form (`control/agent_v8.py:2024-2030`).
2. The choose-stage gate before the first cart write is removed from its three call sites (`call_reply`, `run_cart`,
   `set_cart`).
3. The code left without a caller goes with it:
   - `gate_due`'s choose branch, which leaves the source's form;
   - `gate`'s choose-only lines, which take the source's form for the late value search and the fix text;
   - `code_gate`'s and `code_gate_text`'s choose branches;
   - `shelf_offer_text` and `SHOW_STEP`, used only there;
   - `cart_empty`, used only by the removed call sites;
   - `gate_prompt`'s stage text, which takes the source's form.

The script refuses any source but v14, and each target must occur exactly once.

Usage: python3 -I forks/fork_2/analysis/v15-build/make_g1.py   (from the repository root)
"""
import hashlib
from pathlib import Path

SOURCE = Path('forks/fork_2/agent.py')
V14 = 'b20147dc48a6cab276de201d58d1d5517a5aaf4833c4ea1ded07a233bda79994'

EDITS = [
    # 1. keep_messages: the source's reserve
    ("""            most = {stage: max([p['messages'] for p in self.process if p['when'] == stage and p['messages']] or [0]) for stage in ('choose', 'order', 'end')}
            self.reserve = min(most['choose'] + max(most['order'], most['end']), self.msg_limit)
""",
     """            talk = [p['messages'] for p in self.process if p['when'] == 'order' and p['messages']]
            self.reserve = min(max(talk), self.msg_limit) if talk else 0
"""),
    # 2. run_cart's choose gate
    ("""        cart = self.roles.get('cart') or ''
        if cart and self.cart_empty() and self.gate_due('choose') and self.left() >= self.limits.gate_steps + keep:
            go, _ = self.gate('choose')
            if not go:
                return False
        calls = self.cart_calls(lines, drop) if cart else None
""",
     """        cart = self.roles.get('cart') or ''
        calls = self.cart_calls(lines, drop) if cart else None
"""),
    # 2. set_cart's choose gate
    ("""        cart = self.roles.get('cart') or ''
        if cart and self.cart_empty() and self.gate_due('choose') and self.left() >= self.limits.gate_steps + keep:
            go, _ = self.gate('choose')
            if not go:
                return False
        calls = self.cart_calls(lines, []) if cart else None
""",
     """        cart = self.roles.get('cart') or ''
        calls = self.cart_calls(lines, []) if cart else None
"""),
    # 2. call_reply's choose gate
    ("""        elif name == self.roles.get('cart') and self.cart_empty() and self.gate_due('choose') and self.left() >= self.limits.gate_steps:
            go, said = self.gate('choose')
            if not go:
                return 'Not run yet. ' + said + '\\nCart now: ' + self.cart_text()
            if said:
                trimmed = '\\n[Aura] ' + said + trimmed
""", ""),
    # 3. gate_due: the source's form
    ("""    def gate_due(self, stage: str) -> bool:
        if stage == 'choose':
            return any((p['when'] == 'choose' for p in self.process)) and (not any((done == 'choose' for done, _ in self.gate_ok)))
        return""",
     """    def gate_due(self, stage: str) -> bool:
        return"""),
    # 3. gate: the choose-only lines
    ("""                self.version += 1
                if stage == 'choose':
                    self.gate_ok.add((stage, self.cart_mark() + f'#{self.version}'))
                searched = self.late_value_search(had) if told and stage in ('choose', 'order') else ''
                fix = 'Choose the product for it before anything goes in the cart.' if stage == 'choose' else 'Fix the cart for it, then check out again.'
                return (False, ('Before going on, Aura did the steps the request asks for:\\n' + '\\n'.join(said) + '\\n' if said else '') + ("The shopper's reply changes the task: " + '; '.join(told + ([hold] if hold else [])) + '. ' + fix) + ('\\n' + searched if searched else ''))
""",
     """                self.version += 1
                searched = self.late_value_search(had) if told and stage == 'order' else ''
                return (False, ('Before going on, Aura did the steps the request asks for:\\n' + '\\n'.join(said) + '\\n' if said else '') + ("The shopper's reply changes the task: " + '; '.join(told + ([hold] if hold else [])) + '. Fix the cart for it, then check out again.') + ('\\n' + searched if searched else ''))
"""),
    # 3. code_gate: the choose branch
    ("""            self.version += 1
            if stage == 'choose':
                self.gate_ok.add((stage, self.cart_mark() + f'#{self.version}'))
            return (False, 'Before going on, Aura did the steps the request asks for:\\n'""",
     """            self.version += 1
            return (False, 'Before going on, Aura did the steps the request asks for:\\n'"""),
    # 3. code_gate_text: the choose branch
    ("""        if stage == 'choose':
            shown = self.shelf_offer_text(due)
            if shown:
                return shown
            if core and any((re.search(ASK_STEP, p['step'], re.I) for p in due)):
                return f'Before I choose, could you tell me {core}?'
            return f'Before I choose, as you asked: {core}.'
""", ""),
    # 3. gate_prompt: the source's stage text
    ("""GATE.replace('STAGE', {'order': 'place the order', 'choose': 'choose and cart the items'}.get(stage, 'end without a purchase'))""",
     """GATE.replace('STAGE', 'place the order' if stage == 'order' else 'end without a purchase')"""),
]


def cut_function(text, name):
    start = text.index(f'    def {name}(')
    end = text.index('\n    def ', start + 1) + 1
    return text[:start] + text[end:]


def main():
    data = SOURCE.read_bytes()
    if hashlib.sha256(data).hexdigest() != V14:
        raise SystemExit('the working source is not v14')
    text = data.decode('utf-8')
    for old, new in EDITS:
        if text.count(old) != 1:
            raise SystemExit(f'target occurs {text.count(old)} times: {old[:80]!r}')
        text = text.replace(old, new)
    if text.count('    def shelf_offer_text(') != 1:
        raise SystemExit('shelf_offer_text not found once')
    text = cut_function(text, 'shelf_offer_text')
    if text.count('    def cart_empty(') != 1 or text.count('cart_empty') != 1:
        raise SystemExit('cart_empty is not left with its definition only')
    text = cut_function(text, 'cart_empty')
    lines = [l for l in text.split('\n') if l.startswith('SHOW_STEP = ')]
    if len(lines) != 1:
        raise SystemExit('SHOW_STEP not found once')
    text = text.replace(lines[0] + '\n', '')
    for gone in ('shelf_offer_text', 'SHOW_STEP', 'cart_empty', "gate('choose')", "gate_due('choose')"):
        if gone in text:
            raise SystemExit(f'{gone} still referenced')
    out = text.encode('utf-8')
    SOURCE.write_bytes(out)
    print(f'G1 applied: {len(out)} bytes, sha256 {hashlib.sha256(out).hexdigest()}')


if __name__ == '__main__':
    main()
