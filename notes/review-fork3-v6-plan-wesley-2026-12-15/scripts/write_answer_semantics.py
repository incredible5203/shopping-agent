"""The second half of several_line_semantics.py: for several-line cart tools whose worlds have no cart view (the cart
shows only in the write's own answer), does a write replace the cart or keep earlier lines?

In these worlds a write's answer lists only the lines written, so comparing the listed lines cannot tell a replacing
tool from a merging one: "earlier lines dropped from the answer" follows by construction. The evidence is the answer's
total instead.
- Within each run, consecutive writes of the same tool are taken where the earlier answer held a listing the later
  write does not name.
- The later answer's total (its top-level whole number under a key with `total` or `due`) is compared with the sum,
  over its listed lines, of each line's two whole numbers multiplied (a price and a count).
- **Equal**: the cart holds only the listed lines, so the earlier line is gone (replace). Supported, not verified,
  because it relies on the total being the whole cart's.
- **Total above the sum**: lines not listed are still held (merge or add).

usage: python3 -I -B write_answer_semantics.py RAW_DIR=WORLD_PREFIX=TOOL ...
"""
import collections
import glob
import gzip
import json
import os
import re
import sys

PID = re.compile(r'p-[0-9a-f]{12}')


def write_lines(args):
    out = []
    for value in args.values():
        if isinstance(value, list):
            for one in value:
                if isinstance(one, dict):
                    ids = PID.findall(json.dumps(one))
                    counts = [v for v in one.values() if isinstance(v, int) and not isinstance(v, bool)]
                    if len(ids) == 1 and len(counts) == 1:
                        out.append((ids[0], counts[0]))
    return out


def answer_lines(node, out=None):
    out = [] if out is None else out
    if isinstance(node, list):
        for one in node:
            if isinstance(one, dict) and len([v for v in one.values() if isinstance(v, str) and PID.fullmatch(v)]) == 1:
                out.append(one)
            answer_lines(one, out)
    elif isinstance(node, dict):
        for v in node.values():
            answer_lines(v, out)
    return out


def total_of(node):
    if isinstance(node, dict):
        return next((v for k, v in node.items() if isinstance(v, int) and not isinstance(v, bool) and re.search('total|due', str(k), re.I)), None)
    return None


for spec in sys.argv[1:]:
    raw, world, tool = spec.split('=')
    verdict = collections.Counter()
    for path in glob.glob(os.path.join(raw, 'feedback', '*', '*.json.gz')):
        body = json.load(gzip.open(path))['body']
        if not str(body.get('family')).startswith(world):
            continue
        prev = None
        for s in body.get('interaction') or []:
            for c in s.get('calls') or []:
                if c.get('tool_name') != tool:
                    continue
                written = dict(write_lines(c.get('args') if isinstance(c.get('args'), dict) else {}))
                obs = c.get('observation')
                lines = answer_lines(obs)
                held = {next(v for v in line.values() if isinstance(v, str) and PID.fullmatch(v)) for line in lines}
                if not written or not held:
                    continue
                verdict['answers'] += 1
                verdict['answers listing only written lines'] += held <= set(written)
                if prev is not None and prev - set(written):
                    total = total_of(obs)
                    products = []
                    for line in lines:
                        ints = [v for v in line.values() if isinstance(v, int) and not isinstance(v, bool)]
                        products.append(ints[0] * ints[1] if len(ints) == 2 else None)
                    if total is None or None in products:
                        verdict['earlier line not written: total unreadable'] += 1
                    elif total == sum(products):
                        verdict['earlier line not written: total = listed lines (replace)'] += 1
                    elif total > sum(products):
                        verdict['earlier line not written: total above listed lines (kept)'] += 1
                    else:
                        verdict['earlier line not written: total below listed lines'] += 1
                prev = held
    print(f'{raw} {world} {tool}: {dict(verdict)}')
