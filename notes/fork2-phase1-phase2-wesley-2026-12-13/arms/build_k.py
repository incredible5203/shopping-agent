"""Prototype arms for one question-planning rule (phase-2 verification): the planner picks among the keys read, only.

The planner prompt allows a property "that no listed key names", and its hint rule asks the model to name the
property a story sentence points at, by a listed key "when one fits". The names the model then writes itself are
asked like any other, and the code keeps them where the model put them (a label with a hint text is never moved out
of the first three places). Measured: every known held-back property of races 49-52 (331 of 331) and of the local
replica is on an attribute key of the item's listings, and no own-named label named one.

  k1  PLAN: an unwritten preference is on a property the item's listings state; a hint chooses among the listed
      keys and gives no pick when none fits; the label is a listed key's name.
      Interview.lanes_in_order: a pick that names no key read for the item (the same words, part of them, or all
      of them and more, by the arm's own _names relation either way) is left out of the lane and traced (kind
      plan_unlisted). When no record of the item has been read, the picks stay as they are, because there is no
      key to choose from.

  k2  k1, and the model keeps its part in spelling: the label is the key's name with an evident misspelling put
      right (PLAN), a pick that spells a key read differently counts as that key (the same letters once spaces are
      dropped; or, for names without digits, two neighbouring letters swapped (five letters or more) or one letter
      added or left out (six or more); new helper _spelt_alike), and a key that a lane entry already spells is not added to the
      lane a second time. A changed letter does not count: it would join "frame height" and "frame weight". On the
      keys shown in the 360 tasks of races 49-52 the helper joins 13 pairs, all of them one property in two
      spellings ("shoe closure type" and "shoe closuretype", "view finder" and "viewfinder", "heel height" and
      "heel hight", "output voltage" and "output voltage v").

  k3  k1 with the model's spelling as what is said, not as what is kept. k2 kept the model's corrected name as a
      lane entry of its own, and the misspelt key came back beside it through the lane's guard keys; the lane's
      bookkeeping goes by key names everywhere. In k3 a pick that spells exactly one key of the item differently
      (_spelt_alike) stands for that key in the lane, and the question says the model's spelling (PLAN as in k2;
      lanes_in_order.spelled records it, traced as kind respelt; question, ask_text and told_about use it).

  k5a, k5b  k3 with its two faults removed (phase 2 study, sections 6.4 and 6.5).
      The wording fault: with k1's sentences the plan model writes its working before the JSON in a third of its
      replies ("The request has no ASK FIRST section, so I start with hinted properties..."), 530 output tokens
      against 176, because the rule now asks it to match each story sentence to a listed key and the plan call has
      no room to think elsewhere. k5a tells it, where the reply is asked for, to work that out without writing it
      down. k5b says so at the head of the prompt as well.
      The other fault: when the item owns no category label among the records read, the step that lets a key
      stand for a name spelt differently had no keys to look at, and both spellings were asked. It now looks at
      the same keys the check of k1 uses in that case (every key read, for a one-item request).

  k6  k5a with a place of its own for the spelling. In k3 the model's spelling rode on its pick: a key was put
      right only when the model picked it and wrote the pick's name differently, and a key that came into the
      question order from the code was asked as listed. Once the plan model no longer wrote its working (k5a), it
      also put a misspelt key right less than half as often (20 of 112 names on the misspelt-key condition
      against 48). Here the reply has a field of its own, "spelt", written before the picks: every listed key
      with an evident misspelling, with its name put right, whether picked or not. The code takes an entry only
      when it is another spelling of a key read (_spelt_alike), and then says that key by the name given wherever
      the key is asked; a message never says one name twice (two keys read that are one name).
      Measured in the phase 2 study, section 6.6: 81 names put right and 91 needs heard of 112 where keys are
      misspelt (k3: 48 and 66), no words before the JSON in 480 clean episodes, one key respelt there (a
      run-together key of the catalogue), and on the keys of 360 race tasks no key respelt that carries a
      held-back property's own name. This is the form to build.

Input: an arm file; output: the arm with the rule, checked function by function (only the functions named may
differ; k2, k3, k5 and k6 add _spelt_alike).

usage: python3 -I -B build_k.py IN_PATH OUT_PATH k1|k2|k3|k5a|k5b|k6
"""
import ast
import hashlib
import re
import sys

