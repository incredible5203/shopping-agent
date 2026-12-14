"""fork_3 v0, step F1: one ceiling for an episode, checked before every model call
(notes/xing-v2-vs-fork2-wesley-2026-12-14/fork3-plan.md, section 6.2, rules 1-7).

Reads forks/fork_3/agent.py as make_f0.py left it (checked by SHA-256), applies the edits below and writes it back.
Every edit is made inside one named unit (found by syntax tree) and must match there exactly once.

- **Rule 1, one ledger and one ceiling.** `SPEND_SOFT`, `SPEND_HARD`, `V14_SPEND_MORE`, `V14_SPEND_TAIL`,
  `HEAVY_ROOM`, `AUDIT_ROOM` and the interviewer's `KM_SPEND_SOFT`, `KM_SPEND_HARD`, `KM_SPEND_LAST`,
  `KM_HEAVY_ROOM` give way to `SPEND_CEILING`, the run-cost rules' formula with the whole cap
  (`(cap - 0.0067 x tasks) / tasks`, the smaller of qualifying $2 / 30 and the race $5 / 90: $0.0489).
- **Rule 2, a check before each call**, in `Cairn.think` and `KmAsk.think`, for each model of the call's chain.
  The call's kind is read from the head of its first message, matched against the prompt constants up to their
  first placeholder (`GATE` carries `STAGE` within its head); the chain reader is matched before the gate, whose
  head it shares. The estimate
  is the larger of the dearest call of that kind and model seen in the episode and M0's 90th percentile (plan,
  section 3.6); a kind M0 did not see takes the cart judgment's figure for its model, and a plan by the light model
  takes $0.0034 (the dearest long answer of the light model in 3.10).
- **Rule 2a, room for the loop.** The heavy model plans only if, after its estimate, the loop's allowance for the
  request's number of goals and one light cart judgment still fit.
- **Rule 3, a call not made for cost is not a failed call.** `spend_out` marks it. The loop then ends at once
  (`Cairn.turns`), the request reading does not wait to retry, a store note is not counted as missed, and the
  interviewer sends a question only when the reading of its reply fits. `judges()` names only the models that fit,
  so a cart judgment with none goes on the code checks, as the source does when `judges()` is empty.
- **Rule 4, the reserve for the ending**: three gate rounds at the light cart judgment's figure, held only when the
  request names a step due at the order or at the end; the gate's and the note reader's own calls are checked
  against the whole ceiling.
- **Rule 5, a heavy verdict is not undone by a light one.** In `Cairn.check_cart`: a one-line cart that is the
  listing the last heavy review named as better is kept without another review while the requirements have not
  changed; a cart a heavy review turned down, naming a better listing, is turned down once more when it comes back
  unchanged.
- **The soft line in `Cairn.run_calls`.** "A re-read cart is shown to the model instead of checked out once the
  spend passes `SPEND_SOFT`" becomes "once the heavy cart judgment no longer fits", which is what passing
  `SPEND_SOFT` meant in `judges()`.
- **Rule 6, key refusals read as the validator reads them.** Only a 403 "key limit exceeded", or a 402
  "insufficient credits" or "requires more credits" without "can only afford", ends model use. A "can only afford"
  refusal gets one retry with fewer tokens, in both engines. Other 402s are transient.

Usage (repository root): python3 -I -B forks/fork_3/analysis/v0-build/make_f1.py
"""
import ast
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
PATH = ROOT / 'forks/fork_3/agent.py'
F0_SHA = '12c2ef9c03dd383ec899092e02358a5e962ff62f0619cf0345eb34895593b096'

CONSTANTS = '''VALIDATOR_EACH = 0.0067
SPEND_CEILING = min(((cap - VALIDATOR_EACH * tasks) / tasks for cap, tasks in ((2.0, 30), (5.0, 90))))
SPEND_GUESS = {('brief', HEAVY): 0.0058, ('plan', LIGHT): 0.0034, ('judge', HEAVY): 0.0188, ('judge', LIGHT): 0.0007, ('review', HEAVY): 0.0292, ('review', LIGHT): 0.0033, ('alts', HEAVY): 0.0065, ('loop', LIGHT): 0.0015, ('hear', LIGHT): 0.0003, ('shape', LIGHT): 0.0003, ('open', LIGHT): 0.0003, ('note', LIGHT): 0.0005}
SPEND_PLAN = (0.0108, 0.0158, 0.0202, 0.0268, 0.0353)
SPEND_LOOP = (0.0068, 0.0071, 0.0179, 0.0148, 0.029)
SPEND_RESERVE = 3 * 0.0007'''

