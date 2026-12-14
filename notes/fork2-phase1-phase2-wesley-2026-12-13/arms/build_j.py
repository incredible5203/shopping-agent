"""Prototype arms for the cart judgment under the team's ceiling (phase 1 plan, section 5, contrast 1).

Under the ceiling of $0.0377 the source's cart judgment runs on the heavy model once at most: the guard's guess for
it is about $0.026 (the prompt carries up to 15 other listings at up to 900 characters each, and the output is
taken at its bound), and a second heavy call needs $0.02 of room that is never left after the first. The second
judgment, after the run has swapped to the listing the first one named, then goes to the light model, which can
turn the verdict round. With the source's own limits both run on the heavy model and the order passes.

  j1  The judgment is shown 8 other listings instead of 15, in the source's own order (the cheaper read listings of
      the cart's item first, then the others, cheapest first under a cheapest rule), each record as the source
      renders it. The judge still reads the listings itself; the call is smaller, so it is admitted more often.
  j2  A cart of one line that is the first listing the last review named as better is not reviewed again, as long
      as no requirement has changed since. The judge named that listing after reading its record; the second
      reading is the call that does not fit.
  j12 Both.
  j123 j1, j2 for reviews by the heavy model only, and j3: a cart that the heavy review found not right, naming a
      better listing, is refused once more when it comes back unchanged. In the first triage the loop (the light
      model) often took the named listing and passed, and sometimes sent the rejected cart again with its own
      reading of the records ("its type says blouse"); the source lets the same cart through the second time. Here
      the review stands once, then the cart goes through as before. Whether a review came from the heavy model is
      read from what the call cost (at least $0.004); a build would read it from the call itself.

  ej123 j123 on an arm that carries class E's cart check (v17's): the same two rules in check_cart, and in
      check_prompt the judge is shown the source's list of other listings (eight, cheaper first, read by the judge
      itself) in place of the listings v17's code has not ruled out. The source's functions for that list
      (cheaper_read, others, showing_order) are still in such an arm.

  ej2  The same aim inside class E's own check, after ej123 lost one-item passes: the source's full records made
      the judgment dear again and the guard refused it 95 times in 480 episodes. Here v17's short records stay,
      and two things change: the cheaper listings shown are every read listing of the item that costs less than
      the cart line, not only those v17's code has not ruled out (verdict_listings); and a short record carries the
      store's category label, which is what the judge needs to decide the kind (short_record). Plus the two rules
      of j123 in check_cart.

  ej3  ej2 without j2, and with the second review allowed on the heavy model when its own guess fits. In ej2 a
      cart kept without a second review failed three times on one task: the review had named, as better, a listing
      whose record does not state a required property, which the same judge rejects when that listing is the cart.
      v17's check is small enough for a second heavy judgment under the ceiling; what stops it is a fixed room of
      $0.02 asked of any heavy call (Runtime.judges). Here the check asks instead for the call's own guess plus the
      room of a light call (judged_check), and the guard's test before the call is unchanged.

  ej4  ej2 with one of the code's filters kept: a cheaper listing is shown to the judge only when its record
      states every property the requirements name (unstated_need is None). The triage of ej2 and ej3 showed the
      other side of taking the code out of the judge's view: on a task that asks for sleeves "not short", the judge
      named as better a listing that states no sleeve length ("it does not state a short sleeve, so it fits"), and
      the same judge rejects that listing when it is the cart. What a record does not state, code can tell; what
      kind of product a listing is, it cannot (the filters by title and by v17's rulings stay out).

      A correction (December 14): the filter does not do what this says. unstated_need passes over a record that
      does not carry the property at all, and over a requirement that is a negation; it names a need only when
      the record carries the property with another value. So ej4 still shows the judge a cheaper listing that is
      silent on a required property (the fork's own case for this, checks/picks.py, fails on it).

  ej5  The record, not the list. Reading the check prompts of v17's runs showed that v17 did show the judge the
      accepted cheaper listing, in every check that listed others; the judge said the dearer cart was right
      because the short record gave a title ("... Blouse") and no category. With the category label in the record
      the same judge names the listing ("it is in the Women's Sweaters and Cardigans aisle"). So what ej2 gained
      came from its second change, and its first (taking the fork's rulings out of the list) was not needed and
      is what lost the task with sleeves "not short". ej5 is class E's check with the list as v17 builds it
      (verdict_listings untouched, the fork's rulings and its silence rule in force), the category label in the
      short record, and the two rules of j123 in check_cart.

Input: an arm file with the source's cart check (G+T+Q+I), or for ej123, ej2, ej3, ej4 and ej5 with class E's;
output: the arm with the rule, checked function by function (only the functions named may differ).

usage: python3 -I -B build_j.py IN_PATH OUT_PATH j1|j2|j12|j123|ej123|ej2|ej3|ej4|ej5
"""
import ast
import hashlib
import sys

