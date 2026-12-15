"""fork_3 v7: v6 corrected (the assessment of the v6 reviews, notes/fork-diagnostics-2026-12-15/
assessment-anthony-fork_3-v6-and-v7-draft-reviews.md, section 5.2).

Reads v6's bytes (the frozen forks/fork_3/agent_v6.py, checked by SHA-256), applies the edits below and writes
forks/fork_3/agent.py. Each edit is made inside one named unit (found by syntax tree) and must match there exactly once.

- **X1** (Wesley's v6 review, A3; the user's decision, notes/fork-diagnostics-2026-12-15/decision-fork3-v6-x1-fix-wesley.md):
  C0's requirement test no longer calls a listing broken when the field lists several numbers or a range and one of
  them satisfies the requirement. New `_c0_broken(block, need)` (Wesley's candidate, notes/review-fork3-v6-wesley-
  2026-12-15/patch/c0_broken.py, applied as written), inserted after `_v16_limit_state`; `Cairn.buy_faults` calls it in
  place of `_v16_limit_state(block, need) == 'broken'`. It returns broken only when v6's test does and no listed
  number or range satisfies the requirement, so it never blocks more than v6. Nothing else calls it.
- **Scope B** (the user, December 15: "Proceed with scope B"; the assessment, section 5.2):
  1. **C0 checks the cart's cost against the budget** (Kevin's v6 review, K2 and K3): the total, or each line's price for
     a per-item budget, above the budget (within ten times it, the unit guard `line_faults` uses) blocks the purchase.
  2. **False acknowledgements** (K5):
     - a false success-like flag (`success`, `applied`, `accepted`, `worked`, ...) refuses the write;
     - so does a failing row naming a written listing;
     - a positive flag counts only under a success-like key, as every race answer has one;
     - an answer that only echoes the ids, with no count and no flag, is unknown.
  3. **Pending writes** (K4): a cart read that itself fails leaves the write pending, and only a decoded cart view (lines,
     or a cart list) settles one. `buy_repair` keeps only a decoded view.
  4. **Approval** (K6, K7):
     - the cart's signature holds prices, so a price change voids an approval;
     - the proof is the latest reply to a question about the order, after the cart's last change and any hold; it must
       be affirmative (`YES_WORDS`), not a deferral or refusal (`NOT_YET`, now matching "no" anywhere), and not a
       failure;
     - every approval step must cite it, with steps matched to the gate's entries one to one;
     - "OK", "a yes" and "ask me whether/first" now read as an approval duty.
  6. **Room** (scope B needs about 2 KB more than v6 leaves): the 15 module functions `_km_*` whose syntax trees equal
     those of an earlier function under another name (`_km_dump` and `_dump`, `_km_words` and `_words`, ...) become
     aliases of it at the same place (`_km_dump = _dump`). Each base is defined earlier in the file; none of the 30
     names is used at import, in a default argument or with a decorator, and identical trees reference the same
     globals, so the calls behave as before.
  5. **Held exclusions** (K8): C0 blocks a held listing the ordinary test rejects by its words, unless the value is
     qualified as an imitation (PU, faux, vegan, synthetic, artificial, imitation, fake, eco, pleather). PU leather under
     "not leather", which the replica labels correct, still passes.

- **Scope C** (the user, December 15: "if possible, widen it to C"; measured first, as the assessment's section 5.2 asks):
  1. **Extra and duplicate lines** (Kevin's K2): C0 takes two of `line_faults`' faults: a second line for one item
     ("keep one"), and a line of a kind no item asks for, the latter only when every item already has its own line (so
     a line the shelf labels fail to tie to its item is never called extra). `buy_repair` takes an extra line out with
     the cart tool's own call (`_c0_write`); a duplicate is left to the agent.
  2. **Plain contradictions** (K2): `_c0_clash(block, need)`, called beside `_c0_broken`: for a plain requirement (not an
     exclusion, no number, every word three letters or more), the listing's own field for that property holds values
     that share no word stem with it (the same first five letters, or one word the start of the other), and
     `holds_value` agrees. The stem rule is what keeps "embroidered" for "embroidery" (4 correct-labelled listings the
     first form blocked).
  3. **Sold-out lines** (R1, R2; Wesley's M1, the refusal fixtures): a held line the agent knows is sold out (its own
     mark, or a page read after the refusal showing the stock out) blocks the purchase; `buy_repair` swaps it
     (`_c0_swap`) for the cheapest listing of the same item that states every requirement and keeps the budget, if one
     is known and the steps allow. After a refused checkout whose note says a line sold out without naming it
     (`_v18_refusal_read` keeps the cart's lines), the same lines block the purchase until a line changes or the
     sold-out line is found; `buy_repair` reads the lines first (`find_sold`).
  4. **A price rise** (R3): after a refused checkout whose note says a price went up (`take_note` keeps the note's
     reading), the same lines make C0 read the cart's listings again once before the purchase (`reread_offers`), so
     scope B's budget check binds on the new prices. Race stores do show the new price after such a refusal. The wrap-up
     treated a price note as explained and did not re-read. When no store read is possible (no listing tool, or no
     steps for it), nothing is blocked.

Usage (from private/oro): python3 -I -B forks/fork_3/analysis/v7-build/make_v7.py [--scope B|C] [--out PATH]
(default: scope C into forks/fork_3/agent.py; `--scope B` rebuilds scope B, `82d06256…`).
"""
import ast
import hashlib
import io
import sys
import tokenize
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SOURCE = ROOT / 'forks/fork_3/agent_v6.py'
SCOPE = sys.argv[sys.argv.index('--scope') + 1] if '--scope' in sys.argv else 'C'
PATH = Path(sys.argv[sys.argv.index('--out') + 1]).resolve() if '--out' in sys.argv else ROOT / 'forks/fork_3/agent.py'
V6_SHA = 'a08512e5ed012e94ac81fba9d846eee48474a2b50d54966916d2698686380913'