HELPERS = '''def _spend_kind(messages):
    first = messages[0].get('content') if messages and isinstance(messages[0], dict) else ''
    if isinstance(first, list):
        first = ' '.join((str(part.get('text') or '') for part in first if isinstance(part, dict)))
    head = ' '.join(str(first or '').split())
    for kind, seats in (('loop', (GUIDE,)), ('brief', (BRIEF, READING)), ('plan', (KM_PLAN,)), ('judge', (CHECK_FIT, CHECK)), ('review', (AUDIT,)), ('hear', (KM_HEAR,)), ('note', (KM_NOTE, NOTE)), ('chain', (KM_TRAIL, TRAIL, KM_LINK_CHECK)), ('gate', (GATE,)), ('alts', (KM_ALTS,)), ('shape', (KM_SHAPE, SHAPE)), ('open', (KM_OPEN,))):
        if any((head.startswith(' '.join(seat.split('STAGE')[0].split('COUNT')[0].split())[:48]) for seat in seats)):
            return kind
    return ''


def _spend_side(model):
    return HEAVY if model == HEAVY else LIGHT


def _spend_guess(obj, kind, model):
    side = _spend_side(model)
    if kind == 'plan' and side == HEAVY:
        prior = SPEND_PLAN[min(max(len(obj.items), 1), len(SPEND_PLAN)) - 1]
    else:
        prior = SPEND_GUESS.get((kind, side), SPEND_GUESS['judge', side])
    return max(prior, (obj.__dict__.get('spend_seen') or {}).get((kind, side), 0.0))


def _spend_fits(obj, kind, model):
    held = 0.0 if kind in ('gate', 'note') or not any((p.get('when') in ('order', 'end') for p in obj.process if isinstance(p, dict))) else SPEND_RESERVE
    room = SPEND_CEILING - held - obj.cost
    guess = _spend_guess(obj, kind, model)
    if guess > room:
        return False
    if kind == 'plan' and _spend_side(model) == HEAVY:
        return guess + SPEND_LOOP[min(max(len(obj.items), 1), len(SPEND_LOOP)) - 1] + SPEND_GUESS['judge', LIGHT] <= room
    return True


def _spend_note(obj, kind, model, cost):
    seen = obj.__dict__.setdefault('spend_seen', {})
    side = _spend_side(model)
    seen[kind, side] = max(seen.get((kind, side), 0.0), cost)


def _key_spent(status, text):
    low = str(text or '').lower()
    return status == 403 and 'key limit exceeded' in low or (status == 402 and ('insufficient credits' in low or 'requires more credits' in low) and 'can only afford' not in low)


def _afford_cap(text, tokens):
    found = re.search('can only afford (\\\\d+)', str(text or '').lower())
    return int(found.group(1)) - 64 if found and int(found.group(1)) > 128 else max(1, tokens // 2)


'''

CAIRN_THINK = '''    def think(self, messages: list[dict[str, Any]], models: list[str], max_tokens: int, tools: list[dict[str, Any]] | None=None) -> dict[str, Any] | None:
        kind = _spend_kind(messages)
        self.__dict__['spend_out'] = False
        priced = tried = False
        for model in models:
            if self.calls >= ALL_CALLS:
                return None
            if self.model_room() < CALL_FLOOR:
                return None
            if not _spend_fits(self, kind, model):
                priced = True
                continue
            tried = True
            self.calls += 1
            tries = busy = 0
            shrunk = False
            while True:
                before = self.cost
                message, status = self.call_model(model, messages, max_tokens, tools)
                if self.cost > before:
                    _spend_note(self, kind, model, self.cost - before)
                if message is not None:
                    self.__dict__['spend_model'] = model
                    return message
                said = str(self.__dict__.get('refusal_text') or '').lower()
                if status == 402 and 'can only afford' in said and (not shrunk):
                    shrunk = True
                    self.__dict__['token_cap'] = _afford_cap(said, max_tokens)
                    continue
                if status == BUSY:
                    wait = BUSY_WAITS[min(busy, len(BUSY_WAITS) - 1)]
                    spent = self.__dict__.get('busy_waited', 0.0)
                    if busy >= BUSY_TRIES or spent + wait > BUSY_TOTAL or self.model_room() - wait * 1.2 < CALL_FLOOR or (self.cart_ids() and self.clock() + wait * 1.2 > LAST_TURN):
                        break
                    self.__dict__['busy_waited'] = spent + wait
                    busy += 1
                    time.sleep(wait * (0.8 + 0.4 * random.random()))
                    continue
                passing = status is None or status in (408, 425, 429) or (status == 402 and (not _key_spent(status, said)) and ('can only afford' not in said)) or (isinstance(status, int) and status >= 500)
                if not passing or tries >= (1 if status in (None, 408) else len(WAITS)) or self.waited + WAITS[tries] > WAIT_TOTAL:
                    break
                if self.model_room() - WAITS[tries] * 1.2 < CALL_FLOOR:
                    break
                pause = WAITS[tries] * (0.8 + 0.4 * random.random())
                self.waited += WAITS[tries]
                tries += 1
                time.sleep(pause)
            if _key_spent(status, self.__dict__.get('refusal_text')):
                self.no_credit = True
                return None
        self.__dict__['spend_out'] = priced and (not tried)
        return None
'''

