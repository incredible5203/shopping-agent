"""fork_3 v6: v5 with C0, C1, C2 and C3 of the approved v6 plan (forks/fork_3/update-plan-agent-v6-2026-12-15.md).

Reads v5's bytes (forks/fork_3/agent.py, checked by SHA-256 against agent_v5.py), applies the edits below and writes it
back. Each edit is made inside one named unit (found by syntax tree) and must match there exactly once.

- **C1, the receipt check on the agent's own model of the write.**
  - `note_cart`'s computation becomes the pure `_cart_after`, used by `note_cart` and by `cart_took`.
  - Each written line gets its own expected count (set or whole-cart: the target; addition: old plus units; removal:
    old less units).
  - `_receipt_read` reads answer lines by value: a line is an object naming one known listing; values under price
    words and metadata or intent keys are left out, and so is a value equal to the listing's known price (as written
    or x100) unless its key is a count word; exactly one candidate left is the held count, otherwise the line is
    unclear.
  - `_receipt` gives one of four verdicts: taken, other (the store states other counts: they become the record),
    refused, unknown (kept as pending, apart from the record).
  - `cart_took` keeps its boolean contract (taken = True) and does the recording for other and unknown itself; a bare
    flag after a short or excess receipt for the same listing is unknown; a write naming no known listing is unknown.
  - `cart_calls` sends no additive write for a pending listing; the model's additive write of one is held.
  - The gate's own store calls go through the same check.
- **C0, one final check before any purchase** (`buy_faults`, `buy_repair`), at the buy tool's choke point in `act`
  and before the model's checkout in `run_calls`:
  - no unconfirmed cart change;
  - every count as asked (`count_fixes`);
  - no held listing that breaks a known requirement: a limit it breaks, or an exclusion whose value it holds exactly
    (`_shuns_ok(..., hard=True)`: the same words or joined form, or the count rule; a value with another qualifier,
    such as 'PU leather' against 'not leather', is not enough to block, as the replica labels such orders correct);
  - an approval duty met for the cart as it is now.

  One repair is tried through the tools (a cart read, an idempotent rewrite, the count fix); otherwise the buy is not
  sent. The buy is recognised by `is_buy` and not `is_refuse`, so a finishing tool shared with the decline is not
  blocked when it declines (v5's A1' compared the tool name only).
- **C2, approval from the shopper's answer.**
  - An approval duty is an order-stage step with messages above 0 that asks for approval, permission, consent, a go-
    ahead, or confirmation of the order (`APPROVAL_STEP`).
  - The gate proves it only when every due step is reported done with proof lines, and one proof line is a message to
    the shopper after the cart last changed and after any hold, whose reply is not a deferral or a refusal.
  - Store results never prove it. The proof is kept with the cart's signature (`approved_sig`). Without proof the gate
    does not pass, with or without a hold.
- **Room.** The 22 KmAsk methods whose syntax trees equal Cairn's are taken from Cairn after the class (one loop),
  instead of a second copy (the class attribute itself, so a `staticmethod` stays one); a method's `self.x` calls
  resolve on the object either way.
- **C3, exclusions accepted only on clear evidence** (`_shuns_ok` rewritten):
  - three forms on both sides alike: words with a light stem, joined forms, and the property's own words kept;
  - numbers with the same unit word compared as numbers;
  - count words against an item count above 1 in the property's own field (`6-pack`, `pack of 6`; not the pieces
    inside one pack);
  - otherwise accept only when nothing is shared.

Usage (from private/oro): python3 -I -B forks/fork_3/analysis/v6-build/make_v6.py
"""
import ast
import hashlib
import io
import tokenize
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
PATH = ROOT / 'forks/fork_3/agent.py'
V5_SHA = 'e035879610416604dfb0538a5ee4e5998e8ce0aef539ddbe36a5284433f501f5'

