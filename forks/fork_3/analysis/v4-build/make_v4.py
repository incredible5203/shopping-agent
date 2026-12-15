"""fork_3 v4: v3 with A1, A2 and B of the v4 plan (forks/fork_3/update-plan-agent-v4-2026-12-15.md).

Reads v3's bytes (forks/fork_3/agent.py as make_v3.py left it, checked by SHA-256), applies the edits below and writes
it back. Each edit is made inside one named unit (found by syntax tree) and must match there exactly once. Two units are
added after named units.

- **A1, the wrap-up honours the gates.** In `Cairn.finish` the answers of `gate('order')` and `gate('end')` are read.
  On "not yet" (the shopper's reply changes the task, or a hold) with `again`, the gate's text goes back to the loop,
  as the model's own checkout does in `run_calls`. Without `again` the order gate places no order, and the episode
  ends without a purchase: the decline review's and the strict rescue's code orders are skipped too, because the gate
  reads a later verdict with no call as "nothing left to do" (`gate`), so a second gate run could pass the order the
  shopper refused. The end gate without `again` still ends as before. Accepted gates behave as in v3.
- **A2, a code cart write counts only when the store took it.** New `Cairn.cart_took(name, args, seen)`: false when
  the store's answer carries a failure key with a value (`FAIL_KEY`, as `_failed` reads keys) or is a lone false (a
  race world answers `{"worked": true}`), looked for through single-key wrappers; or when the answer names known
  listings but not the listing an adding write named (a race world returns the cart with a store note that the line
  is sold out). `_failed`'s other test, a lone short string, is not used: it would read `{"status": "added"}` as a
  failure. Used at the three code cart writes:
  `fill_short_cart` (returns False before any note), `place_lines` (observes the answer and returns '' before the
  checkout) and `cheaper_set` (observes, stops, and returns a "Not run yet" text that `run_calls` gives to the loop
  instead of going on to the checkout).
- **B, an exclusion can be met by a listing that states another value.** New `_shuns_ok(block, need)`: for a must
  whose value starts with "not", "no", "without", "anything but", "anything except", "other than", "except" or
  "excluding", true when a field named for the property states a value and no field named for the property contains
  every word of the excluded value; None for any other must. `Cairn.states_needs` and `_v16_fit` accept an exclusion
  must when it is true. Every other must keeps v3's test, and an exclusion must that v3's test accepted is still
  accepted. "non" is left out: "non-stick" and "non-slip" are values the shopper wants, not exclusions. A value whose
  excluded part starts with a limit word ("no more than 200 cm", "not longer than …") is a limit, not an exclusion, and
  gets None, as does any must whose numeric test reads `broken`: a broken limit is never accepted (correction by the
  builder's review of the first build, `ab189881a`, which accepted a 250 cm listing for "no more than 200 cm").

Usage (repository root): python3 -I -B forks/fork_3/analysis/v4-build/make_v4.py
"""
import ast
import hashlib
import io
import tokenize
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
PATH = ROOT / 'forks/fork_3/agent.py'
V3_SHA = '58bf45d20fe4239af129956cb902f4f2ea54ed7846aea414fae63ce99bea037d'

EDITS = [
    ('Cairn.finish',
     """                    if self.left() >= 2:
                        self.gate('order')
                    if self.finished or self.left() <= 0:
                        return ''
                    reply = self.act(buy, args)
""",
     """                    if self.left() >= 2:
                        go, said = self.gate('order')
                        if not go and again:
                            return said
                    if self.finished or self.left() <= 0:
                        return ''
                    reply = self.act(buy, args) if go else None
"""),
    ('Cairn.finish',
     """                if self.left() >= 2:
                    self.gate('end')
""",
     """                if self.left() >= 2:
                    go, said = self.gate('end')
                    if not go and again:
                        return said
"""),
    ('Cairn.finish',
     """        whole = True
""",
     """        whole = True
        go = True
"""),
    ('Cairn.finish',
     """        if refuse and REVIEW_BUY and (not self.finished):
""",
     """        if refuse and REVIEW_BUY and go and (not self.finished):
"""),
    ('Cairn.finish',
     """        if V16_STRICT_RESCUE and refuse and buy and (not self.finished):
""",
     """        if V16_STRICT_RESCUE and refuse and buy and go and (not self.finished):
"""),
    ('Cairn.fill_short_cart',
     """                if faults or self.act(cart, args) is None:
                    return False
""",
     """                reply = None if faults else self.act(cart, args)
                if reply is None or not self.cart_took(cart, args, reply.get('observation')):
                    return False
"""),
    ('Cairn.place_lines',
     """            reply = self.act(cart, args)
            if reply is None or self.finished:
                return ''
""",
     """            reply = self.act(cart, args)
            if reply is None or self.finished:
                return ''
            if not self.cart_took(cart, args, reply.get('observation')):
                self.observe(cart, reply.get('observation'))
                return ''
"""),
    ('Cairn.cheaper_set',
     """                reply = self.act(self.roles['cart'], args)
                if reply is None or self.finished:
                    break
""",
     """                reply = self.act(self.roles['cart'], args)
                if reply is None or self.finished:
                    break
                if not self.cart_took(self.roles['cart'], args, reply.get('observation')):
                    self.observe(self.roles['cart'], reply.get('observation'))
                    return f'Not run yet. Cairn began to replace the {self.items[main_no - 1].name} set with a cheaper one, but the store did not take this cart change: ' + self.show(reply.get('observation'))
"""),
    ('Cairn.run_calls',
     """                    swapped = self.cheaper_set()
                    if swapped:
""",
     """                    swapped = self.cheaper_set()
                    if swapped.startswith('Not run yet'):
                        out.append((cid, swapped + '\\nCart now: ' + self.cart_text()))
                        continue
                    if swapped:
"""),
    ('Cairn.states_needs',
     """            if not any((_names(_spelled(prop), _spelled(k)) and words <= split(str(v)) for k, v in block.items())):
                return False
""",
     """            if not any((_names(_spelled(prop), _spelled(k)) and words <= split(str(v)) for k, v in block.items())) and (not _shuns_ok(block, need)):
                return False
"""),
    ('_v16_fit',
     """        elif _v16_limit_state(block, need) != 'kept':
            return None
""",
     """        elif _v16_limit_state(block, need) != 'kept' and (not _shuns_ok(block, need)):
            return None
"""),
]

