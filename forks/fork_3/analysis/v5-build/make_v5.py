"""fork_3 v5: v4 with B', A1' and A2' of the v5 plan (forks/fork_3/update-plan-agent-v5-2026-12-15.md), and the
removal of interview code that no path reaches, to make room.

Reads v4's bytes (forks/fork_3/agent.py, checked by SHA-256 against agent_v4.py), applies the edits below and writes it
back. Each edit is made inside one named unit (found by syntax tree) and must match there exactly once.

- **B', an exclusion is accepted only when it is resolved.** `_shuns_ok` is rewritten: an excluded part that starts
  with a limit word (now with "to exceed", "exceeding") or a must whose numeric test reads `broken` gives None; the
  excluded thing is split into alternatives ("or", "nor", "and", commas, slashes), each reduced to its content words
  (articles and the property's own name dropped, singular by `_spelled`, digits and letters read apart, so "2pin" and "2 pin" match); an alternative
  with nothing left (an absence) gives None; a field named for the property must state a value that is not a
  placeholder ("not specified", "unknown", "n/a", "none", "-"); then it accepts only when no such field holds every
  content word of any alternative, and rejects when one does. `_v16_fit` sends an exclusion must to that test before
  its plain-value test, so the strict rescue and the wrap-up fill read it alike.
- **A1', a refusal holds until the shopper approves the current cart.** New `_cart_sig` (the cart's listing ids and
  counts). In `Cairn.gate`, a hold or a changed requirement drawn at the order stage records the refusal for the cart
  as it is; while it stands for that cart, the gate does not pass on "no call" and returns "not yet" unless a question
  asked in the same call drew an approval, which clears it. `Cairn.act` does not send the buy tool while a refusal
  stands for the cart as it is, so every checkout path sees a failed checkout.
- **A2', one receipt check for every cart write.** `Cairn.cart_took` is rewritten: a failure key with a value or a lone
  false (in the answer's dicts outside lists) refuses; cart lines (dicts that name a listing and carry a count field,
  inside a cart list or as the write's echo) are decisive when present: taken when every written listing is there at the written count or more, and a removal when
  its listing is gone; otherwise a true flag, or every written listing echoed as an exact value, is taken; ids inside
  free text are not lines (a whole status word such as "added" or "success" counts as a true flag); otherwise the cart is read once through the cart view, where the store has one, and
  without an answer the write counts as not taken. It now also judges the model's own cart writes (`run_calls`) and
  the count repairs (`fix_counts`, `_v21_fix_counts`). An interrupted swap (`cheaper_set`) returns "not run yet".
- **Removed** (no path reaches them: `V18_GROUP_ASK`, `KM_STORY_HINTS_ON` and `KM_PAIR_FIRST` are false):
  `KmAsk.story_hints`, `merge_story_hints`, `groups_for`, `ask_group`, `pairs_on`, `pair_partner`, `settle_pair`,
  `_v18_groups`, their call sites and constants.

Usage (repository root): python3 -I -B forks/fork_3/analysis/v5-build/make_v5.py
"""
import ast
import hashlib
import io
import tokenize
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
PATH = ROOT / 'forks/fork_3/agent.py'
V4_SHA = 'cc58443e38c2aeb04ab8c16e40a24b23357275cd1d69e8f9c52a15b2d78debed'