text = open(sys.argv[1]).read()
which = sys.argv[3]
assert which in ('k1', 'k2', 'k3', 'k5a', 'k5b', 'k6'), which
fixed = which if which in ('k5a', 'k5b', 'k6') else ''
if fixed:
    which = 'k3'            # the k3 edits first, then the two repairs below
LABEL_OLD = ("\"label\" is the property\\'s plain name: for a listed key, all of the key\\'s words in plain spelling (\"lid colour\" for lidColour, \"rim finish\" for rim_finish; never "
             "shortened to \"colour\" or \"finish\"); only the property\\'s name, no example values, no brackets, no second property.")
LABEL_K1 = ("\"label\" is the listed key\\'s plain name: all of the key\\'s words in plain spelling (\"lid colour\" for lidColour, \"rim finish\" for rim_finish; never shortened to "
            "\"colour\" or \"finish\"); only that name, no example values, no brackets, no second property.")
LABEL_K2 = ("\"label\" is the listed key\\'s plain name: all of the key\\'s words in plain spelling, with an evident misspelling in the key put right (\"lid colour\" for lidColour, "
            "\"rim finish\" for rim_finish, \"closure type\" for closuretype; never shortened to \"colour\" or \"finish\"); only that name, no example values, no brackets, no second "
            "property.")
LANE_OLD = ("            hinted[number] = {_words(spelled(h)) for h in hinted[number]}\n            lane = []\n            for pick in lanes[number]:\n"
            "                if all((_words(spelled(pick)) != _words(other) for other in lane)):\n                    lane.append(spelled(pick))\n")
LANE_NEW = ("            hinted[number] = {_words(spelled(h)) for h in hinted[number]}\n"
            "            read_keys = set(own) or ({key for _, key, _, _ in table} if len(self.items) == 1 else set())\n"
            "            lane = []\n            unlisted = []\n            for pick in lanes[number]:\n"
            "                mine = _spelled(spelled(pick))\n"
            "                if read_keys and (not any((_names(mine, _spelled(k)) or _names(_spelled(k), mine)ALIKE for k in read_keys))):\n"
            "                    unlisted.append(pick)\n                    continue\n"
            "                if all((_words(spelled(pick)) != _words(other) for other in lane)):\n                    lane.append(spelled(pick))\n"
            "            if unlisted:\n                self.trace.append({'kind': 'plan_unlisted', 'item': number, 'labels': unlisted[:6]})\n")
TAIL_OLD = ("            for key in keys:\n                if all((_words(key) != _words(other) for other in lanes[number])):\n                    lanes[number].append(key)\n")
TAIL_K2 = ("            for key in keys:\n                if all((_words(key) != _words(other) and (not _spelt_alike(key, other)) for other in lanes[number])):\n"
           "                    lanes[number].append(key)\n")
ANCHOR = "def _names(prop: frozenset[str], key: frozenset[str]) -> bool:\n"
ALIKE = '''def _spelt_alike(a: str, b: str) -> bool:
    x, y = (re.sub('[^a-z0-9]+', ' ', re.sub('([a-z0-9])([A-Z])', '\\\\1 \\\\2', str(s)).lower()).split() for s in (a, b))
    if not x or not y:
        return False
    p, q = (''.join(x), ''.join(y))
    if p == q:
        return True
    if min(len(p), len(q)) < 5 or abs(len(p) - len(q)) > 1 or p[0] != q[0] or re.search('[0-9]', p + q):
        return False
    if len(p) == len(q):
        diff = [i for i in range(len(p)) if p[i] != q[i]]
        return len(diff) == 2 and diff[1] == diff[0] + 1 and (p[diff[0]] == q[diff[1]]) and (p[diff[1]] == q[diff[0]])
    s, l = (p, q) if len(p) < len(q) else (q, p)
    i = next((i for i in range(len(s)) if s[i] != l[i]), len(s))
    return len(s) >= 6 and s[i:] == l[i + 1:]


'''
SPELLED_OLD = ("                same = next((k for k in own if plain(k) == plain(label)), None)\n                if same is not None:\n                    return same\n")
SPELLED_K3 = (SPELLED_OLD + "                alike = [k for k in own if _spelt_alike(label, k)]\n                if len(alike) == 1:\n"
              "                    if self.__dict__.setdefault('said_as', {}).get(alike[0]) != label:\n"
              "                        self.said_as[alike[0]] = label\n"
              "                        self.trace.append({'kind': 'respelt', 'key': alike[0], 'said': label})\n"
              "                    return alike[0]\n")