ADD_AFTER = [
    ('Cairn.fill_short_cart', """
    def cart_took(self, name: str, args: dict[str, Any], seen: Any) -> bool:
        inner = seen
        for _ in range(3):
            if isinstance(inner, dict) and (any((value and re.search(FAIL_KEY, str(key), re.I) for key, value in inner.items())) or list(inner.values()) == [False]):
                return False
            if not (isinstance(inner, dict) and len(inner) == 1 and isinstance(next(iter(inner.values())), dict)):
                break
            inner = next(iter(inner.values()))
        spec = self.schemas.get(name, {}).get('properties') or {}
        flat = []
        for key, value in args.items():
            for one in value if isinstance(value, list) else [value]:
                flat.extend(one.items() if isinstance(one, dict) else [(key, one)])
        if any((isinstance(v, int) and (not isinstance(v, bool)) and v <= 0 for _, v in flat)):
            return True
        if any((isinstance(v, str) and isinstance((spec.get(k) or {}).get('enum'), list) and v in spec[k]['enum'][1:] for k, v in flat)):
            return True
        named = [v for _, v in flat if isinstance(v, str) and v in self.rows]
        text = _dump(seen)
        return not named or all((i in text for i in named)) or not any((i in text for i in self.rows))
"""),
    ('_v16_fit', """

def _shuns_ok(block, need):
    prop, _, value = str(need).partition(':')
    shun = re.fullmatch('\\\\s*(?:not|no|without|anything but|anything except|other than|except|excluding)\\\\s+(.+?)\\\\s*', value, re.I)
    if not shun or not prop.strip() or re.match('(?:more|less|fewer|greater|larger|smaller|bigger|higher|lower|longer|shorter|wider|narrower|taller|heavier|lighter|older|newer|thicker|thinner|over|under|above|below|beyond|exceeding|cheaper|dearer|than|up to|at most|at least)\\\\b', shun.group(1), re.I) or _v16_limit_state(block, need) == 'broken':
        return None
    split = lambda text: set(re.sub('[,/;|]', ' ', _words(text)).split())
    banned = split(shun.group(1))
    named = [str(v) for k, v in block.items() if _names(_spelled(prop), _spelled(k)) and v not in (None, '', [], {}) and (not isinstance(v, bool))]
    return bool(banned) and bool(named) and (not any((banned <= split(v) for v in named)))
"""),
]

CHANGED = {'Cairn.finish', 'Cairn.fill_short_cart', 'Cairn.place_lines', 'Cairn.cheaper_set', 'Cairn.run_calls',
           'Cairn.states_needs', '_v16_fit'}
ADDED = {'Cairn.cart_took', '_shuns_ok'}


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


def add_after(text, name, code):
    head, body, tail = segment(text, locate(text)[name])
    return head + body + code + tail


def module_level(text):
    tree = ast.parse(text)
    return {ast.unparse(n) for n in tree.body if not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}


def main():
    raw = PATH.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == V3_SHA, 'forks/fork_3/agent.py is not v3'
    text = raw.decode('utf-8')
    before, top_before = locate(text), module_level(text)
    for name, old, new in EDITS:
        text = edit_unit(text, name, old, new)
    for name, code in ADD_AFTER:
        text = add_after(text, name, code)
    after = locate(text)
    changed = sorted(n for n in after if n in before and ast.dump(after[n]) != ast.dump(before[n]))
    added = sorted(n for n in after if n not in before)
    removed = sorted(n for n in before if n not in after)
    assert set(changed) == CHANGED and set(added) == ADDED and not removed, (changed, added, removed)
    top_after = module_level(text)
    assert top_after == top_before, (sorted(top_before - top_after), sorted(top_after - top_before))
    assert not [t for t in tokenize.generate_tokens(io.StringIO(text).readline) if t.type == tokenize.COMMENT], 'a comment'
    PATH.write_text(text, encoding='utf-8')
    data = PATH.read_bytes()
    assert len(data) < 900000, len(data)
    print(f'units changed ({len(changed)}): {", ".join(changed)}')
    print(f'units added ({len(added)}): {", ".join(added)}; units removed 0; module level unchanged')
    print(f'written: {PATH.relative_to(ROOT)}: {len(data)} bytes, SHA-256 {hashlib.sha256(data).hexdigest()}')


if __name__ == '__main__':
    main()