SHUNS = r'''def _shuns_ok(block, need):
    prop, _, value = str(need).partition(':')
    shun = re.fullmatch('\\s*(?:not|no|without|anything but|anything except|other than|except|excluding)\\s+(.+?)\\s*', value, re.I)
    if not shun or not prop.strip() or re.match('(?:to\\s+)?(?:more|less|fewer|greater|larger|smaller|bigger|higher|lower|longer|shorter|wider|narrower|taller|heavier|lighter|older|newer|thicker|thinner|over|under|above|below|beyond|exceed\\w*|cheaper|dearer|than|up to|at most|at least)\\b', shun.group(1), re.I) or _v16_limit_state(block, need) == 'broken':
        return None
    norm = lambda text: re.sub('(?<=\\d)(?=[a-z])|(?<=[a-z])(?=\\d)', ' ', re.sub('[,/;|()\\[\\]"{}:]', ' ', _words(' '.join(map(str, text)) if isinstance(text, (list, tuple)) else text)))
    own = _spelled(prop) | {'a', 'an', 'the', 'any'}
    banned = [_spelled(norm(part)) - own for part in re.split('\\s*(?:,|/|\\bor\\b|\\bnor\\b|\\band\\b)\\s*', shun.group(1)) if part.strip()]
    named = [_spelled(norm(v)) for k, v in block.items() if _names(_spelled(prop), _spelled(k)) and isinstance(v, (str, int, float, list, tuple)) and (not isinstance(v, bool)) and str(v).strip() and (not re.fullmatch('\\s*(?:not specified|unspecified|unknown|n/?a|none|-+|\\?+)\\s*', str(v), re.I))]
    if not banned or not all(banned) or not named:
        return None
    return not any((part <= words for part in banned for words in named))


def _cart_sig(obj):
    return '|'.join(sorted((f'{i}*{obj.held_units(i) or 0}' for i in obj.cart_ids())))
'''

CART_TOOK = r'''    def cart_took(self, name: str, args: dict[str, Any], seen: Any, look: bool=True) -> bool:
        spec = self.schemas.get(name, {}).get('properties') or {}
        flat = []
        for key, value in args.items():
            for one in value if isinstance(value, list) else [value]:
                flat.extend(one.items() if isinstance(one, dict) else [(key, one)])
        named = [v for _, v in flat if isinstance(v, str) and v in self.rows]
        want = next((v for _, v in flat if isinstance(v, int) and (not isinstance(v, bool)) and v > 0), 0)
        gone = want == 0 and any((isinstance(v, int) and (not isinstance(v, bool)) for _, v in flat)) or any((isinstance(v, str) and isinstance((spec.get(k) or {}).get('enum'), list) and v in spec[k]['enum'][1:] for k, v in flat))
        flags, echo, lines, stack = set(), set(), {}, [(seen, 0, False)]
        while stack:
            node, depth, listed = stack.pop()
            if isinstance(node, dict):
                if not listed and (any((value and re.search(FAIL_KEY, str(key), re.I) for key, value in node.items())) or list(node.values()) == [False]):
                    return False
                ids = [v for v in node.values() if isinstance(v, str) and v in self.rows]
                counts = [c for k, c in node.items() if isinstance(c, int) and (not isinstance(c, bool)) and re.search('qty|quant|count|unit|piece|number|amount', str(k), re.I) and (not re.search('price|cost|stock|left|avail', str(k), re.I))]
                for i in ids:
                    if counts:
                        lines[i] = max(lines.get(i, 0), counts[0])
                flags |= {v for v in node.values() if isinstance(v, bool)} | {True for v in node.values() if not listed and isinstance(v, str) and re.fullmatch('\\s*(?:ok|okay|success|successful|succeeded|added|done|accepted|applied|updated)\\W*', v, re.I)}
                echo |= set(ids)
                kids, inner = (node.values(), listed)
            elif isinstance(node, list):
                kids, inner = (node, True)
            else:
                continue
            if depth < 4:
                stack += [(k, depth + 1, inner) for k in kids if isinstance(k, (dict, list))]
        if not named:
            return True
        if lines:
            return all(((lines.get(i) or 0) <= 0 for i in named)) if gone else all(((lines.get(i) or 0) >= max(want, 1) for i in named))
        if gone or True in flags or all((i in echo for i in named)):
            return True
        view = self.roles.get('cart_view')
        if look and view and view in self.schemas and self.left() > self.tail() + 1:
            faults: list[str] = []
            out = self.act(view, _shape({}, self.schemas.get(view), 'args', faults)) if not faults else None
            if out is not None:
                return self.cart_took(name, args, out.get('observation'), False)
        return False
'''

