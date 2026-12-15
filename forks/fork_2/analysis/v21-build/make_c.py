"""v21 build, stage 3: C′, approval (plan sections 1.3 and 3; C2's reader `veto2`, approved by the user after R2).

C1  A standing refusal is a veto at every checkout. `CartGate.gate` no longer returns go when it ends with a refusal
    standing for the basket (a model failure after a refusal was the way through), and `finish` and `order_proven`
    check it once more just before the checkout call. Only a reply that does not hold, to the same basket, clears it.
    When the gate model fails after a verdict that listed unproven steps, the code's own question runs (C's path).
C2  `veto2` (R2: race shoppers do not say yes; this reading holds none of the 56 passing race orders): a reply holds the
    order if it refuses (v20's HOLD_REPLY), refuses an approval ("I do not approve"), or sets a condition with a figure
    that the cart's total breaks; a reply in a JSON wrapper is read inside it; a message that did not arrive is no reply
    (it is sent again while messages remain, and holds the order if none arrives). `CartGate.reply_holds` (new) is read
    by the gate's model-asked messages, the gate's hold branch and `code_gate`; `Interview.note_reply` records whether
    the last message failed.
C3  The code's question gets only the steps still due (`CartGate.due_steps`, new): a step the verdict shows proven is
    not asked again.

Usage (repository root):  python3 -I -B forks/fork_2/analysis/v21-build/make_c.py
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import stage as S  # noqa: E402

STEPS = [
    ('edit', 'Interview.note_reply',
     r"""        answer = reply.get('observation')
        words = self.spoken(answer)""",
     r"""        answer = reply.get('observation')
        self.reply_failed = isinstance(answer, dict) and bool(answer.get('error'))
        words = self.spoken(answer)"""),
    ('edit', 'CartGate.gate',
     r"""        answered = False
""",
     r"""        answered = False
        failed, last_got, last_unproven = (False, None, [])
"""),
    ('edit', 'CartGate.gate',
     r"""            if got is None:
                break
            answered = True""",
     r"""            if got is None:
                failed = answered
                break
            answered = True"""),
    ('edit', 'CartGate.gate',
     r"""                if stage == 'order' and last and re.search(HOLD_REPLY, last, re.I):""",
     r"""                if stage == 'order' and last and self.reply_holds(last):"""),
    ('edit', 'CartGate.gate',
     r"""            unproven = self.unproven_steps(got, stage, steps)
""",
     r"""            unproven = self.unproven_steps(got, stage, steps)
            last_got, last_unproven = (got, unproven)