C0_BROKEN = r'''def _c0_broken(block, need):
    if _v16_limit_state(block, need) != 'broken':
        return False
    prop, _, value = str(need).partition(':')
    low = value.strip().lower()
    want = _v16_number(low)
    cmp = _v21_limit_cmp(low) if V21_LIMIT_NOT else ''
    if not want or cmp not in ('eq', 'ge', 'le'):
        return True
    num = '(\\d{1,3}(?:,\\d{3})+(?:\\.\\d+)?|\\d+(?:[.,]\\d+)?)'
    span = num + '\\s*([a-z%"]{0,8})\\s*(?:-|\\u2013|to)\\s*' + num + '\\s*([a-z%"]{0,8})'
    read = lambda t: float(t.replace(',', '')) if re.fullmatch('\\d{1,3}(?:,\\d{3})+(?:\\.\\d+)?', t) else float(t.replace(',', '.'))
    for text in _v16_exact(block, prop.strip()):
        low_text = str(text).lower()
        options = [(min(read(h.group(1)), read(h.group(3))), max(read(h.group(1)), read(h.group(3))), h.group(4) or h.group(2)) for h in re.finditer(span, low_text)]
        options += [(read(h.group(1)), read(h.group(1)), h.group(2)) for h in re.finditer(num + '\\s*([a-z%"]{0,8})', re.sub(span, ' ', low_text))]
        if len(options) < 2 and all((lo == hi for lo, hi, _ in options)):
            continue
        for lo, hi, unit in options:
            if unit and want[1] and unit != want[1]:
                continue
            if (cmp == 'eq' and lo - 1e-09 <= want[0] <= hi + 1e-09) or (cmp == 'ge' and hi >= want[0]) or (cmp == 'le' and lo <= want[0]):
                return False
    return True
'''

RECEIPT_READ_SRC = r'''def _receipt_read(seen, known, prices):
    flag, lines, failed, listed, stack = (False, {}, set(), False, [(seen, 0, False, '')])
    while stack:
        node, depth, inside, parent = stack.pop()
        if isinstance(node, dict):
            ids = [v for v in node.values() if isinstance(v, str) and v in known]
            bad = any((value and re.search(FAIL_KEY, str(key), re.I) or (value is False and re.search(SUCCESS_KEY, _words(key))) for key, value in node.items()))
            if not inside and (bad or list(node.values()) == [False]):
                return None
            if bad:
                failed |= set(ids)
            nums = [(_words(k), c) for k, c in node.items() if isinstance(c, int) and (not isinstance(c, bool)) and (not re.search(RECEIPT_PRICE, _words(k))) and (not re.search(RECEIPT_META, _words(k)))]
            if len(ids) == 1 and nums and (not re.search(RECEIPT_META, _words(parent))):
                price = prices.get(ids[0])
                keep = [(k, c) for k, c in nums if re.search(RECEIPT_COUNT, k) or not (isinstance(price, (int, float)) and c in (price, round(price * 100)))]
                if len(keep) > 1:
                    keep = [(k, c) for k, c in keep if re.search(RECEIPT_COUNT, k)]
                lines.setdefault(ids[0], []).append(keep[0][1] if len(keep) == 1 else None)
            flag = flag or any((value is True and re.search(SUCCESS_KEY, _words(key)) for key, value in node.items())) or any((not inside and isinstance(v, str) and re.fullmatch('\\s*(?:ok|okay|success|successful|succeeded|added|done|accepted|applied|updated)\\W*', v, re.I) for v in node.values()))
            kids, inner = (list(node.items()), inside)
        elif isinstance(node, list):
            listed = True
            kids, inner = ([(parent, v) for v in node], True)
        else:
            continue
        if depth < 4:
            stack += [(v, depth + 1, inner, str(k)) for k, v in kids if isinstance(v, (dict, list))]
    return (flag, lines, failed, listed)
'''