QUESTION_OLD = "        text = f'What {label} would you like for the {self.item_said(number)}'\n"
QUESTION_K3 = "        text = f\"What {self.__dict__.get('said_as', {}).get(_words(label), label)} would you like for the {self.item_said(number)}\"\n"
ASK_OLD = ("        if len(labels) >= 2:\n            return f\"What {', '.join(labels[:-1])} or {labels[-1]} would you like for the {self.item_said(number)}?\"\n")
ASK_K3 = ("        if len(labels) >= 2:\n            said = [self.__dict__.get('said_as', {}).get(_words(x), x) for x in labels]\n"
          "            return f\"What {', '.join(said[:-1])} or {said[-1]} would you like for the {self.item_said(number)}?\"\n")
TOLD_OLD = "    def told_about(self, number: int, label: str) -> bool:\n        mine = _spelled(label)\n"
TOLD_K3 = "    def told_about(self, number: int, label: str) -> bool:\n        mine = _spelled(self.__dict__.get('said_as', {}).get(_words(label), label))\n"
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
    (LABEL_OLD, LABEL_K1 if which == 'k1' else LABEL_K2),
    (LANE_OLD, LANE_NEW.replace('ALIKE', '' if which == 'k1' else ' or _spelt_alike(pick, k)')),
]
if which == 'k2':
    EDITS += [(TAIL_OLD, TAIL_K2), (ANCHOR, ALIKE + ANCHOR)]
if which == 'k3':
    EDITS += [(ANCHOR, ALIKE + ANCHOR), (SPELLED_OLD, SPELLED_K3), (QUESTION_OLD, QUESTION_K3), (ASK_OLD, ASK_K3), (TOLD_OLD, TOLD_K3)]
REPAIRS = [
    # the reply: worked out without being written down
    ("Choose up to COUNT for each item, best first. Return ONE JSON object and nothing else: ",
     "Choose up to COUNT for each item, best first. Work this out without writing it down: your whole reply is ONE JSON object, with no word before or after it: "),
    # the keys a name may stand for, when the item owns no category label among the records read
    ("                    named |= _spelled(label)\n\n            def spelled(label: str) -> str:\n",
     "                    named |= _spelled(label)\n"
     "            known = list(own) or (list(dict.fromkeys((key for _, key, _, _ in table))) if len(self.items) == 1 else [])\n\n"
     "            def spelled(label: str) -> str:\n"),
    ("                same = next((k for k in own if plain(k) == plain(label)), None)\n", "                same = next((k for k in known if plain(k) == plain(label)), None)\n"),
    ("                alike = [k for k in own if _spelt_alike(label, k)]\n", "                alike = [k for k in known if _spelt_alike(label, k)]\n"),
    ("                wider = [k for k in own if mine and mine < _spelled(k) and (_spelled(k) - mine <= named)]\n",
     "                wider = [k for k in known if mine and mine < _spelled(k) and (_spelled(k) - mine <= named)]\n"),
]
HEAD = ("PLAN = 'You choose the questions a shopping agent sends to a shopper. ",
        "PLAN = 'You choose the questions a shopping agent sends to a shopper, and your whole reply is one JSON object. ")