"""),
    ('edit', 'CartGate.gate',
     r"""                go, text = self.code_gate(stage, steps, said)
                if go:
                    self.gate_ok.add((stage, self.cart_mark() + f'#{self.version}'))
                return (go, text)""",
     r"""                go, text = self.code_gate(stage, self.due_steps(steps, got, stage), said)
                if go:
                    self.gate_ok.add((stage, self.cart_mark() + f'#{self.version}'))
                return (go, text)"""),
    ('edit', 'CartGate.gate',
     r"""                self.gate_msgs += 1
                said.append(f'Q: {text}\nA: {batch[0][2]}')
                continue""",
     r"""                self.gate_msgs += 1
                said.append(f'Q: {text}\nA: {batch[0][2]}')
                held = self.reply_holds(batch[0][2]) if stage == 'order' else ''
                if held:
                    self.refused_baskets[self.basket_sig()] = held[:300]
                    self.version += 1
                    self.trace.append({'kind': 'gate_reply_holds', 'reply': held[:160]})
                    return (False, 'Before going on, Aura did the steps the request asks for:\n' + '\n'.join(said) + "\nThe shopper's reply holds the order: act on it before going on.")
                continue"""),
    ('edit', 'CartGate.gate',
     r"""        if not answered:
            return self.code_gate(stage, steps, said)
        return (True,""",
     r"""        if not answered:
            return self.code_gate(stage, steps, said)
        stood = self.refusal_stands() if stage == 'order' else ''
        if stood:
            self.trace.append({'kind': 'refusal_stands', 'reply': stood[:160]})
            return (False, f'At the approval step the shopper held this basket ("{stood[:200]}"). Change the cart, or end without a purchase.')
        if failed and last_unproven:
            self.trace.append({'kind': 'gate_code_asks', 'steps': _clip(last_unproven, 120)})
            go, text = self.code_gate(stage, self.due_steps(steps, last_got, stage), said)
            if go:
                self.gate_ok.add((stage, self.cart_mark() + f'#{self.version}'))
            return (go, text)
        return (True,"""),
    ('edit', 'CartGate.code_gate',
     r"""        batch = self.send([(1, '', text)], 1)
        if not batch:
            return (True, done)
        self.gate_msgs += 1
        reply = batch[0][2]
        said.append(f'Q: {text}\nA: {reply}')
        self.trace.append({'kind': 'code_gate', 'stage': stage, 'text': text[:200], 'reply': reply[:200]})
        if any((p.get('reply', True) for p in due)) and re.search(HOLD_REPLY, reply or '', re.I):
            if stage == 'order':
                self.refused_baskets[self.basket_sig()] = str(reply or '')[:300]""",
     r"""        batch = self.send([(1, '', text)], 1)
        while batch and getattr(self, 'reply_failed', False) and self.msg_used < self.msg_limit and (self.left() >= self.limits.gate_steps):
            self.gate_msgs += 1
            said.append(f'Q: {text}\nA: (the message did not arrive)')
            batch = self.send([(1, '', text)], 1)
        if not batch:
            return (True, done)
        self.gate_msgs += 1
        reply = batch[0][2]
        unsent = getattr(self, 'reply_failed', False)
        said.append(f'Q: {text}\nA: {reply}')
        self.trace.append({'kind': 'code_gate', 'stage': stage, 'text': text[:200], 'reply': reply[:200], 'unsent': unsent})
        held = '(the approval message did not arrive)' if unsent else self.reply_holds(reply)
        if any((p.get('reply', True) for p in due)) and held:
            if stage == 'order':
                self.refused_baskets[self.basket_sig()] = held[:300]"""),
    ('edit', 'CartGate.code_gate_text',
     r"""    def code_gate_text(self, stage, due):""",
     r"""    def reply_holds(self, reply) -> str:
        text = str(reply or '')
        if text.strip().startswith('{'):
            try:
                parsed = json.loads(text)
            except ValueError:
                parsed = None
            if isinstance(parsed, dict):
                text = ' '.join((v for v in parsed.values() if isinstance(v, str))) or text
        if re.search(HOLD_REPLY, text, re.I) or re.search("\\b(?:do not|don'?t|not|never)\\s+(?:approve|agree|want (?:it|that|this|the order)|order|buy|place|go ahead|proceed)\\b", text, re.I):
            return text
        cond = re.search('\\b(?:only if|as long as|provided|so long as|unless)\\b[^.]*?(\\d[\\d,]*(?:\\.\\d+)?)', text, re.I)
        if cond:
            figure = float(cond.group(1).replace(',', ''))
            total = self.cart_total()
            low = re.search('\\b(?:below|under|less than|at most|no more than|up to|within|cheaper than)\\b', text, re.I)
            high = re.search('\\b(?:above|over|more than|at least)\\b', text, re.I)
            if total is None or (low and total > figure + 1e-09) or (high and (not low) and (total < figure - 1e-09)):
                return text
        return ''

    def due_steps(self, steps, got, stage):
        if not isinstance(got, dict):
            return steps
        unproven = self.unproven_steps(got, stage, steps)
        shown = [e for e in _items(got.get('steps')) if isinstance(e, dict)]
        proven = {re.sub('[^a-z0-9]+', ' ', str(e.get('step') or '').lower()).strip() for e in shown if e not in unproven}
        return [p for p in steps if re.sub('[^a-z0-9]+', ' ', str(p['step']).lower()).strip() not in proven]

    def code_gate_text(self, stage, due):"""),
    ('edit', 'Ending.finish',
     r"""                if self.finished or self.left() <= 0:
                    return ''
                reply = self.act(buy, args) if go else None""",
     r"""                if self.finished or self.left() <= 0:
                    return ''
                if go and self.refusal_stands():
                    go = False
                    self.trace.append({'kind': 'refusal_stands', 'reply': self.refusal_stands()[:160]})
                reply = self.act(buy, args) if go else None"""),
    ('edit', 'Ending.order_proven',
     r"""        if faults:
            return False
        reply = self.act(buy, args)""",
     r"""        if faults or self.refusal_stands():
            return False
        reply = self.act(buy, args)"""),
]

if __name__ == '__main__':
    S.build('c', S.STAGES / 'agent_v21_a.py', S.recorded('a'), STEPS,
            changed=['Interview.note_reply', 'CartGate.gate', 'CartGate.code_gate', 'Ending.finish', 'Ending.order_proven'],
            added=['CartGate.reply_holds', 'CartGate.due_steps'])