RECEIPT_SRC = r'''def _receipt(expect, prior, whole, seen, known, prices, view=False):
    got = _receipt_read(seen, known, prices)
    if got is None:
        return ('refused', {})
    flag, lines, failed, listed = got
    if not expect:
        return ('unknown', {})
    if failed & set(expect):
        return ('refused', {})
    have = [i for i in expect if i in lines]
    if not have:
        if any((expect[i] > 0 for i in expect)):
            if lines or (view and listed):
                return ('refused', {})
            return ('taken', {}) if flag else ('unknown', {})
        return ('taken', {}) if listed or flag else ('unknown', {})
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

CART_SIG_SRC = r'''def _cart_sig(obj):
    return '|'.join(sorted((f'{i}*{obj.held_units(i) or 0}@{obj.price_of(i)}' for i in obj.cart_ids())))
'''

SETTLE_SRC = r'''    def settle_pending(self) -> None:
        pend = self.__dict__.get('cart_pending') or {}
        if not pend or self.cart_view is None or self.cart_seen_at < self.cart_at or any((self.cart_seen_at <= at for at, _ in pend.values())):
            return
        got = _receipt_read(self.cart_view, self.rows, {})
        if got is None or not (got[1] or got[3]):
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
'''

PROOF_SRC = r'''    def approval_proof(self, steps: list[dict[str, Any]], shown: list[dict[str, Any]], unproven: list[dict[str, Any]], proof: set[int]) -> bool:
        if unproven or not shown or not any((re.search(APPROVAL_STEP, p['step'], re.I) for p in steps)):
            return False
        free, match = (list(range(len(shown))), {})
        for k, p in enumerate(steps):
            words = set(_words(p['step']).split())
            pick = next((j for j in free if shown[j].get('done') is True and len(words & set(_words(str(shown[j].get('step') or '')).split())) * 2 >= max(1, len(words))), None)
            if pick is None and len(shown) == len(steps) and k in free and shown[k].get('done') is True and (not str(shown[k].get('step') or '').strip()):
                pick = k
            if pick is None:
                return False
            free.remove(pick)
            match[k] = pick
        after = int(self.__dict__.get('hold_line') or 0)
        asks = [i for i in range(after + 1, len(self.done_log) + 1) if i in proof and ': message to the shopper ' in self.done_log[i - 1] and re.search(ORDER_Q, self.done_log[i - 1].split(' -> reply ', 1)[0], re.I)]
        if not asks:
            return False
        reply = self.done_log[asks[-1] - 1].split(' -> reply ', 1)[-1].rsplit(' (cart then:', 1)[0]
        if re.search(NOT_YET, reply, re.I) or re.search(FAIL_KEY, reply, re.I) or not re.search(YES_WORDS, reply, re.I):
            return False
        return all((asks[-1] in {_count(n) or 0 for n in _items(shown[match[k]].get('lines'))} for k, p in enumerate(steps) if re.search(APPROVAL_STEP, p['step'], re.I)))