SHUNS = r'''def _shuns_ok(block, need, hard=False):
    prop, _, value = str(need).partition(':')
    shun = re.fullmatch('\\s*(?:not|no|without|anything but|anything except|other than|except|excluding)\\s+(.+?)\\s*', value, re.I)
    if not shun or not prop.strip() or re.match('(?:to\\s+)?(?:more|less|fewer|greater|larger|smaller|bigger|higher|lower|longer|shorter|wider|narrower|taller|heavier|lighter|older|newer|thicker|thinner|over|under|above|below|beyond|exceed\\w*|cheaper|dearer|than|up to|at most|at least)\\b', shun.group(1), re.I) or _v16_limit_state(block, need) == 'broken':
        return None
    norm = lambda text: re.sub('(?<=\\d)(?=[a-z])|(?<=[a-z])(?=\\d)', ' ', re.sub('[,/;|()\\[\\]"{}:]', ' ', _words(' '.join(map(str, text)) if isinstance(text, (list, tuple)) else text))).split()
    stem = lambda w: re.sub('(?:ing|ed|es|e|s)$', '', w) if len(w) > 3 and (not w.isdigit()) else w
    own = {stem(w) for w in _words(prop).split()}
    filler = {'a', 'an', 'the', 'any', 'of'}
    alts = [[stem(w) for w in norm(part) if w not in filler] for part in re.split('\\s*(?:,|/|\\bor\\b|\\bnor\\b|\\band\\b)\\s*', shun.group(1)) if part.strip()]
    fields = [(k, v) for k, v in block.items() if isinstance(v, (str, int, float, list, tuple)) and (not isinstance(v, bool)) and str(v).strip() and (not re.fullmatch('\\s*(?:not specified|unspecified|unknown|n/?a|none|-+|\\?+)\\s*', str(v), re.I))]
    named = [[stem(w) for w in norm(v)] for k, v in fields if _names(_spelled(prop), _spelled(k))]
    if not alts or not all((set(a) - own for a in alts)) or not named:
        return None
    counted = [int(n) for k, v in fields if _names(_spelled(prop), _spelled(k)) for g in re.findall('(\\d+)\\s*-?\\s*(?:pieces?|pcs|packs?|count|ct)\\b|\\bpack of (\\d+)|\\bx\\s*(\\d+)\\b', ' '.join(map(str, v)) if isinstance(v, (list, tuple)) else str(v), re.I) for n in g if n]
    unknown = False
    for alt in alts:
        content = [w for w in alt if w not in own]
        whole = ''.join(alt)
        if any((re.fullmatch('multi(?:pack)?|bundl|pair|set|twin|doubl', w) for w in content)) and any((n > 1 for n in counted)):
            return False
        for words in named:
            joined = ''.join(words)
            nums_a = {w for w in content if w.isdigit()}
            nums_v = {w for w in words if w.isdigit()}
            if set(content) <= set(words) or (len(whole) >= 3 and whole in joined) or (len(''.join(content)) >= 3 and ''.join(content) in joined):
                if not hard or sorted(content) == sorted((w for w in words if w not in own)) or whole == joined or ''.join(content) == joined:
                    return False
                unknown = True
                continue
            rest_a = [w for w in content if not w.isdigit()]
            rest_v = [w for w in words if not w.isdigit() and w not in own]
            if nums_a and nums_v and nums_a != nums_v:
                rest_a = [w for w in rest_a if w not in words]
            if set(rest_a) & set(rest_v) or any((len(x) >= 3 and len(y) >= 3 and (x.startswith(y) or y.startswith(x)) for x in rest_a for y in rest_v)) or (len(joined) >= 3 and len(''.join(rest_a)) >= 3 and joined in ''.join(rest_a)) or (nums_a and nums_a == nums_v) or not (rest_v or nums_v):
                unknown = True
    return None if unknown else True


def _cart_sig(obj):
    return '|'.join(sorted((f'{i}*{obj.held_units(i) or 0}' for i in obj.cart_ids())))


RECEIPT_PRICE = '\\b(?:price\\w*|cost\\w*|fees?|charge\\w*|cents?|dollars?|usd|due|paid|spend\\w*)\\b'
RECEIPT_META = '\\b(?:stock|left|avail\\w*|limit\\w*|max\\w*|min\\w*|request\\w*|want\\w*|target\\w*|desire\\w*|asked|remain\\w*|cap|capacity|index|position|rank|seq\\w*|page|rating\\w*|review\\w*|stars?|score|year|days?|weeks?|months?|hours?|warrant\\w*|weight|size|dimensions?|length|width|height|ship\\w*|deliver\\w*|sold)\\b'
RECEIPT_COUNT = '\\b(?:qty|quant\\w*|count|units?|pieces?|pcs|number|how many|volume)\\b'
APPROVAL_STEP = '\\b(?:approv\\w*|permission|consent\\w*|go.?ahead|green light|sign.?off|authori[sz]\\w*|agree\\w*|ok(?:ay)? (?:to|with)|confirm\\w* (?:\\w+ ){0,2}(?:order|purchase|cart|basket|checkout|buy\\w*))'
NOT_YET = "\\b(?:not yet|don'?t|do not|wait|hold on|hold off|more time|not sure|unsure|rather not|cancel|stop|nope|later)\\b|^\\W*no\\b(?!\\s+(?:problem|worries))"


def _cart_after(cart, spec, rows, sets, args):
    removal = False
    for key, value in args.items():
        options = (spec.get(key) or {}).get('enum')
        if isinstance(options, list) and len(options) >= 2 and (value in options[1:]):
            removal = True
    loose_count = next((_count(v) for v in args.values() if _count(v) is not None and (not isinstance(v, str))), None)
    lines = []
    whole = False
    for key, value in args.items():
        if isinstance(value, list):
            shape = (spec.get(key) or {}).get('items') or {}
            if not value and isinstance(shape, dict) and (shape.get('type') == 'object' or 'properties' in shape):
                whole = True
            for line in value:
                if isinstance(line, dict):
                    whole = True
                    ident = next((v for v in line.values() if isinstance(v, str) and v in rows), None)
                    count = next((_count(v) for v in line.values() if _count(v) is not None and (not isinstance(v, str))), 1)
                    if ident:
                        lines.append((ident, count))
                elif isinstance(line, str) and line in rows:
                    lines.append((line, loose_count))
        elif isinstance(value, str) and value in rows:
            lines.append((value, loose_count))
    if whole:
        return ({i: c for i, c in lines if c and c > 0}, [i for i, _ in lines], True, removal)
    after = dict(cart)
    for ident, count in lines:
        have = after.get(ident, 0)
        if removal:
            have = have - (count or 1) if any(('integer' in _kinds(v) for v in spec.values() if isinstance(v, dict))) else have - count if count else 0
        elif sets:
            have = count if count is not None else 1
        else:
            have = have + (count if count is not None else 1)
        if have > 0:
            after[ident] = have
        else:
            after.pop(ident, None)
    return (after, [i for i, _ in lines], False, removal)


def _receipt_read(seen, known, prices):
    flags, echo, lines, listed, stack = (set(), set(), {}, False, [(seen, 0, False, '')])
    while stack:
        node, depth, inside, parent = stack.pop()
        if isinstance(node, dict):
            if not inside and (any((value and re.search(FAIL_KEY, str(key), re.I) for key, value in node.items())) or list(node.values()) == [False]):
                return None
            ids = [v for v in node.values() if isinstance(v, str) and v in known]
            echo |= set(ids)
            nums = [(_words(k), c) for k, c in node.items() if isinstance(c, int) and (not isinstance(c, bool)) and (not re.search(RECEIPT_PRICE, _words(k))) and (not re.search(RECEIPT_META, _words(k)))]
            if len(ids) == 1 and nums and (not re.search(RECEIPT_META, _words(parent))):
                price = prices.get(ids[0])
                keep = [(k, c) for k, c in nums if re.search(RECEIPT_COUNT, k) or not (isinstance(price, (int, float)) and c in (price, round(price * 100)))]
                if len(keep) > 1:
                    keep = [(k, c) for k, c in keep if re.search(RECEIPT_COUNT, k)]
                lines.setdefault(ids[0], []).append(keep[0][1] if len(keep) == 1 else None)
            flags |= {v for v in node.values() if isinstance(v, bool)} | {True for v in node.values() if not inside and isinstance(v, str) and re.fullmatch('\\s*(?:ok|okay|success|successful|succeeded|added|done|accepted|applied|updated)\\W*', v, re.I)}
            kids, inner = (list(node.items()), inside)
        elif isinstance(node, list):
            listed = True
            kids, inner = ([(parent, v) for v in node], True)
        else:
            continue
        if depth < 4:
            stack += [(v, depth + 1, inner, str(k)) for k, v in kids if isinstance(v, (dict, list))]
    return (flags, echo, lines, listed)


def _receipt(expect, prior, whole, seen, known, prices, view=False):
    got = _receipt_read(seen, known, prices)
    if got is None:
        return ('refused', {})
    flags, echo, lines, listed = got
    if not expect:
        return ('unknown', {})
    have = [i for i in expect if i in lines]
    if not have:
        if any((expect[i] > 0 for i in expect)):
            if lines or (view and listed):
                return ('refused', {})
            if True in flags or all((i in echo for i in expect)):
                return ('taken', {})
            return ('unknown', {})
        return ('taken', {}) if listed or True in flags else ('unknown', {})
    if whole and any((expect[i] > 0 and i not in lines for i in expect)):
        return ('unknown', {})
    stated = {}
    for i, found in lines.items():
        if i in expect or whole:
            if None in found or len(set(found)) != 1:
                return ('unknown', {})
            stated[i] = found[0]
        elif view and None not in found and len(set(found)) == 1:
            stated[i] = found[0]
    for i in expect:
        stated.setdefault(i, 0)
    if all((stated.get(i) == prior.get(i, 0) and expect[i] < prior.get(i, 0) for i in expect)):
        return ('refused', {})
    if all((stated.get(i, 0) == expect.get(i, 0) for i in stated if i in expect or whole)):
        return ('taken', stated)
    return ('other', stated)
'''

