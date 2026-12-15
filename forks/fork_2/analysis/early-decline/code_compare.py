"""The code facts behind section 4 of early-decline-root-cause-2026-12-15.md, read from the files.

For fork_2 v17, v18 and v21 and the source (`sasu_v8`, public bytes):
  - the spend line, the soft line and the heavy-model ceiling (from the constants);
  - whether the loop has the soft clause, whether every model call is checked before it is sent (`fits`), and
    whether the loop's estimate has v21's cached-prefix branch;
  - the long prompt texts (module-level strings over 200 characters): which differ from the source's, and which of
    their added or removed sentences speak of ending without a purchase.

usage: python3 -I -B code_compare.py REPO_ROOT
"""
import ast
import os
import re
import sys

sys.dont_write_bytecode = True
root = sys.argv[1]
SOURCE = os.path.join(root, 'winners/research/consistency-2026-12-09/sources/06b18422-cab0-7988-8000-c61201e76116/agent.py')
FILES = [('source', SOURCE)] + [(v, os.path.join(root, f'forks/fork_2/agent_{v}.py')) for v in ('v17', 'v18', 'v21')]
CAPS = ((2.0, 30), (5.0, 90))
ENDING = re.compile(r'decline|without a purchase|refuse|end the episode|give up|stop', re.I)


def money(text):
    if 'self.spend_hard = 0.078' in text:
        return 0.078, 0.055, None
    cap = float(re.search(r'^CAP_SHARE = ([0-9.]+)', text, re.M).group(1))
    heavy = re.search(r'^HEAVY_SHARE = ([0-9.]+)', text, re.M)
    line = min(cap * c / t - 0.0067 for c, t in CAPS)
    ceiling = min(float(heavy.group(1)) * c / t - 0.0067 for c, t in CAPS) if heavy else line
    return round(line, 4), round(0.7 * line, 4), round(ceiling, 4)


def prompts(text):
    out = {}
    for node in ast.parse(text).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            try:
                value = ast.literal_eval(node.value)
            except Exception:
                continue
            if isinstance(value, str) and len(value) > 200:
                out[node.targets[0].id] = value
    return out


texts = {name: open(path).read() for name, path in FILES}
base = prompts(texts['source'])
for name, _ in FILES:
    text = texts[name]
    line, soft, ceiling = money(text)
    print(f'{name}: line ${line}, soft line ${soft}, heavy ceiling {("$" + str(ceiling)) if ceiling else "none"}; '
          f'soft clause in the loop {"self.loop_calls < self.limits.loop_calls or self.cost < self.limits.spend_soft" in text}; '
          f'check before every call {"def fits(self" in text}; cached-prefix loop estimate {"self.prefix_kept(messages)" in text}; '
          f'loop calls scaled by items {"self.limits.item_loops * extra" in text}')
    if name == 'source':
        continue
    mine = prompts(text)
    print(f'   long prompt texts: {len(mine)} (source {len(base)}); new {sorted(set(mine) - set(base))}; gone {sorted(set(base) - set(mine))}')
    for key in sorted(set(mine) & set(base)):
        if mine[key] == base[key]:
            continue
        a = re.split(r'(?<=[.!?])\s+', base[key])
        b = re.split(r'(?<=[.!?])\s+', mine[key])
        added, removed = [s for s in b if s not in a], [s for s in a if s not in b]
        about = [s for s in added + removed if ENDING.search(s)]
        print(f'   {key} differs: sentences added {len(added)}, removed {len(removed)}, of which about ending {len(about)}')
        for s in about[:6]:
            print(f'      {"+" if s in added else "-"} {s[:240]}')