EDITS = [
    # B'
    ('_v16_fit', "        pv = _v16_plain(need)\n", "        pv = None if _shuns_ok(block, need) is not None else _v16_plain(need)\n"),
    # A1': the gate
    ('Cairn.gate',
     "        if not steps or self.finished or (not self.gate_due(stage)):\n            return (True, '')\n",
     "        held = stage == 'order' and self.__dict__.get('order_hold') is not None and self.__dict__.get('order_hold') == _cart_sig(self)\n"
     "        if not steps or self.finished or (not self.gate_due(stage) and (not held)):\n            return (True, '')\n"
     "        approved = False\n"),
    ('Cairn.gate',
     "            if told or hold:\n                self.version += 1\n",
     "            if told or hold:\n                if stage == 'order':\n                    self.__dict__['order_hold'] = _cart_sig(self)\n                self.version += 1\n"),
    ('Cairn.gate',
     "                if not call:\n                    self.gate_ok.add((stage, self.cart_mark() + f'#{self.version}'))\n",
     "                if not call:\n                    self.gate_ok.add((stage, self.cart_mark() + f'#{self.version}'))\n                    approved = bool(said[1 if stated else 0:])\n"),
    ('Cairn.gate',
     "        return (True, 'Before going on, Cairn did the steps the request asks for:\\n' + '\\n'.join(said) if said else '')\n",
     "        if held and (not approved):\n"
     "            return (False, 'The shopper has not approved the order for this cart: ask for approval of the cart as it is, or change it, before checking out.')\n"
     "        if approved:\n            self.__dict__['order_hold'] = None\n"
     "        return (True, 'Before going on, Cairn did the steps the request asks for:\\n' + '\\n'.join(said) if said else '')\n"),
    # A1': the choke point
    ('Cairn.act',
     "    def act(self, name: str, args: dict[str, Any]) -> dict[str, Any] | None:\n",
     "    def act(self, name: str, args: dict[str, Any]) -> dict[str, Any] | None:\n"
     "        if name == self.roles.get('buy') and self.__dict__.get('order_hold') is not None and self.__dict__.get('order_hold') == _cart_sig(self):\n"
     "            return None\n"),
    # A2': the model's own cart writes, the count repairs, the swap
    ('Cairn.run_calls',
     "            if name == self.roles.get('cart'):\n                self.note_cart(name, args)\n",
     "            if name == self.roles.get('cart'):\n                if self.cart_took(name, args, observation):\n                    self.note_cart(name, args)\n"),
    ('Cairn.fix_counts',
     "            if reply is None or self.finished:\n                break\n            self.note_cart(name, args)\n",
     "            if reply is None or self.finished or not self.cart_took(name, args, reply.get('observation')):\n                break\n            self.note_cart(name, args)\n"),
    ('_v21_fix_counts', "    if _failed(seen) or obj.finished:\n", "    if not obj.cart_took(name, args, seen) or obj.finished:\n"),
    ('Cairn.cheaper_set',
     "                reply = self.act(self.roles['cart'], args)\n                if reply is None or self.finished:\n                    break\n",
     "                reply = self.act(self.roles['cart'], args)\n                if reply is None or self.finished:\n"
     "                    return '' if self.finished else f'Not run yet. Cairn began to replace the {self.items[main_no - 1].name} set with a cheaper one, but the store gave no answer to a cart change.'\n"),
    # removals: call sites
    ('KmAsk.interview',
     "        if KM_HINT_FIRST and KM_STORY_HINTS_ON:\n            try:\n                self.merge_story_hints()\n            except Exception:\n                pass\n", ""),
    ('KmAsk.interview',
     "        groups = self.groups_for(self.msgs_free()) if self.listing else []\n", ""),
    ('KmAsk.interview',
     "            batch = []\n            while groups and self.listing and not batch:\n                batch = self.ask_group(groups.pop(0), told)\n            batch = batch or self.ask_next(told)\n",
     "            batch = self.ask_next(told)\n"),
    ('KmAsk.next_ask',
     "                if self.pairs_on() and (not self.__dict__.get('late_asked')):\n                    return (number, left[:1] + self.pair_partner(number, left[0], left[1:]))\n", ""),
    ('KmAsk.settle', "            if crowded and KM_PAIR_FIRST:\n                self.__dict__['km_pairs_off'] = True\n", ""),
    ('KmAsk.settle',
     "        if KM_PAIR_FIRST and len(labels) == 2 and self.msg_limit > KM_SCARCE_MESSAGES:\n            self.settle_pair(number, labels, new, crowded)\n            return\n", ""),
]