CART_TOOK = r'''    def cart_took(self, name: str, args: dict[str, Any], seen: Any, look: bool=True) -> bool:
        spec = self.schemas.get(name, {}).get('properties') or {}
        prior = dict(self.cart_lines)
        after, written, whole, _ = _cart_after(prior, spec, self.rows, self.cart_sets(name), args)
        expect = {i: after.get(i, 0) for i in written}
        if whole:
            expect.update({i: 0 for i in prior if i not in after})
        prices = {i: self.price_of(i) for i in set(expect) | set(prior)}
        short = self.__dict__.setdefault('cart_short', {})
        pend = self.__dict__.setdefault('cart_pending', {})
        verdict, stated = _receipt(expect, prior, whole, seen, self.rows, prices)
        if verdict == 'taken' and (not stated) and any((i in short for i in expect)):
            verdict = 'unknown'
        view = self.roles.get('cart_view')
        if verdict == 'unknown' and expect and look and view and (view in self.schemas) and (self.left() > self.tail() + 1):
            faults: list[str] = []
            out = self.act(view, _shape({}, self.schemas.get(view), 'args', faults)) if not faults else None
            if out is not None:
                verdict, stated = _receipt(expect, prior, whole, out.get('observation'), self.rows, prices, True)
                if verdict == 'taken' and (not stated):
                    verdict = 'unknown'
        tally = self.__dict__.setdefault('receipts', {})
        tally[verdict] = tally.get(verdict, 0) + 1
        if verdict == 'taken':
            for i in expect:
                pend.pop(i, None)
                if i in stated:
                    short.pop(i, None)
            return True
        if verdict == 'other':
            self.note_stated(stated, whole)
            for i in expect:
                pend.pop(i, None)
            for i, units in stated.items():
                if i in expect and units != expect[i]:
                    short[i] = self.step
                else:
                    short.pop(i, None)
            return False
        if verdict == 'unknown':
            for i, units in expect.items():
                pend[i] = (self.step, units)
        return False

    def note_stated(self, stated: dict[str, int], whole: bool) -> None:
        self.cart_touched = True
        self.cart_at = self.step
        if whole:
            self.cart_lines = {}
        for ident, units in stated.items():
            self.line_at[ident] = self.step
            if units and units > 0:
                _v18_mark_cart(self, ident)
                self.cart_lines[ident] = units
            else:
                self.cart_lines.pop(ident, None)

    def settle_pending(self) -> None:
        pend = self.__dict__.get('cart_pending') or {}
        if not pend or self.cart_view is None or self.cart_seen_at < self.cart_at or any((self.cart_seen_at <= at for at, _ in pend.values())):
            return
        shown = _dump(self.cart_view)
        for ident in list(pend):
            units = self.held_units(ident) if ident in shown else 0
            if units and units > 0:
                self.cart_lines[ident] = units
            else:
                self.cart_lines.pop(ident, None)
            pend.pop(ident, None)
            (self.__dict__.get('cart_short') or {}).pop(ident, None)

    def approval_due(self) -> bool:
        return any((p['when'] == 'order' and p['messages'] > 0 and re.search(APPROVAL_STEP, p['step'], re.I) for p in self.process))

    def buy_faults(self) -> list[str]:
        self.settle_pending()
        out: list[str] = []
        pend = self.__dict__.get('cart_pending') or {}
        if pend:
            out.append('the store did not confirm an earlier cart change (' + ', '.join(sorted(pend)) + ')' + (f": read the cart with {self.roles.get('cart_view')} first" if self.roles.get('cart_view') in self.schemas else ''))
        try:
            out += [f'{i} is held at {have} units where {want} are asked' for i, have, want in self.count_fixes()]
        except Exception:
            pass
        cat = self.category_key()
        for ident in self.cart_ids():
            if (self.held_units(ident) or 0) <= 0:
                continue
            label = str((self.rows.get(ident) or {}).get(cat) or '') if cat else ''
            owners = [1] if len(self.items) == 1 else [n for n, item in enumerate(self.items, 1) if label and self.owns(item, label)]
            block = _fact_block(self.full.get(ident) or {}) or {}
            if len(owners) != 1 or not block:
                continue
            for owner, need in self.needs_now():
                if owner == owners[0] and (_shuns_ok(block, need, True) is False or _v16_limit_state(block, need) == 'broken'):
                    out.append(f'{ident} does not meet "{need}"')
        if self.approval_due() and self.__dict__.get('approved_sig') != _cart_sig(self):
            out.append('the shopper has not approved the order for the cart as it is now')
        return out

    def buy_repair(self, faults: list[str]) -> None:
        cart, view = (self.roles.get('cart') or '', self.roles.get('cart_view'))
        pend = self.__dict__.get('cart_pending') or {}
        if pend and view and view in self.schemas and self.left() > self.tail() + 1:
            bad: list[str] = []
            out = self.act(view, _shape({}, self.schemas.get(view), 'args', bad)) if not bad else None
            if out is not None:
                self.cart_view = out.get('observation')
                self.cart_seen_at = self.step
                self.settle_pending()
        elif pend and cart in self.schemas and (self.cart_sets(cart) or _v21_list_cart(self)) and self.left() > self.tail() + 2:
            calls = self.cart_calls({**{i: self.cart_lines[i] for i in self.cart_ids() if i in self.cart_lines}, **{i: u for i, (_, u) in pend.items() if u > 0}}, [i for i, (_, u) in pend.items() if u <= 0 and i in self.cart_lines])
            for args in calls or []:
                bad = []
                args = _shape(args, self.schemas.get(cart), 'args', bad)
                reply = self.act(cart, args) if not bad else None
                if reply is None or self.finished or not self.cart_took(cart, args, reply.get('observation'), False):
                    break
                self.note_cart(cart, args)
        if self.finished:
            return
        try:
            wrong = self.count_fixes()
        except Exception:
            wrong = []
        if wrong and self.left() > self.tail() + 2:
            _v21_fix_counts(self, wrong)
'''