SLOT = [
    # after the repairs: the reply's field for spellings, and the code that reads it
    ("{\"ask\": [{\"item\": item number, \"label\": \"...\", \"hint\": \"at most 8 of the story\\'s words it comes from, or an empty string\"}]}, each item\\'s picks in rank order'",
     "{\"spelt\": {\"a listed key, as it is listed\": \"its name put right\"}, \"ask\": [{\"item\": item number, \"label\": \"...\", "
     "\"hint\": \"at most 8 of the story\\'s words it comes from, or an empty string\"}]}. \"spelt\" comes first and has an entry for every listed key with an evident misspelling in "
     "its name (letters swapped, a letter missing or one too many, two words run together), whether you pick that key or not: {\"closuretype\": \"closure type\", "
     "\"lenght\": \"length\"}; it is {} when no listed key is misspelt. \"ask\" holds each item\\'s picks in rank order'"),
    ("    def lanes_in_order(self, lanes, table, hinted, plan):\n        for number in lanes:\n",
     "    def lanes_in_order(self, lanes, table, hinted, plan):\n"
     "        keys_read = {key for _, key, _, _ in table}\n"
     "        spelt = plan.get('spelt') if isinstance(plan.get('spelt'), dict) else {}\n"
     "        for raw, right in spelt.items():\n"
     "            key, said = (_words(str(raw)), _words(str(right)))\n"
     "            if key in keys_read and said and said != key and _spelt_alike(said, key) and (self.__dict__.setdefault('said_as', {}).get(key) != said):\n"
     "                self.said_as[key] = said\n"
     "                self.trace.append({'kind': 'respelt', 'key': key, 'said': said})\n"
     "        for number in lanes:\n"),
    ("            said = [self.__dict__.get('said_as', {}).get(_words(x), x) for x in labels]\n"
     "            return f\"What {', '.join(said[:-1])} or {said[-1]} would you like for the {self.item_said(number)}?\"\n",
     "            said = list(dict.fromkeys((self.__dict__.get('said_as', {}).get(_words(x), x) for x in labels)))\n"
     "            if len(said) >= 2:\n"
     "                return f\"What {', '.join(said[:-1])} or {said[-1]} would you like for the {self.item_said(number)}?\"\n"),
]
out = text
for old, new in EDITS + (REPAIRS if fixed else []) + ([HEAD] if fixed == 'k5b' else []) + (SLOT if fixed == 'k6' else []):
    assert out.count(old) == 1, (out.count(old), old[:70])
    out = out.replace(old, new)
compile(out, 'arm', 'exec')

if which in ('k2', 'k3'):
    space = {'re': re}
    exec(ALIKE, space)   # the helper alone: it uses nothing of the arm
    alike = space['_spelt_alike']
    same = [('closure type', 'closuretype'), ('shoes closure type', 'shoes_closuretype'), ('matrial', 'material'), ('lenght', 'length'), ('lidColour', 'lid colour'),
            ('neck line', 'neckline'), ('wieght', 'weight'), ('pack sizes', 'pack size'), ('heel hight', 'heel height'), ('output voltage', 'output voltage v'),
            ('view finder', 'viewfinder'), ('include', 'included'), ('stlye', 'style')]
    other = [('heel type', 'heel height'), ('pack size', 'pack type'), ('width', 'weight'), ('storage', 'voltage'), ('capacity', 'capacitor'), ('form', 'from'), ('size', 'sizes'),
             ('gender', 'material'), ('weight', 'height'), ('colour', 'cooler'), ('', 'colour'), ('tripod height', 'tripod weight'), ('card type', 'cord type'),
             ('kurta length', 'kurti length'), ('ddr3 1600 mhz', 'ddr3 l 1600 mhz'), ('stone type', 'stone type 2'), ('option', 'option 1'), ('bedding size', 'bedding size 2'),
             ('frame height', 'frame weight'), ('power', 'powder')]
    assert all(alike(a, b) and alike(b, a) for a, b in same), [p for p in same if not (alike(*p) and alike(p[1], p[0]))]
    assert not any(alike(a, b) or alike(b, a) for a, b in other), [p for p in other if alike(*p) or alike(p[1], p[0])]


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
added = sorted(set(b) - set(a))
WANT = {'k1': ['Interview.lanes_in_order'], 'k2': ['Interview.lanes_in_order'],
        'k3': ['Interview.ask_text', 'Interview.lanes_in_order', 'Interview.question', 'Interview.told_about']}
assert not set(a) - set(b) and changed == WANT[which] and added == ([] if which == 'k1' else ['_spelt_alike']), (changed, added)
ca, cb = constants(text), constants(out)
assert sorted(ca) == sorted(cb) and sorted(n for n in ca if ca[n] != cb[n]) == ['PLAN'], sorted(n for n in ca if ca[n] != cb[n])
plan = next(ast.literal_eval(node.value) for node in ast.parse(out).body if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and node.targets[0].id == 'PLAN')
assert 'no listed key names' not in plan and 'three most carried keys' not in plan
open(sys.argv[2], 'w').write(out)
print(f'{sys.argv[2]}: PLAN and ' + ', '.join(WANT[which]) + ' differ' + (', _spelt_alike added' if which != 'k1' else '') + f'; PLAN {len(plan)} chars; bytes {len(out.encode())}; '
      f'sha256 {hashlib.sha256(out.encode()).hexdigest()}')