REPLACE = {'_shuns_ok': SHUNS, 'Cairn.cart_took': CART_TOOK}
REMOVE_UNITS = ['KmAsk.story_hints', 'KmAsk.merge_story_hints', 'KmAsk.groups_for', 'KmAsk.ask_group', 'KmAsk.pairs_on',
                'KmAsk.pair_partner', 'KmAsk.settle_pair', '_v18_groups']
REMOVE_NAMES = ['V18_GROUP_ASK', 'V18_GROUP_MOST', 'KM_PAIR_FIRST', 'KM_STORY_HINTS_ON', 'KM_STORY_TOKENS', 'KM_STORY_HINTS']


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
    return head + code + tail


def remove_unit(text, name):
    head, _, tail = segment(text, locate(text)[name])
    return head.rstrip('\n') + '\n\n' + tail.lstrip('\n') if name.count('.') == 0 else head + tail.lstrip('\n')


def remove_assign(text, name):
    tree = ast.parse(text)
    node = next(n for n in tree.body if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and n.targets[0].id == name)
    lines = text.split('\n')
    return '\n'.join(lines[:node.lineno - 1] + lines[node.end_lineno:])


def main():
    raw = PATH.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == V4_SHA, 'forks/fork_3/agent.py is not v4'
    text = raw.decode('utf-8')
    before = locate(text)
    for name, old, new in EDITS:
        text = edit_unit(text, name, old, new)
    for name, code in REPLACE.items():
        text = replace_unit(text, name, code)
    for name in REMOVE_UNITS:
        text = remove_unit(text, name)
    for name in REMOVE_NAMES:
        text = remove_assign(text, name)
    after = locate(text)
    changed = sorted(n for n in after if n in before and ast.dump(after[n]) != ast.dump(before[n]))
    added = sorted(n for n in after if n not in before)
    removed = sorted(n for n in before if n not in after)
    assert set(removed) == set(REMOVE_UNITS), removed
    assert not [t for t in tokenize.generate_tokens(io.StringIO(text).readline) if t.type == tokenize.COMMENT], 'a comment'
    src = ast.parse(text)
    for name in REMOVE_NAMES + ['story_hints', 'merge_story_hints', 'groups_for', 'ask_group', 'pairs_on', 'pair_partner', 'settle_pair', '_v18_groups']:
        assert not [n for n in ast.walk(src) if (isinstance(n, ast.Name) and n.id == name) or (isinstance(n, ast.Attribute) and n.attr == name)], name
    PATH.write_text(text, encoding='utf-8')
    data = PATH.read_bytes()
    assert len(data) < 900000, len(data)
    print(f'units changed ({len(changed)}): {", ".join(changed)}')
    print(f'units added ({len(added)}): {", ".join(added)}')
    print(f'units removed ({len(removed)}): {", ".join(removed)}; module names removed: {", ".join(REMOVE_NAMES)}')
    print(f'written: {PATH.relative_to(ROOT)}: {len(data)} bytes, SHA-256 {hashlib.sha256(data).hexdigest()}')


if __name__ == '__main__':
    main()