NOTE_CART = r'''    def note_cart(self, name: str, args: dict[str, Any]) -> None:
        self.cart_touched = True
        self.cart_at = self.step
        after, written, _, _ = _cart_after(self.cart_lines, self.schemas.get(name, {}).get('properties') or {}, self.rows, self.cart_sets(name), args)
        for ident in written:
            self.line_at[ident] = self.step
            _v18_mark_cart(self, ident)
        self.cart_lines = after
'''

GATE = r'''    def gate(self, stage: str) -> tuple[bool, str]:
        steps = [p for p in self.process if p['when'] == stage]
        held = stage == 'order' and self.__dict__.get('order_hold') is not None and self.__dict__.get('order_hold') == _cart_sig(self)
        duty = stage == 'order' and self.approval_due() and self.__dict__.get('approved_sig') != _cart_sig(self)
        if not steps or self.finished or (not self.gate_due(stage) and (not held) and (not duty)):
            return (True, '')
        refusal = 'The shopper has not approved the order for this cart: ask for approval of the cart as it is, or change it, before checking out.'
        if duty and (self.msg_used >= self.msg_limit or self.left() < 2):
            return (False, refusal + ' No message is left for that: end without a purchase.')
        approved = False
        ending = {self.roles.get('buy'), self.roles.get('refuse')} - {None}
        tools = [f"- {t['function']['name']}: {t['function'].get('description', '')} | parameters: {_dump(t['function'].get('parameters') or {})}" for t in self.tools if t['function']['name'] not in ending]
        said: list[str] = []
        nudged = False
        stated = self.tell_total(steps) if stage == 'order' else ''
        if stated:
            said.append(stated)
        for _ in range(GATE_ROUNDS):
            prompt = GATE.replace('STAGE', 'place the order' if stage == 'order' else 'end without a purchase') + '\n\nREQUEST:\n' + self.request + '\n\nSTEPS DUE NOW:\n' + '\n'.join((f"- {p['step']}" for p in steps)) + '\n\nLEDGER:\n' + self.ledger() + '\n\nCART NOW: ' + self.gate_cart(steps) + '\n\nRECORD (messages and step calls so far):\n' + ('\n'.join((f'{i}. {line}' for i, line in enumerate(self.done_log, 1))) or '(nothing yet)') + ('\n\nSTORE NOTES SEEN:\n' + '\n'.join(self.notes[-4:]) if self.notes else '') + f"\n\nMESSAGES LEFT: {max(0, self.msg_limit - self.msg_used)}   STEPS LEFT: {self.left()} (the {('order' if stage == 'order' else 'ending')} itself takes one)" + '\n\nTOOLS:\n' + '\n'.join(tools)
            got = self.ask_json(prompt, [HEAVY, LIGHT] if nudged else [LIGHT, HEAVY], 3500)
            if got is None:
                break
            told: list[str] = []
            hold = ''
            if said:
                self.take_heard({'needs': got.get('needs')}, told)
                hold = str(got.get('hold') or '').strip()
            call = got.get('call') if isinstance(got.get('call'), dict) else None
            if told or hold:
                if stage == 'order':
                    self.__dict__['order_hold'] = _cart_sig(self)
                    self.__dict__['hold_line'] = len(self.done_log)
                self.version += 1
                return (False, ('Before going on, Cairn did the steps the request asks for:\n' + '\n'.join(said) + '\n' if said else '') + ("The shopper's reply changes the task: " + '; '.join(told + ([hold] if hold else [])) + '. Fix the cart for it, then check out again.'))
            name = str((call or {}).get('tool') or '')
            shown = [e for e in _items(got.get('steps')) if isinstance(e, dict)]
            talk = stage == 'order' and any((p['messages'] > 0 for p in steps))
            lines = range(1, len(self.done_log) + 1)
            proof = {i for i in lines if not talk or (i <= len(self.done_steps) and self.done_steps[i - 1] > self.cart_at)}
            unproven = [e for e in shown if e.get('done') is not True or not any(((_count(n) or 0) in proof for n in _items(e.get('lines'))))]
            if not call and unproven and (not said[1 if stated else 0:]) and (not nudged) and self.roles.get('ask') and (self.msg_used < self.msg_limit) and (self.left() >= 2):
                nudged = True
                self.done_log.append(f'(Cairn: no line made since the cart last changed at step {self.cart_at} shows ' + '; '.join((str(e.get('step') or '') for e in unproven))[:200] + f' done, and {self.msg_limit - self.msg_used} message(s) and {self.left()} steps are left: give the call that does it)')
                self.done_steps.append(-1)
                continue
            if not call or name not in self.schemas or name in ending:
                if not call:
                    proved = stage == 'order' and self.approval_proof(steps, shown, unproven, proof)
                    if proved:
                        self.__dict__['approved_sig'] = _cart_sig(self)
                    if proved or not (held or (stage == 'order' and self.approval_due())):
                        self.gate_ok.add((stage, self.cart_mark() + f'#{self.version}'))
                    approved = proved
                break
            if self.left() < 2 or (name == self.roles.get('ask') and self.msg_used >= self.msg_limit):
                break
            faults: list[str] = []
            args = _shape(call.get('args') if isinstance(call.get('args'), dict) else {}, self.schemas[name], 'args', faults)
            if faults:
                break
            if name == self.roles.get('ask'):
                text = max(_strings(args), key=len, default='')
                if not text:
                    break
                batch = self.send([(1, '', text)], 1)
                if not batch:
                    break
                self.gate_msgs += 1
                said.append(f'Q: {text}\nA: {batch[0][2]}')
                continue
            reply = self.act(name, args)
            if reply is None:
                break
            seen = reply.get('observation')
            self.absorb(seen)
            if name == self.roles.get('cart') and self.cart_took(name, args, seen):
                self.note_cart(name, args)
            self.done_log.append(f'step {self.step}: {name} {_dump(args)} -> {self.show(seen)[:300]} (cart then: {self.cart_mark()})')
            self.done_steps.append(self.step)
            said.append(f'{name} {_dump(args)} -> {self.show(seen)[:400]}')
        if (held or (stage == 'order' and self.approval_due() and self.__dict__.get('approved_sig') != _cart_sig(self))) and (not approved):
            return (False, refusal + (' No message is left for that: end without a purchase.' if self.msg_used >= self.msg_limit else ''))
        if approved:
            self.__dict__['order_hold'] = None
        return (True, 'Before going on, Cairn did the steps the request asks for:\n' + '\n'.join(said) if said else '')

    def approval_proof(self, steps: list[dict[str, Any]], shown: list[dict[str, Any]], unproven: list[dict[str, Any]], proof: set[int]) -> bool:
        if unproven or not shown or not any((re.search(APPROVAL_STEP, p['step'], re.I) for p in steps)):
            return False
        for k, p in enumerate(steps):
            words = set(_words(p['step']).split())
            if not any((e.get('done') is True and len(words & set(_words(str(e.get('step') or '')).split())) * 2 >= max(1, len(words)) for e in shown)) and (not (len(shown) == len(steps) and shown[k].get('done') is True and (not str(shown[k].get('step') or '').strip()))):
                return False
        after = int(self.__dict__.get('hold_line') or 0)
        cited = {_count(n) or 0 for e in shown for n in _items(e.get('lines'))}
        for i in cited:
            if after < i <= len(self.done_log) and i in proof and ': message to the shopper ' in self.done_log[i - 1]:
                reply = self.done_log[i - 1].split(' -> reply ', 1)[-1]
                if not re.search(NOT_YET, reply.strip(' \'"'), re.I):
                    return True
        return False
'''

