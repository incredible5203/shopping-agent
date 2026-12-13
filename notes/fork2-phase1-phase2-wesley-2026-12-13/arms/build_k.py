"""Prototype arm for one question-planning rule (phase-2 verification): the planner picks among the keys read, only.

The planner prompt allows a property "that no listed key names", and its hint rule asks the model to name the
property a story sentence points at, by a listed key "when one fits". The names the model then writes itself are
asked like any other, and the code keeps them where the model put them (a label with a hint text is never moved out
of the first three places). Measured: every known held-back property of races 49-52 (331 of 331) and of the local
replica is on an attribute key of the item's listings, and no own-named label named one.

  k1  PLAN: an unwritten preference is on a property the item's listings state; a hint chooses among the listed
      keys and gives no pick when none fits; the label is a listed key's name.
      Interview.lanes_in_order: a pick that names no key read for the item (the same words, part of them, or all
      of them and more, by the arm's own _names relation either way) is left out of the lane and traced (kind
      plan_unlisted). When no record of the
      item has been read, the picks stay as they are, because there is no key to choose from.

Input: an arm file; output: the arm with the rule, checked function by function (only lanes_in_order may differ).

usage: python3 -I -B build_k.py IN_PATH OUT_PATH
"""
import ast
import hashlib
import sys

text = open(sys.argv[1]).read()
EDITS = [
    ("An unwritten preference may be on a property that no listed key names.",
     "Every unwritten preference is on a property that the listings of that item state, so choose among the listed keys of the item and name nothing else; only for an item "
     "with no listed key, name the properties its listings would state."),
    ("each named by the property it is about.", "each named by the listed key it is about."),
    ("For each such sentence, name the one property it points at and the item it is about, in the order the story gives them.\\nName a hinted property by a listed key of that item "
     "when one fits the hint (a hint about who will wear it: the key for gender or audience; about its looks: the listed key for colour, pattern or finish that most of its listings "
     "carry); a property no listing of the item carries comes after the item\\'s three most carried keys.",
     "For each such sentence, choose the one listed key of the item it is about that the sentence points at, in the order the story gives them (a hint about who will wear it: the "
     "key for gender or audience; about its looks: the listed key for colour, pattern or finish that most of its listings carry). A sentence that points at no listed key of its "
     "item gives no pick."),
    ("\"label\" is the property\\'s plain name: for a listed key, all of the key\\'s words in plain spelling (\"lid colour\" for lidColour, \"rim finish\" for rim_finish; never "
     "shortened to \"colour\" or \"finish\"); only the property\\'s name, no example values, no brackets, no second property.",
     "\"label\" is the listed key\\'s plain name: all of the key\\'s words in plain spelling (\"lid colour\" for lidColour, \"rim finish\" for rim_finish; never shortened to "
     "\"colour\" or \"finish\"); only that name, no example values, no brackets, no second property."),
    ("            hinted[number] = {_words(spelled(h)) for h in hinted[number]}\n            lane = []\n            for pick in lanes[number]:\n"
     "                if all((_words(spelled(pick)) != _words(other) for other in lane)):\n                    lane.append(spelled(pick))\n",
     "            hinted[number] = {_words(spelled(h)) for h in hinted[number]}\n"
     "            read_keys = set(own) or ({key for _, key, _, _ in table} if len(self.items) == 1 else set())\n"
     "            lane = []\n            unlisted = []\n            for pick in lanes[number]:\n"
     "                mine = _spelled(spelled(pick))\n"
     "                if read_keys and (not any((_names(mine, _spelled(k)) or _names(_spelled(k), mine) for k in read_keys))):\n"
     "                    unlisted.append(pick)\n                    continue\n"
     "                if all((_words(spelled(pick)) != _words(other) for other in lane)):\n                    lane.append(spelled(pick))\n"
     "            if unlisted:\n                self.trace.append({'kind': 'plan_unlisted', 'item': number, 'labels': unlisted[:6]})\n"),
]
out = text
for old, new in EDITS:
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


def constants(src):
    got = {}
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            got[node.targets[0].id] = ast.dump(node.value)
    return got


a, b = funcs(text), funcs(out)
changed = sorted(n for n in a if a[n] != b[n])
assert sorted(a) == sorted(b) and changed == ['Interview.lanes_in_order'], changed
ca, cb = constants(text), constants(out)
assert sorted(ca) == sorted(cb) and sorted(n for n in ca if ca[n] != cb[n]) == ['PLAN'], sorted(n for n in ca if ca[n] != cb[n])
plan = next(ast.literal_eval(node.value) for node in ast.parse(out).body if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and node.targets[0].id == 'PLAN')
assert 'no listed key names' not in plan and 'three most carried keys' not in plan
open(sys.argv[2], 'w').write(out)
print(f'{sys.argv[2]}: PLAN and Interview.lanes_in_order differ; PLAN {len(plan)} chars; bytes {len(out.encode())}; sha256 {hashlib.sha256(out.encode()).hexdigest()}')
