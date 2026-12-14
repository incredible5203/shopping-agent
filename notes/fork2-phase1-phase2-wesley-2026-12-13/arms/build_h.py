"""Prototype arms for hearing rules, each a small change to an arm's interview (phase-2 verification).

  h1  With a budget of two messages, ask one property per message. A list risks a reply that answers nothing
      ("one at a time"), which costs half the budget; in races 49-52 every world with two messages had such
      shoppers, and one-property questions revealed a held-back property 76% to 100% of the time in every world.
  h2  A reply that says the shopper did not follow the message settles nothing: the same question is asked once
      more. The source reads such a reply as "no preference" and drops the properties it listed. HEAR gets an
      "unclear" field; the shortcut that skips the reading of a quiet reply to a one-property question is removed,
      so that every reply is read.

  h3  The last message the budget allows lists up to eight properties instead of three. Nothing is lost by a
      wide last question, and the shopper answers the first listed property it holds; in races 49-52 the agents
      that end with a list of eight heard 69-70% of the held-back properties of one-item tasks at a budget of
      three, against the source's 61%.

  h5  A reply that reveals one name of a list leaves the names behind it open. Interview.settle marks every name
      of a list of up to three as done after any reply that is not a pacing reply, also when the reply answered
      the first name only; the second name of a pair is then never asked again. The shopper answers the first
      subject it holds. With h5 the short-list rule applies only when the reply reveals nothing; after a reveal
      the names behind the answered one lead the next question, which is what the arm already does for lists of
      four or more (Interview.reorder_lane). Phase 2 study, section 3.7: in races 49-52 the source left 86 names
      behind an answered one on one-item tasks and never listed one again; 3 of them were a held-back property.
      Not run: the replica has one task with two held-back needs, and the case arose in 3 of its 244 episodes.

Input: an arm file; output: the arm with the chosen rules, checked function by function (only the functions named
below may differ).

usage: python3 -I -B build_h.py IN_PATH OUT_PATH h1|h2|h3|h5|h12|h123
"""
import ast
import hashlib
import sys

text = open(sys.argv[1]).read()
which = sys.argv[3]
H1 = [(
    "    def interview(self) -> str:\n        self.asked = True\n        if self.msgs_free() <= 0:\n            return ''\n",
    "    def interview(self) -> str:\n        self.asked = True\n        if self.msgs_free() <= 0:\n            return ''\n"
    "        if self.msg_limit <= 2 and self.listing:\n            self.ask_mode = 'single'\n            self.trace.append({'kind': 'single_asks', 'messages': self.msg_limit})\n",
)]
H2 = [
    ('], "budget": the new limit of the budget',
     '], "unclear": [numbers of the questions whose answer says it did not follow the message or wants it again, shorter, simpler or in other words, and states no preference], "budget": the new limit of the budget'),
    ("        if max(sizes + [1]) <= 1 and self.quiet_reply(sent):\n            self.trace.append({'kind': 'quiet_reply', 'a': sent[0][2][:80]})\n            return {}\n", ""),
    ("        self.quiet_lists: list[tuple[int, list[str]]] = []\n", "        self.quiet_lists: list[tuple[int, list[str]]] = []\n        self.unclear_asked: set[Any] = set()\n"),
    ("        crowded = any((_count(x) == 1 for x in _items(heard.get('crowded'))))\n        answered = {self.answered_label(labels, [need]) for need in new} - {-1}\n",
     "        crowded = any((_count(x) == 1 for x in _items(heard.get('crowded'))))\n"
     "        if not new and (not crowded) and any((_count(x) == 1 for x in _items(heard.get('unclear')))) and ((number, tuple(labels)) not in self.unclear_asked):\n"
     "            self.unclear_asked.add((number, tuple(labels)))\n            self.trace.append({'kind': 'ask_again', 'item': number, 'labels': list(labels)})\n            return\n"
     "        answered = {self.answered_label(labels, [need]) for need in new} - {-1}\n"),
    ("        if crowded and (not answered):\n            self.lists_off(first)\n            return batch\n",
     "        if crowded and (not answered):\n            self.lists_off(first)\n            return batch\n"
     "        again = (first, tuple((label for _, labels in parts for label in labels)))\n"
     "        if not answered and any((_count(x) == 1 for x in _items(heard.get('unclear')))) and (again not in self.unclear_asked):\n"
     "            self.unclear_asked.add(again)\n            self.trace.append({'kind': 'ask_again', 'item': first, 'labels': list(again[1])})\n            return batch\n"),
]
H3 = [("        self.list_last = 3\n", "        self.list_last = 8\n")]
H5 = [("        if not crowded and len(labels) <= self.limits.list_short:\n            used.update((_words(label) for label in labels))\n",
       "        if not crowded and (not new) and len(labels) <= self.limits.list_short:\n            used.update((_words(label) for label in labels))\n")]
out = text
for old, new in (H1 if '1' in which else []) + (H2 if '2' in which else []) + (H3 if '3' in which else []) + (H5 if '5' in which else []):
    assert out.count(old) == 1, (out.count(old), old[:70])
    out = out.replace(old, new)
compile(out, 'arm', 'exec')


def funcs(src):
    got = {}

    def walk(node, prefix):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                got[prefix + child.name] = ast.dump(child)
                walk(child, prefix + child.name + '.')
            elif isinstance(child, ast.ClassDef):
                walk(child, prefix + child.name + '.')
    walk(ast.parse(src), '')
    return got


a, b = funcs(text), funcs(out)
changed = sorted(n for n in a if a[n] != b[n])
assert sorted(a) == sorted(b), 'functions added or lost'
print(f'{sys.argv[2]} ({which}): functions changed {changed}; bytes {len(out.encode())}; sha256 {hashlib.sha256(out.encode()).hexdigest()}')
open(sys.argv[2], 'w').write(out)