KM_THINK = '''    def think(self, messages: list[dict[str, Any]], models: list[str], max_tokens: int, tools: list[dict[str, Any]] | None=None) -> dict[str, Any] | None:
        kind = _spend_kind(messages)
        self.__dict__['spend_out'] = False
        priced = tried = False
        for model in models:
            if self.calls >= KM_ALL_CALLS or self.no_credit:
                return None
            if not _spend_fits(self, kind, model):
                priced = True
                continue
            rest = max(0.0, self.calm_at - time.monotonic())
            if self.model_room() - rest < KM_CALL_FLOOR:
                return None
            if rest:
                time.sleep(rest)
            tried = True
            before = self.cost
            message = self.call_model(model, messages, max_tokens, tools)
            if self.cost > before:
                _spend_note(self, kind, model, self.cost - before)
            if message is not None:
                self.__dict__['spend_model'] = model
                return message
        self.__dict__['spend_out'] = priced and (not tried)
        return None
'''

UNITS = {
    'Cairn.judges': '''    def judges(self) -> list[str]:
        return [model for model in (HEAVY, LIGHT) if _spend_fits(self, 'judge', model)]
''',
    'KmAsk.judges': '''    def judges(self) -> list[str]:
        return [model for model in (KM_HEAVY, KM_LIGHT) if _spend_fits(self, 'judge', model)]
''',
    'Cairn.think': CAIRN_THINK,
    'KmAsk.think': KM_THINK,
}