EDITS = [
    ('Cairn.act',
     "        if name == self.roles.get('buy') and self.__dict__.get('order_hold') is not None and self.__dict__.get('order_hold') == _cart_sig(self):\n            return None\n",
     "        if self.is_buy(name, args) and (not self.is_refuse(name, args)):\n"
     "            if self.__dict__.get('order_hold') is not None and self.__dict__.get('order_hold') == _cart_sig(self):\n"
     "                return None\n"
     "            faults = self.buy_faults()\n"
     "            if faults:\n"
     "                self.buy_repair(faults)\n"
     "                faults = [] if self.finished else self.buy_faults()\n"
     "            if faults:\n"
     "                self.__dict__['c0_faults'] = faults\n"
     "                self.__dict__['c0_blocks'] = int(self.__dict__.get('c0_blocks') or 0) + 1\n"
     "                return None\n"),
    ('Cairn.run_calls',
     "            v21_before = self.version\n            reply = self.act(name, args)\n",
     "            if self.is_buy(name, args) and (not self.is_refuse(name, args)):\n"
     "                faults = self.buy_faults()\n"
     "                if faults:\n"
     "                    self.buy_repair(faults)\n"
     "                    faults = [] if self.finished else self.buy_faults()\n"
     "                if faults:\n"
     "                    self.__dict__['c0_blocks'] = int(self.__dict__.get('c0_blocks') or 0) + 1\n"
     "                    out.append((cid, 'Not run (no step used). Before any purchase: ' + '; '.join(faults[:4]) + '. Fix that, or end without a purchase if it cannot be fixed.\\nCart now: ' + self.cart_text()))\n"
     "                    continue\n"
     "            pending = [v for v in args.values() if isinstance(v, str) and v in (self.__dict__.get('cart_pending') or {})]\n"
     "            if name == self.roles.get('cart') and pending and (not self.cart_sets(name)) and (not _v21_list_cart(self)) and (not _cart_after({}, self.schemas.get(name, {}).get('properties') or {}, self.rows, False, args)[3]):\n"
     "                self.settle_pending()\n"
     "                if any((v in (self.__dict__.get('cart_pending') or {}) for v in pending)):\n"
     "                    view = self.roles.get('cart_view')\n"
     "                    out.append((cid, 'Not run (no step used). The store did not confirm the earlier change to ' + ', '.join(pending) + (f': read the cart with {view} first, then change it.' if view in self.schemas else ': Cairn does not add it again.')))\n"
     "                    continue\n"
     "            v21_before = self.version\n            reply = self.act(name, args)\n"),
    ('Cairn.cart_calls',
     "            if have and (not self.cart_sets(name)):\n                return None\n            calls.append({target: ident,",
     "            if have and (not self.cart_sets(name)):\n                return None\n"
     "            if ident in (self.__dict__.get('cart_pending') or {}) and (not self.cart_sets(name)):\n                return None\n"
     "            calls.append({target: ident,"),
]

