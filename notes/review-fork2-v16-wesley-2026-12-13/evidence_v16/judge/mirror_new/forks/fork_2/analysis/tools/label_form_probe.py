"""Does a raw or ill-formed property label in a question draw more confused replies? (direction D7; Wesley's F11)

Reads the public race feedback harvested by notes/qualifying-replica/collect.py (kept outside the repository). Nothing
downloaded is executed.

**What a raw label is.** A property label in a question is "raw" when it carries a store-key artefact or is not a
property name:
- a key prefix or suffix ("fa pattern", "material filter");
- an underscore;
- "type of …";
- a purchase-option word ("options", "set pieces");
- a bare value word ("organic").

Every other label is plain.

**What is compared.** Messages asking one property about one item, within tasks: the confused-reply rate of raw
labels against plain ones, and the rate for our line (`train`, `sasu_v8`) against the field.

Usage: python3 -I label_form_probe.py RAW_DIR
"""
import collections
import re
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import decline_probe as D  # noqa: E402
import several_items_probe as S  # noqa: E402

CONF = re.compile(r"again|simpl|plain|lost|follow|greek|double dutch|missed|scrambled|what do you mean|what did (that|you) mean|muddle|"
                  r"explain|everyday|come again|pardon|easier way|coffee|technical|struggl|stuck|tangled|confus|puzzl|jumble|one ear|"
                  r"which bit|driving at|sense of|register|at sea|another way|clue|squint|whizzed|sailed over|put it again|say that again", re.I)
RAW = re.compile(r"\bfa\b|\bfilter\b|_|\btype of\b|\boptions?\b|set pieces|general styles|\borganic\b|\bclosuretype\b|\bmus\b|\bdetails?\b", re.I)


def main():
    conf = CONF
    cells = collections.defaultdict(lambda: {True: [0, 0], False: [0, 0]})
    ours = collections.Counter()
    for name, body, calls in D.load(sys.argv[1]):
        for asked, reply in S.messages_of(calls):
            if len(asked) != 1 or len(asked[0][1]) != 1:
                continue
            label = asked[0][1][0]
            raw = bool(RAW.search(label))
            confused = bool(conf.search(reply)) and not S.PACING.search(reply)
            cell = cells[body['task_id']][raw]
            cell[0] += 1
            cell[1] += confused
            if name in ('train', 'sasu_v8'):
                ours[(name, raw, confused)] += 1
    pooled = {k: [sum(c[k][0] for c in cells.values()), sum(c[k][1] for c in cells.values())] for k in (True, False)}
    print('one-property messages: raw label n={} confused {:.1%}; plain label n={} confused {:.1%}'.format(
        pooled[True][0], pooled[True][1] / max(1, pooled[True][0]), pooled[False][0], pooled[False][1] / max(1, pooled[False][0])))
    diffs = [c[True][1] / c[True][0] - c[False][1] / c[False][0] for c in cells.values() if c[True][0] >= 2 and c[False][0] >= 2]
    if diffs:
        print(f'within {len(diffs)} tasks: confused, raw minus plain {statistics.mean(diffs):+.1%}')
    for name in ('train', 'sasu_v8'):
        raw_n = ours[(name, True, True)] + ours[(name, True, False)]
        plain_n = ours[(name, False, True)] + ours[(name, False, False)]
        if raw_n + plain_n:
            print(f'{name}: raw labels {raw_n} of {raw_n + plain_n} one-property messages ({raw_n / (raw_n + plain_n):.0%})')


if __name__ == '__main__':
    main()