EDITS = [
    ('Cairn.call_model', """            max_tokens = max(max_tokens, HAIKU_ROOM)
""", """            max_tokens = max(max_tokens, HAIKU_ROOM)
        max_tokens = min(max_tokens, self.__dict__.pop('token_cap', max_tokens))
"""),
    ('Cairn.call_model', """        failure = result.error or {}
""", """        failure = result.error or {}
        self.__dict__['refusal_text'] = str(error.get('body') or failure.get('body') or '')
"""),
    ('KmAsk.call_model', """            max_tokens = max(max_tokens, HAIKU_ROOM)
""", """            max_tokens = max(max_tokens, HAIKU_ROOM)
        max_tokens = min(max_tokens, self.__dict__.pop('token_cap', max_tokens))
"""),
    ('KmAsk.call_model', """        with self.model_lock:
            if _busy(status, text):""", """        if status == 402 and 'can only afford' in text.lower() and (not self.__dict__.get('afford_retry')):
            self.__dict__['afford_retry'] = True
            self.__dict__['token_cap'] = _afford_cap(text, max_tokens)
            try:
                return self.call_model(model, messages, max_tokens, tools)
            finally:
                self.__dict__['afford_retry'] = False
        with self.model_lock:
            if _busy(status, text):"""),
    ('KmAsk.call_model', """            elif status == 401 or (status in (402, 403) and (any((words in text.lower() for words in KM_KEY_SPENT)) or self.failed + 1 >= KM_KEY_STOP)):""",
     """            elif status == 401 or _key_spent(status, text):"""),
    ('Cairn.read_request_now', """        while not brief and not self.no_credit and self.calls < ALL_CALLS and self.clock() < BRIEF_BY:""",
     """        while not brief and not self.no_credit and self.calls < ALL_CALLS and self.clock() < BRIEF_BY and (not self.__dict__.get('spend_out')):"""),
    ('Cairn.check_cart', """    def check_cart(self, ids: list[str] | None=None, limit: float=SPEND_SOFT, others: bool=True) -> str:""",
     """    def check_cart(self, ids: list[str] | None=None, others: bool=True) -> str:"""),
    ('Cairn.check_cart', """        seen = key + ('#settled' if self.settle_refs() else '')
""", """        seen = key + ('#settled' if self.settle_refs() else '')
        named = self.__dict__.get('heavy_named')
        if named and named[0] == self.version and ids == [named[1]] and (key not in self.checked):
            self.checked.update((key, seen))
            self.verdicts[key] = True
            return ''
        held = self.__dict__.get('heavy_held') or {}
        if key in held and seen in self.checked:
            return 'The careful review turned this same cart down, and it has not changed since: ' + held.pop(key)
"""),
    ('Cairn.check_cart', """        if seen in self.checked or not self.judges(limit) or (not ids):""",
     """        if seen in self.checked or not self.judges() or (not ids):"""),
    ('Cairn.check_cart', """        judges = self.judges(limit)
""", """        judges = self.judges()
"""),
    ('Cairn.check_cart', """HEAVY in self.judges(limit) else []""", """HEAVY in self.judges() else []"""),
    ('Cairn.check_cart', """        return text + '. Fix the cart (or show the review is wrong by re-reading the records), then check out.'""",
     """        text += '. Fix the cart (or show the review is wrong by re-reading the records), then check out.'
        if better and self.__dict__.get('spend_model') == HEAVY:
            self.__dict__['heavy_named'] = (self.version, better[0])
            self.__dict__.setdefault('heavy_held', {})[key] = text
        return text"""),
    ('Cairn.trail', """(self.cost < SPEND_HARD)""", """(self.cost < SPEND_CEILING)"""),
    ('Cairn.trail', """[LIGHT] + ([HEAVY] if self.cost + HEAVY_ROOM <= SPEND_HARD else [])""", """[LIGHT, HEAVY]"""),
    ('Cairn.audit_call', """[LIGHT] if self.cost < SPEND_HARD + AUDIT_ROOM else []""", """[LIGHT]"""),
    ('Cairn.run', """        self.work(LOOP_CALLS, SPEND_HARD)""", """        self.work(LOOP_CALLS, SPEND_CEILING)"""),
    ('Cairn.run', """self.work(self.loop_calls + 10, SPEND_HARD + 0.01)""", """self.work(self.loop_calls + 10, SPEND_CEILING)"""),
    ('Cairn.turns', """(self.cost < spend_cap or (V14_SPEND_TAIL and self.cost < max(spend_cap, SPEND_HARD + V14_SPEND_MORE) and len(set(self.cart_ids())) < len(self.items) and self.left() > self.tail() + 8))""",
     """(self.cost < spend_cap)"""),
    ('Cairn.turns', """            if message is None:
                self.misses += 1""", """            if message is None:
                if self.__dict__.get('spend_out'):
                    break
                self.misses += 1"""),
    ('KmAsk.send', """            reply = self.act(tool, args)""", """            if not _spend_fits(self, 'hear', KM_LIGHT):
                break
            reply = self.act(tool, args)"""),
    ('KmAsk.take_note', """        if got is None and not (self.no_credit or self.broke) and self.note_misses.get(note, 0) < 2:""",
     """        if got is None and (not (self.no_credit or self.broke or self.__dict__.get('spend_out'))) and self.note_misses.get(note, 0) < 2:"""),
]