SHARED = ['left', 'clock', 'rushed', 'msgs_free', 'page_tools', 'facts_tool', 'compare_facts', 'compare_bare', 'gate_due', 'labels',
          'category_key', 'twins', 'records_in', 'note_view', 'note_facts', 'observe', 'needs_now', 'item_ids', 'page_read',
          'not_maker_keys', 'sold_out', 'compare_room']

REPLACE = {'_shuns_ok': None, '_cart_sig': SHUNS, 'Cairn.cart_took': CART_TOOK, 'Cairn.note_cart': NOTE_CART, 'Cairn.gate': GATE}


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
    assert body.count(old) == 1, (name, old[:70], body.count(old))
    return head + body.replace(old, new) + tail


def replace_unit(text, name, code):
    head, _, tail = segment(text, locate(text)[name])
    if code is None:
        return head.rstrip('\n') + '\n\n\n' + tail.lstrip('\n')
    return head + code + tail


def share_methods(text):
    tree = ast.parse(text)
    cls = {n.name: n for n in tree.body if isinstance(n, ast.ClassDef)}
    km = {m.name: m for m in cls['KmAsk'].body if isinstance(m, ast.FunctionDef)}
    ca = {m.name: m for m in cls['Cairn'].body if isinstance(m, ast.FunctionDef)}
    for name in SHARED:
        assert ast.dump(km[name]) == ast.dump(ca[name]), name
    for name in SHARED:
        text = remove_unit(text, f'KmAsk.{name}')
    end = next(n for n in ast.parse(text).body if isinstance(n, ast.ClassDef) and n.name == 'KmAsk').end_lineno
    lines = text.split('\n')
    loop = ['', '', 'for _name in (' + ', '.join(repr(n) for n in SHARED) + '):', '    setattr(KmAsk, _name, Cairn.__dict__[_name])']
    return '\n'.join(lines[:end] + loop + lines[end:])