text = open(sys.argv[1]).read()
which = sys.argv[3]
assert which in ('j1', 'j2', 'j12', 'j123', 'ej123', 'ej2', 'ej3', 'ej4', 'ej5'), which
J1 = [("            prompt += f'\\n\\nOTHER LISTINGS SEEN ({label}):\\n' + self.others(ids, 15, first)\n",
       "            prompt += f'\\n\\nOTHER LISTINGS SEEN ({label}):\\n' + self.others(ids, 8, first)\n")]
J2 = [("        key = self.check_key(ids)\n        if key in self.checked or not self.judges(limit) or (not ids):\n            return ''\n        self.checked.add(key)\n",
       "        key = self.check_key(ids)\n"
       "        named = self.__dict__.get('review_named') or (None, set())\n"
       "        if len(ids) == 1 and ids[0] in named[1] and (named[0] == self.version) and (key not in self.checked):\n"
       "            self.checked.add(key)\n            self.verdicts[key] = True\n"
       "            self.trace.append({'kind': 'named_cart_kept', 'cart': ids})\n            return ''\n"
       "        if key in self.checked or not self.judges(limit) or (not ids):\n            return ''\n        self.checked.add(key)\n"),
      ("        better = [str(b) for b in _items(got.get('better')) if str(b) in self.rows and (not self.sold_out(str(b)))][:4]\n"
       "        text = 'A careful review says this cart is not right yet: '",
       "        better = [str(b) for b in _items(got.get('better')) if str(b) in self.rows and (not self.sold_out(str(b)))][:4]\n"
       "        self.review_named = (self.version, set(better[:1]))\n"
       "        text = 'A careful review says this cart is not right yet: '")]
J23 = [("        key = self.check_key(ids)\n        if key in self.checked or not self.judges(limit) or (not ids):\n            return ''\n        self.checked.add(key)\n",
        "        key = self.check_key(ids)\n"
        "        named = self.__dict__.get('review_named') or (None, set())\n"
        "        if len(ids) == 1 and ids[0] in named[1] and (named[0] == self.version) and (key not in self.checked):\n"
        "            self.checked.add(key)\n            self.verdicts[key] = True\n"
        "            self.trace.append({'kind': 'named_cart_kept', 'cart': ids})\n            return ''\n"
        "        stands = self.__dict__.setdefault('review_stands', {})\n"
        "        if key in stands and stands[key][0] < 1:\n"
        "            stands[key][0] += 1\n"
        "            self.trace.append({'kind': 'review_stands', 'cart': ids})\n"
        "            return 'This cart was reviewed and has not changed. ' + stands[key][1]\n"
        "        if key in self.checked or not self.judges(limit) or (not ids):\n            return ''\n        self.checked.add(key)\n"),
       ("        got = self.judged_check(limit, lead, prompt)\n",
        "        spent_before = self.cost\n        got = self.judged_check(limit, lead, prompt)\n        by_heavy = self.cost - spent_before >= 0.004\n"),
       ("        if better:\n            text += '. Listings that look better: ' + ', '.join(better)\n"
        "        return text + '. Fix the cart (or show the review is wrong by re-reading the records), then check out.'\n",
        "        if better:\n            text += '. Listings that look better: ' + ', '.join(better)\n"
        "        text += '. Fix the cart (or show the review is wrong by re-reading the records), then check out.'\n"
        "        if by_heavy and better:\n"
        "            self.review_named = (self.version, set(better[:1]))\n"
        "            self.__dict__.setdefault('review_stands', {})[key] = [0, text]\n"
        "        return text\n")]
EJ1 = [("        verdict = self.verdict_listings(ids)\n        if verdict:\n            prompt += '\\n\\n' + CHECK_OTHERS + '\\n' + verdict\n",
        "        if self.brief.get('pick') in ('cheapest', 'most', 'least'):\n"
        "            first = self.cheaper_read(ids)\n"
        "            label = 'first, for each cart line, the read listings of its item cheaper than the line that state nothing against its requirements, cheapest first; then the others' if first else 'newest first'\n"
        "            prompt += f'\\n\\nOTHER LISTINGS SEEN ({label}):\\n' + self.others(ids, 8, first)\n")]
