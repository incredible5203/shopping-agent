"""Change F's trial bars that run_lines.py does not read (README.md beside this file). Offline; reads run folders.

F1  every light loop call made at F's estimate cost at most that estimate. A `loop_guess` trace entry is matched to
    the first light-model loop row of the episode's calls record at or after its time; an entry followed by a refusal
    (`spend_skip` of the light model) has no call and is skipped.
E1  goals met: the F arm against v19 on the same cells and seeds, all baskets summed.
E2  in the baskets where v19's episode starved (a `starved` entry), the F arm's light loop calls against v19's.
It also reports whole baskets and starved episodes per arm.

Usage:  python3 -I -B f_bars.py --f RUN_DIR [RUN_DIR ...] --v19 RUN_DIR [RUN_DIR ...]
Runs are paired by their folder name's cell and seed (K6-v19f-s0 with K6-v19-s0).
"""
import ast
import glob
import json
import os
import re
import sys

sys.dont_write_bytecode = True
LIGHT = 'anthropic/claude-haiku-5.5'


def load(run):
    out = {}
    for line in open(os.path.join(run, 'episodes.jsonl')):
        e = json.loads(line)
        task = e['task']
        v = e.get('verdict')
        try:
            v = ast.literal_eval(v) if isinstance(v, str) else v
        except Exception:
            v = {}
        parts = [p for d in (v.get('details') or []) for p in (d.get('parts') or [])] if isinstance(v, dict) else []
        path = next(iter(glob.glob(os.path.join(run, 'events', f'*{task}*.json'))), None)
        evs = []
        if path:
            raw = json.load(open(path))
            evs = [x for x in (raw if isinstance(raw, list) else raw.get('events', [])) if isinstance(x, dict)]
        out[task] = {'goals': sum(p.get('category') == 'correct' for p in parts), 'whole': bool(v.get('correct')) if isinstance(v, dict) else False,
                     'events': evs}
    return out


def rows_of(evs):
    return next((e.get('model', []) for e in reversed(evs) if e.get('kind') == 'calls'), [])


def key(run):
    name = os.path.basename(run.rstrip('/'))
    m = re.match(r'(K\w*?)-[^-]+-s(\d+)$', name)
    return (m.group(1), m.group(2)) if m else (name, '')


def main():
    args = sys.argv[1:]
    fi, vi = args.index('--f'), args.index('--v19')
    f_runs, v_runs = args[fi + 1:vi], args[vi + 1:]
    f_by, v_by = {key(r): load(r) for r in f_runs}, {key(r): load(r) for r in v_runs}
    over = checked = 0
    for run, eps in f_by.items():
        for task, ep in eps.items():
            evs = ep['events']
            loops = sorted([r for r in rows_of(evs) if r.get('call') == 'loop' and r.get('model') == LIGHT], key=lambda r: r.get('at', 0))
            for i, e in enumerate(evs):
                if e.get('kind') != 'loop_guess':
                    continue
                after = evs[i + 1] if i + 1 < len(evs) else {}
                if after.get('kind') == 'spend_skip' and after.get('model') == LIGHT:
                    continue
                row = next((r for r in loops if r.get('at', 0) >= e.get('at', 0) - 0.05), None)
                if row is None:
                    continue
                checked += 1
                if (row.get('usd') or 0) > e['f'] + 1e-9:
                    over += 1
                    print(f'   F1 over: {run} {task[:40]} cost {row.get("usd")} > estimate {e["f"]}')
    print(f'F1: light loop calls made at F\'s estimate: {checked}; costing more than it: {over} -> {"PASS" if over == 0 else "FAIL"}')
    gf = gv = wf = wv = sf = sv = 0
    lf = lv = 0
    for k in sorted(f_by):
        if k not in v_by:
            print(f'   no v19 run for {k}')
            continue
        for task, ep in f_by[k].items():
            other = v_by[k].get(task)
            if other is None:
                continue
            gf += ep['goals']; gv += other['goals']; wf += ep['whole']; wv += other['whole']
            sf += any(e.get('kind') == 'starved' for e in ep['events'])
            starved = any(e.get('kind') == 'starved' for e in other['events'])
            sv += starved
            if starved:
                lf += sum(1 for r in rows_of(ep['events']) if r.get('call') == 'loop' and r.get('model') == LIGHT)
                lv += sum(1 for r in rows_of(other['events']) if r.get('call') == 'loop' and r.get('model') == LIGHT)
    print(f'E1: goals met, F {gf} against v19 {gv} (bar: F >= v19 - 5) -> {"PASS" if gf >= gv - 5 else "FAIL"}')
    print(f'E2: in the {sv} baskets where v19 starved, light loop calls F {lf} against v19 {lv} (bar: F > v19) -> {"PASS" if sv and lf > lv else "FAIL" if sv else "NOT REACHED"}')
    print(f'reported: whole baskets F {wf}, v19 {wv}; starved episodes F {sf}, v19 {sv}')


if __name__ == '__main__':
    main()