def remove_unit(text, name):
    head, _, tail = segment(text, locate(text)[name])
    return head + tail.lstrip('\n')


def main():
    raw = PATH.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == V5_SHA, 'forks/fork_3/agent.py is not v5'
    text = raw.decode('utf-8')
    before = locate(text)
    for name, old, new in EDITS:
        text = edit_unit(text, name, old, new)
    for name, code in REPLACE.items():
        text = replace_unit(text, name, code)
    text = share_methods(text)
    after = locate(text)
    changed = sorted(n for n in after if n in before and ast.dump(after[n]) != ast.dump(before[n]))
    added = sorted(n for n in after if n not in before)
    removed = sorted(n for n in before if n not in after)
    assert set(removed) == {f'KmAsk.{n}' for n in SHARED}, removed
    assert not [t for t in tokenize.generate_tokens(io.StringIO(text).readline) if t.type == tokenize.COMMENT], 'a comment'
    compile(text, 'agent.py', 'exec')
    PATH.write_text(text, encoding='utf-8')
    data = PATH.read_bytes()
    print(f'units changed ({len(changed)}): {", ".join(changed)}')
    print(f'units added ({len(added)}): {", ".join(added)}')
    print(f'KmAsk methods now taken from Cairn ({len(SHARED)}, identical syntax trees): {", ".join(SHARED)}')
    print(f'written: {PATH.relative_to(ROOT)}: {len(data)} bytes ({900000 - len(data)} under the limit), SHA-256 {hashlib.sha256(data).hexdigest()}')
    assert len(data) < 900000, len(data)


if __name__ == '__main__':
    main()