EJ2 = [("                pools.append((sorted((i for i in self.cheaper_fits(number, ids, list(shown), self.price_of(line) or 0.0, line) if not self.ruled_out(i, number, True)), "
        "key=lambda i: self.price_of(i) or 0.0)[:self.limits.cheaper_read], f'cheaper than {line} and stating nothing against item {number}'))\n",
        "                top = self.price_of(line) or 0.0\n"
        "                pools.append((sorted((i for i in self.named_ids(number) if i in self.full and i not in ids and (i not in shown) and self.buyable(i) and (not self.sold_out(i)) "
        "and (self.price_of(i) is not None) and ((self.price_of(i) or 0.0) < top - 1e-09)), key=lambda i: self.price_of(i) or 0.0)[:self.limits.cheaper_read], "
        "f'read listings of item {number} that cost less than {line}'))\n"),
       ("        if self.sold_out(ident):\n            parts.append('sold out')\n        for owner, need in self.needs_now():\n",
        "        shelf = self.category_key()\n        if shelf and record.get(shelf):\n            parts.append(f'{shelf}: {record.get(shelf)}')\n"
        "        if self.sold_out(ident):\n            parts.append('sold out')\n        for owner, need in self.needs_now():\n")]
J3 = [("        key = self.check_key(ids)\n        if key in self.checked or not self.judges(limit) or (not ids):\n            return ''\n        self.checked.add(key)\n",
       "        key = self.check_key(ids)\n"
       "        stands = self.__dict__.setdefault('review_stands', {})\n"
       "        if key in stands and stands[key][0] < 1:\n"
       "            stands[key][0] += 1\n"
       "            self.trace.append({'kind': 'review_stands', 'cart': ids})\n"
       "            return 'This cart was reviewed and has not changed. ' + stands[key][1]\n"
       "        if key in self.checked or not self.judges(limit) or (not ids):\n            return ''\n        self.checked.add(key)\n"),
      ("        got = self.judged_check(limit, lead, prompt)\n",
       "        spent_before = self.cost\n        got = self.judged_check(limit, lead, prompt)\n        by_heavy = self.cost - spent_before >= 0.004\n"),
      ("        if better:\n            text += '. Listings that look better: ' + ', '.join(better)\n"
       "        return text + '. Fix the cart (or show the review is wrong by re-reading the records), then check out.'\n",
       "        if better:\n            text += '. Listings that look better: ' + ', '.join(better)\n"
       "        text += '. Fix the cart (or show the review is wrong by re-reading the records), then check out.'\n"
       "        if by_heavy and better:\n"
       "            self.__dict__.setdefault('review_stands', {})[key] = [0, text]\n"
       "        return text\n"),
      ("        judges = self.judges(limit)\n        got = None\n",
       "        judges = self.judges(limit)\n"
       "        if judges == [LIGHT] and self.cost <= limit and (self.cost + self.call_guess(HEAVY, [{'role': 'user', 'content': prompt}], 'check.judges') + self.limits.light_room <= self.limits.spend_hard):\n"
       "            judges = [HEAVY, LIGHT]\n"
       "            self.trace.append({'kind': 'second_heavy_review', 'cost': round(self.cost, 4)})\n"
       "        got = None\n")]
EJ4 = [(EJ2[0][0], EJ2[0][1].replace("and ((self.price_of(i) or 0.0) < top - 1e-09)), key=", "and ((self.price_of(i) or 0.0) < top - 1e-09) and (self.unstated_need(i, number) is None)), key=")), EJ2[1]]
assert EJ4[0][1] != EJ2[0][1]
out = text
for old, new in (J23 + [EJ2[1]] if which == 'ej5' else J23 + EJ4 if which == 'ej4' else J3 + EJ2 if which == 'ej3' else J23 + EJ2 if which == 'ej2' else J23 + EJ1 if which == 'ej123' else J23 + J1 if which == 'j123' else (J1 if '1' in which else []) + (J2 if '2' in which else [])):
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
want = (['CartCheck.check_cart'] if '2' in which else []) + (['CartCheck.check_prompt'] if '1' in which else [])
if which in ('ej2', 'ej4'):
    want = sorted(n for n in a if n.split('.')[-1] in ('check_cart', 'verdict_listings', 'short_record'))
if which == 'ej3':
    want = sorted(n for n in a if n.split('.')[-1] in ('check_cart', 'verdict_listings', 'short_record', 'judged_check'))
if which == 'ej5':
    want = sorted(n for n in a if n.split('.')[-1] in ('check_cart', 'short_record'))
assert sorted(a) == sorted(b) and changed == sorted(want), changed
open(sys.argv[2], 'w').write(out)
print(f'{sys.argv[2]}: {", ".join(changed)} differ; bytes {len(out.encode())}; sha256 {hashlib.sha256(out.encode()).hexdigest()}')
