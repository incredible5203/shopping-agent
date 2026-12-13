"""Per-run heard requirements as (category, property) pairs, using shopper_replies.py's dialect-free classes
(spread and per-task vocabulary over the whole field, as field_divergence.py does) plus the reply's "<property> of
the <item>" form mapped to one of the task's item categories. Held back = (category, property) heard by 2+ runs
of the task. Imported by the analysis scripts; run directly it prints coverage stats.
"""
import collections, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
TOOLS = '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools'
sys.dont_write_bytecode = True
sys.path.insert(0, TOOLS)
import shopper_replies as S  # noqa: E402
import race_process_probe as P  # noqa: E402

OF = re.compile(r"\b([a-z][a-z0-9 /&'-]{0,40}?) of (?:the |your |those |these )?([a-z][a-z0-9 ,/&'-]{2,60}?)(?=\s+(?:simply|must|has|have|stays|stay|should|matching|lands|land|come|comes|is|are|to|at|as|be|being|needs|need|set|pinned|but|that|which|equal|equals|exactly|reading|read|showing|show|sitting|sits|on|in|,|\.)|[,.;!?]|$)", re.I)


def norm(s):
    return re.sub(r'[^a-z0-9]+', ' ', s.lower()).strip()


def item_cat(text, cats):
    """Category whose normalized name best matches text (token overlap), or None."""
    t = set(norm(text).split())
    best, score = None, 0.0
    for c in cats:
        ct = set(norm(c).split()) - {'and', 'for', 'the', 'of'}
        if not ct:
            continue
        # crude plural tolerance
        tt = t | {w.rstrip('s') for w in t}
        ctt = {w.rstrip('s') for w in ct}
        sc = len(ctt & tt) / len(ctt)
        if sc > score:
            best, score = c, sc
    return best if score >= 0.5 else None


def attach(runs, by, tasks, cat):
    spread = S.reply_spread([{'task': r['task'], 'pairs': [(m, a) for _, m, a in r['pairs']]} for r in runs])
    vocab = {t: sorted({p for r in g for _, m, _ in r['pairs'] for p in P.asked_properties(m) if 2 < len(p) < 40}, key=len, reverse=True)
             for t, g in by.items()}
    stats = collections.Counter()
    for r in runs:
        cats = sorted({cat.get(p) for p in tasks[r['task']]['accepted']} - {None})
        r['heard_pairs'] = set()
        r['replies'] = []
        for step, msg, rep in r['pairs']:
            kind, props = S.reply_class(rep, spread, vocab[r['task']])
            r['replies'].append((step, msg, rep, kind, props))
            if kind != 'requirement':
                continue
            stats['requirement'] += 1
            c = None
            for m in OF.finditer(rep.lower()):
                c = item_cat(m.group(2), cats)
                if c:
                    break
            if c is None and len(cats) == 1:
                c = cats[0]
            if c is None:
                # fall back on the item the message asked about
                c = item_cat(msg, cats)
                stats['cat from message'] += 1 if c else 0
            if c is None:
                stats['no category'] += 1
                continue
            for p in props:
                r['heard_pairs'].add((c, p))
    held = {}
    for t, g in by.items():
        n = collections.Counter(x for r in g for x in r['heard_pairs'])
        held[t] = {x for x, k in n.items() if k >= 2}
    return held, stats


if __name__ == '__main__':
    import common as C
    D, runs, by, tasks = C.load(sys.argv[1])
    held, stats = attach(runs, by, tasks, D['cat'])
    print(dict(stats))
    for t in sorted(tasks):
        if tasks[t]['shape'] > 1:
            print(t, tasks[t]['family'][:6], sorted(held[t]))
