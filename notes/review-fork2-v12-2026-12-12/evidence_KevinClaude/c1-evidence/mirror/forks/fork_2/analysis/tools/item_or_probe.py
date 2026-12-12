"""Does an item name with "or" in a question raise pacing or confused replies? (Wesley's F10, races 49 and 50)

Reads the public race feedback harvested by notes/qualifying-replica/collect.py (kept outside the repository). Nothing
downloaded is executed.

**Messages.** Only messages about one item are counted, split by whether the item name holds "or" ("sweatshirt or
hoodie"). Each group is read for pacing and confused replies, and the two are compared within tasks, separately for
one-property and stacked messages.

**The classifiers.** The confused-reply pattern is broad: it covers both races' confused forms.

Usage: python3 -I item_or_probe.py RAW_DIR
"""
import sys, collections, statistics, re
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
import decline_probe as D, several_items_probe as S
CONF = re.compile(r"again|simpl|plain|lost|follow|greek|double dutch|missed|scrambled|what do you mean|what did (that|you) mean|muddle|"
                  r"explain|everyday|come again|pardon|easier way|coffee|technical|struggl|stuck|tangled|confus|puzzl|jumble|one ear|"
                  r"which bit|driving at|sense of|register|at sea|another way|clue|squint|whizzed|sailed over|put it again|say that again", re.I)
raw = sys.argv[1]
cells = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0, 0]))
for n, b, c in D.load(raw):
    for asked, reply in S.messages_of(c):
        if len(asked) != 1: continue
        item, props = asked[0]
        w = 'one property' if len(props) == 1 else 'stacked'
        has_or = ' or ' in f' {item} '
        cell = cells[(b['task_id'], w)][has_or]
        cell[0] += 1; cell[1] += bool(S.PACING.search(reply)); cell[2] += bool(CONF.search(reply)) and not S.PACING.search(reply)
for w in ('one property', 'stacked'):
    dp, dc, n, tot = [], [], 0, collections.Counter()
    for (t, ww), g in cells.items():
        if ww != w: continue
        for k in (True, False):
            tot[(k, 'n')] += g[k][0]; tot[(k, 'p')] += g[k][1]; tot[(k, 'c')] += g[k][2]
        if g[True][0] >= 2 and g[False][0] >= 2:
            dp.append(g[True][1] / g[True][0] - g[False][1] / g[False][0]); dc.append(g[True][2] / g[True][0] - g[False][2] / g[False][0])
    print(f"{w:12s} pooled: item name with 'or' n={tot[(True,'n')]} pacing {tot[(True,'p')]/max(1,tot[(True,'n')]):.1%} confused {tot[(True,'c')]/max(1,tot[(True,'n')]):.1%}; "
          f"without n={tot[(False,'n')]} pacing {tot[(False,'p')]/max(1,tot[(False,'n')]):.1%} confused {tot[(False,'c')]/max(1,tot[(False,'n')]):.1%}")
    if dp: print(f"   within {len(dp)} tasks: pacing {statistics.mean(dp):+.1%}, confused {statistics.mean(dc):+.1%}")