'''

REPLACE = {'_receipt_read': RECEIPT_READ_SRC, '_receipt': RECEIPT_SRC, '_cart_sig': CART_SIG_SRC, 'Cairn.settle_pending': SETTLE_SRC,
           'Cairn.approval_proof': PROOF_SRC}
INSERT_AFTER = {'_v16_limit_state': C0_BROKEN}
ALIASES = [('_km_code_hit', '_code_hit'), ('_km_series_marks', '_series_marks'), ('_km_plain', '_plain'), ('_km_flat_block', '_flat_block'),
           ('_km_dump', '_dump'), ('_km_json_obj', '_json_obj'), ('_km_words', '_words'), ('_km_names', '_names'), ('_km_kinds', '_kinds'),
           ('_km_fits_kind', '_fits_kind'), ('_km_items', '_items'), ('_km_count', '_count'), ('_km_id_like', '_id_like'),
           ('_km_fact_block', '_fact_block'), ('_km_soft', '_soft')]
EDITS = [
    ('Cairn.buy_faults', "_shuns_ok(block, need, True) is False or _v16_limit_state(block, need) == 'broken'",
     "_shuns_ok(block, need, True) is False or _c0_broken(block, need)"),
    ('Cairn.buy_faults',
     "        if self.approval_due() and self.__dict__.get('approved_sig') != _cart_sig(self):\n",
     "        prices = {i: self.price_of(i) for i in self.cart_ids() if (self.held_units(i) or 0) > 0}\n"
     "        if isinstance(self.budget, (int, float)) and (not isinstance(self.budget, bool)) and prices and all((p is not None for p in prices.values())):\n"
     "            spend = list(prices.values()) if self.brief.get('budget_scope') == 'each' else [sum((p * (self.held_units(i) or 0) for i, p in prices.items()))]\n"
     "            if any((self.budget + 1e-09 < v <= 10 * self.budget for v in spend)):\n"
     "                out.append(f'the cart costs more than the budget of {self.budget:g}')\n"
     "        if self.approval_due() and self.__dict__.get('approved_sig') != _cart_sig(self):\n"),
    ('Cairn.cart_took',
     "            if out is not None:\n                verdict, stated = _receipt(expect, prior, whole, out.get('observation'), self.rows, prices, True)\n",
     "            if out is not None and _receipt_read(out.get('observation'), self.rows, prices) is not None:\n                verdict, stated = _receipt(expect, prior, whole, out.get('observation'), self.rows, prices, True)\n"),
    ('Cairn.buy_repair',
     "            if out is not None:\n                self.cart_view = out.get('observation')\n",
     "            if out is not None and _receipt_read(out.get('observation'), self.rows, {}) is not None:\n                self.cart_view = out.get('observation')\n"),
    ('_shuns_ok',
     "                if not hard or sorted(content) == sorted((w for w in words if w not in own)) or whole == joined or ''.join(content) == joined:\n",
     "                if not hard or ((set(content) <= set(words) or whole == joined or ''.join(content) == joined) and (not set(words) & {'pu', 'faux', 'vegan', 'synthetic', 'artificial', 'imitation', 'fak', 'eco', 'pleather'})):\n"),
]

MODULE_EDITS = [
    (r"""APPROVAL_STEP = '\\b(?:approv\\w*|permission|consent\\w*|go.?ahead|green light|sign.?off|authori[sz]\\w*|agree\\w*|ok(?:ay)? (?:to|with)|confirm\\w* (?:\\w+ ){0,2}(?:order|purchase|cart|basket|checkout|buy\\w*))'
""",
     r"""APPROVAL_STEP = '\\b(?:approv\\w*|permission|consent\\w*|go.?ahead|green light|sign.?off|authori[sz]\\w*|agree\\w*|ok|okay|a yes|my yes|ask (?:me )?(?:first|whether|if)|confirm\\w* (?:\\w+ ){0,2}(?:order|purchase|cart|basket|checkout|buy\\w*))\\b'
"""),
    (r"""NOT_YET = "\\b(?:not yet|don'?t|do not|wait|hold on|hold off|more time|not sure|unsure|rather not|cancel|stop|nope|later)\\b|^\\W*no\\b(?!\\s+(?:problem|worries))"
""",
     r"""NOT_YET = "\\b(?:not yet|don'?t|do not|wait|hold on|hold off|more time|not sure|unsure|rather not|cancel|stop|nope|later|unless|veto|instead|refuse\\w*)\\b|\\bno\\b(?!\\s+(?:problem|worries))"
YES_WORDS = '\\b(?:yes|yeah|yep|yup|aye|sure|ok|okay|go ahead|go for it|proceed|approved?|confirm\\w*|fine|sounds good|that works|do it|place it|buy it|order it|carry on|alright|all right|please do|absolutely|of course|perfect|great|good to go)\\b'
ORDER_Q = '\\b(?:order\\w*|buy\\w*|purchas\\w*|check ?out|place|proceed|go ahead|approv\\w*|confirm\\w*|pay\\w*|ok(?:ay)? to)\\b'
SUCCESS_KEY = '\\b(?:success\\w*|succeed\\w*|ok|okay|applied|accepted|added|worked|fine|went|updated)\\b'
"""),
]

C0_C = r"""def _c0_clash(block, need):
    pv = None if _shuns_ok(block, need) is not None or _v16_limit_state(block, need) != 'unknown' else _v16_plain(need)
    vals = _v16_exact(block, pv[0]) if pv else []
    want, have = (set(re.findall('[a-z0-9]+', str(t).lower())) for t in ((pv or ('', ''))[1], ' '.join(vals)))
    return bool(vals and want and have) and all((len(w) > 2 and (not re.search('\\d', w)) for w in want | have)) and (not any((a[:5] == b[:5] or a.startswith(b) or b.startswith(a) for a in want for b in have))) and (not any((Cairn.holds_value(v, pv[1], pv[0]) for v in vals)))


def _c0_gone(obj):
    return [i for i in obj.cart_ids() if (obj.held_units(i) or 0) > 0 and (obj.sold_out(i) or _v18_page_out(obj, i))]


def _c0_mark(obj):
    return _dump(sorted(obj.cart_ids()))


def _c0_stale(obj):
    return [i for i in obj.cart_ids() if obj.offer_seen.get(i, -99) <= obj.refused_at] if obj.__dict__.get('c0_price_mark') == _c0_mark(obj) else []


def _c0_write(obj, lines, drop):
    cart = obj.roles.get('cart') or ''
    calls = obj.cart_calls(lines, drop) if cart in obj.schemas else None
    if not calls or len(calls) + obj.tail() > obj.left():
        return False
    for args in calls:
        bad = []
        args = _shape(args, obj.schemas.get(cart), 'args', bad)
        reply = obj.act(cart, args) if not bad else None
        if reply is None or obj.finished or not obj.cart_took(cart, args, reply.get('observation')):
            return False
        obj.note_cart(cart, args)
    return True


def _c0_swap(obj):
    cat = obj.category_key()
    each = obj.brief.get('budget_scope') == 'each'
    cap = obj.budget if isinstance(obj.budget, (int, float)) and (not isinstance(obj.budget, bool)) else None
    for ident in _c0_gone(obj):
        label = str((obj.rows.get(ident) or {}).get(cat) or '') if cat else ''
        owners = [1] if len(obj.items) == 1 else [n for n, item in enumerate(obj.items, 1) if label and obj.owns(item, label)]
        if len(owners) != 1:
            return
        units = obj.held_units(ident)
        kept = {i: obj.cart_lines[i] for i in obj.cart_ids() if i in obj.cart_lines and i != ident}
        spent = 0.0 if each else sum(((obj.price_of(i) or 0.0) * u for i, u in kept.items()))
        fits = sorted((i for i in obj.item_ids(owners[0]) if i in obj.full and i not in obj.cart_lines and obj.buyable(i) and obj.price_of(i) is not None and obj.states_needs(i, owners[0]) and (cap is None or obj.price_of(i) * (1 if each else units) + spent <= cap + 1e-09)), key=obj.price_of)
        if not fits or not _c0_write(obj, {**kept, fits[0]: units}, [ident]):
            return
"""
C_INSERT_AFTER = {'_c0_broken': C0_C}
C_EDITS = [
    ('Cairn.buy_faults', "_shuns_ok(block, need, True) is False or _c0_broken(block, need)",
     "_shuns_ok(block, need, True) is False or _c0_broken(block, need) or _c0_clash(block, need)"),
    ('Cairn.buy_faults',
     "        prices = {i: self.price_of(i) for i in self.cart_ids() if (self.held_units(i) or 0) > 0}\n",
     "        gone = _c0_gone(self)\n"
     "        out += [f'{i} is sold out' for i in gone]\n"
     "        if not gone and self.cart_ids() and self.__dict__.get('c0_sold_mark') == _c0_mark(self):\n"
     "            out.append('a line in the cart sold out (the shopper said so): find it and replace it')\n"
     "        if _c0_stale(self) and self.single_target(self.offer_tool()) and self.left() > len(_c0_stale(self)) + self.tail():\n"
     "            out.append('a price went up (the shopper said so): read the listings in the cart again')\n"
     "        lf = self.line_faults()\n"
     "        out += [f for f in lf if f.endswith('; keep one') or ('not a kind' in f and (not any(('has no line' in g for g in lf))))]\n"
     "        prices = {i: self.price_of(i) for i in self.cart_ids() if (self.held_units(i) or 0) > 0}\n"),
    ('Cairn.buy_repair',
     "        if wrong and self.left() > self.tail() + 2:\n            _v21_fix_counts(self, wrong)\n",
     "        if wrong and self.left() > self.tail() + 2:\n            _v21_fix_counts(self, wrong)\n"
     "        if not self.finished and any(('sold out' in f for f in faults)) and self.left() > self.tail() + 1:\n"
     "            if not any((self.sold_out(i) for i in self.cart_ids())):\n"
     "                self.find_sold()\n"
     "            _c0_swap(self)\n"
     "        if not self.finished and any((f.startswith('a price went up') for f in faults)):\n"
     "            stale = _c0_stale(self)\n"
     "            self.__dict__['c0_price_mark'] = None\n"
     "            self.reread_offers(stale)\n"
     "        extra = [f.split(' ', 1)[0] for f in faults if 'not a kind' in f]\n"
     "        if extra and (not self.finished):\n"
     "            _c0_write(self, {i: self.cart_lines[i] for i in self.cart_ids() if i in self.cart_lines and i not in extra}, extra)\n"),
    ('_v18_refusal_read',
     "    obj.__dict__['v18_refusal_read'] = (obj.refused_at, explained)\n",
     "    obj.__dict__['v18_refusal_read'] = (obj.refused_at, explained)\n"
     "    if obj.note_sold and (not obj.note_named):\n"
     "        obj.__dict__['c0_sold_mark'] = _c0_mark(obj)\n"
     "    if obj.__dict__.get('c0_price_moved'):\n"
     "        obj.__dict__['c0_price_mark'] = _c0_mark(obj)\n"),
    ('Cairn.take_note',
     "        got = self.ask_json(prompt, [LIGHT, SPARE], 2500) or {}\n",
     "        got = self.ask_json(prompt, [LIGHT, SPARE], 2500) or {}\n"
     "        self.__dict__['c0_price_moved'] = got.get('price_moved') is True\n"),
]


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


def remove_unit(text, name):
    head, _, tail = segment(text, locate(text)[name])
    return head + tail.lstrip('\n')



def insert_after(text, name, code):
    head, body, tail = segment(text, locate(text)[name])
    return head + body + '\n\n' + code + tail


def main():
    raw = SOURCE.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == V6_SHA, 'forks/fork_3/agent_v6.py is not v6'
    assert SCOPE in ('B', 'C'), SCOPE
    text = raw.decode('utf-8')
    before = locate(text)
    for name, old, new in EDITS:
        text = edit_unit(text, name, old, new)
    for name, code in REPLACE.items():
        text = replace_unit(text, name, code)
    for name, code in INSERT_AFTER.items():
        text = insert_after(text, name, code)
    if SCOPE == 'C':
        for name, old, new in C_EDITS:
            text = edit_unit(text, name, old, new)
        for name, code in C_INSERT_AFTER.items():
            text = insert_after(text, name, code)
    tree = ast.parse(text)
    defs = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    for alias, base in ALIASES:
        x, y = ast.parse(ast.unparse(defs[alias])).body[0], ast.parse(ast.unparse(defs[base])).body[0]
        x.name = y.name = 'f'
        assert ast.dump(x) == ast.dump(y) and defs[base].lineno < defs[alias].lineno and not defs[alias].decorator_list, alias
    for alias, base in ALIASES:
        text = replace_unit(text, alias, f'{alias} = {base}\n')
    for old, new in MODULE_EDITS:
        assert text.count(old) == 1, (old[:60], text.count(old))
        text = text.replace(old, new)
    after = locate(text)
    changed = sorted(n for n in after if n in before and ast.dump(after[n]) != ast.dump(before[n]))
    added = sorted(n for n in after if n not in before)
    removed = sorted(n for n in before if n not in after)
    assert set(removed) == {a for a, _ in ALIASES}, removed
    assert not [t for t in tokenize.generate_tokens(io.StringIO(text).readline) if t.type == tokenize.COMMENT], 'a comment'
    compile(text, 'agent.py', 'exec')
    PATH.write_text(text, encoding='utf-8')
    data = PATH.read_bytes()
    print(f'units changed ({len(changed)}): {", ".join(changed)}')
    print(f'units added ({len(added)}): {", ".join(added)}')
    print(f'scope {SCOPE}; written: {PATH.relative_to(ROOT) if PATH.is_relative_to(ROOT) else PATH}: {len(data)} bytes ({900000 - len(data)} under the limit), SHA-256 {hashlib.sha256(data).hexdigest()}')
    assert len(data) < 900000, len(data)


if __name__ == '__main__':
    main()