MODULE = [
    ("""SPEND_SOFT = 0.055
SPEND_HARD = 0.07
""", CONSTANTS + '\n'),
    ("""AUDIT_ROOM = 0.01
""", ''),
    ("""V14_SPEND_TAIL = True
""", ''),
    ("""V14_SPEND_MORE = 0.012
""", ''),
    ("""HEAVY_ROOM = 0.02
""", ''),
    ("""KM_SPEND_SOFT, KM_SPEND_HARD, KM_SPEND_LAST, KM_HEAVY_ROOM = 0.055, 0.07, 0.082, 0.02
""", ''),
    ("""KM_FAIL_PAUSES, KM_KEY_STOP = (8.0, 20.0, 40.0), 3
""", """KM_FAIL_PAUSES = (8.0, 20.0, 40.0)
"""),
    ("""KM_KEY_SPENT = ('key limit exceeded', 'insufficient credits', 'requires more credits')
""", ''),
    ("""

class Item:
""", "\n\n" + HELPERS + """class Item:
"""),
]
TRAIL_UNIT_MARK = 'KM_TRAIL, seat_input'
GONE = ('SPEND_SOFT', 'SPEND_HARD', 'V14_SPEND_MORE', 'V14_SPEND_TAIL', 'HEAVY_ROOM', 'AUDIT_ROOM', 'KM_SPEND_SOFT', 'KM_SPEND_HARD',
        'KM_SPEND_LAST', 'KM_HEAVY_ROOM', 'KM_KEY_SPENT', 'KM_KEY_STOP')


def locate(text):
    tree = ast.parse(text)
    out = {}
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            out[n.name] = n
        elif isinstance(n, ast.ClassDef):
            for m in n.body:
                if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    out[f'{n.name}.{m.name}'] = m
    return out


def segment(text, node):
    lines = text.split('\n')
    start = min([node.lineno] + [d.lineno for d in node.decorator_list]) - 1
    return '\n'.join(lines[:start]) + '\n', '\n'.join(lines[start:node.end_lineno]) + '\n', '\n'.join(lines[node.end_lineno:])


def edit_unit(text, name, old, new):
    head, body, tail = segment(text, locate(text)[name])
    assert body.count(old) == 1, (name, old[:60], body.count(old))
    return head + body.replace(old, new) + tail


def main():
    raw = PATH.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == F0_SHA, 'forks/fork_3/agent.py is not the F0 stage'
    text = raw.decode('utf-8')
    before = locate(text)
    for name, new in UNITS.items():
        head, _, tail = segment(text, locate(text)[name])
        text = head + new + tail
    for name, old, new in EDITS:
        text = edit_unit(text, name, old, new)
    callers = 0
    for name in [n for n, node in locate(text).items() if 'SPEND_HARD' in ast.unparse(node) and 'check_cart' in ast.unparse(node)]:
        head, body, tail = segment(text, locate(text)[name])
        callers += body.count(', SPEND_HARD)') + body.count(', SPEND_HARD, others=False)')
        body = body.replace(', SPEND_HARD, others=False)', ', others=False)').replace(', SPEND_HARD)', ')')
        text = head + body + tail
    reread = [n for n, node in locate(text).items() if 'reread and self.cost > SPEND_SOFT' in ast.unparse(node)]
    assert len(reread) == 1, reread
    text = edit_unit(text, reread[0], """if reread and self.cost > SPEND_SOFT:""", """if reread and HEAVY not in self.judges():""")
    km_trail = [n for n, node in locate(text).items() if n.startswith('KmAsk.') and TRAIL_UNIT_MARK in ast.unparse(node)]
    assert len(km_trail) == 1, km_trail
    text = edit_unit(text, km_trail[0], """(self.cost < KM_SPEND_HARD)""", """(self.cost < SPEND_CEILING)""")
    text = edit_unit(text, km_trail[0], """[KM_LIGHT] + ([KM_HEAVY] if self.cost + KM_HEAVY_ROOM <= KM_SPEND_HARD else [])""", """[KM_LIGHT, KM_HEAVY]""")
    for old, new in MODULE:
        assert text.count(old) == 1, old[:60]
        text = text.replace(old, new)
    tree = ast.parse(text)
    left = sorted({n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and n.id in GONE})
    assert not left, left
    after = locate(text)
    changed = sorted(n for n in after if n in before and ast.dump(after[n]) != ast.dump(before[n]))
    added = sorted(n for n in after if n not in before)
    PATH.write_text(text, encoding='utf-8')
    data = PATH.read_bytes()
    print(f'check_cart callers that passed SPEND_HARD: {callers}; interviewer trail unit: {km_trail[0]}')
    print(f'units changed ({len(changed)}): {", ".join(changed)}')
    print(f'units added ({len(added)}): {", ".join(added)}')
    print(f'written: {PATH.relative_to(ROOT)}: {len(data)} bytes, SHA-256 {hashlib.sha256(data).hexdigest()}')


if __name__ == '__main__':
    main()
