"""Shared helpers: reply classes and held-back properties per task, with the fork_2 analysis tools' definitions."""
import collections, pickle, re, sys
from pathlib import Path
TOOLS = Path('/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
sys.path.insert(0, str(TOOLS))
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/qualifying-replica')
import race_process_probe as P  # noqa: E402
import shopper_replies as S  # noqa: E402

DATA = Path('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/v13plan-review/data')
QUESTION = re.compile(r"(?:what|which) (.+?) (?:would you like|do you want|should|are you after|do you prefer)"
                      r"(?: (?:for|on|with) (?:the |your |each |these |those )?(.+?))?\?", re.I)
LEAD = re.compile(r"(?:for|regarding|about|on) (?:the |your |each )?([^,?]{2,60}),", re.I)
CATEGORY = re.compile(r"\b([a-z][a-z0-9 /&'-]{1,40}?) of the ([a-z][a-z0-9 /&',-]{1,60}?)(?=[.,;!?]| (?:is|are|stays|wants|"
                      r"comes|gets|simply|should|must|falls|has|to|as|when|matching|locked|pinned|landing|coming|sorted|"
                      r"goes|department|concerned|down|set|in|at|and nothing|i |that|which|because|so|like|or)\b|$)", re.I)
STOP = {'the', 'a', 'an', 'and', 'or', 'of', 'for', 'your', 'my', 's', 'set', 'sets', 'pair', 'pairs', 'item', 'items',
        'one', 'each', 'these', 'those', 'new', 'some'}


def words(text):
    out = set()
    for w in re.findall(r'[a-z]+', str(text or '').lower()):
        if w in STOP or len(w) < 3:
            continue
        out.add(w[:-1] if w.endswith('s') and len(w) > 4 else w)
    return out


def item_words(message):
    """Content words of the item a question names ('... for the <item>?' or a leading 'For the <item>, ...')."""
    out = set()
    for hit in QUESTION.finditer(message):
        out |= words(hit.group(2) or '')
    if not out:
        lead = LEAD.match(message.strip())
        if lead:
            out = words(lead.group(1))
    return out


def prepare(race):
    runs = pickle.load(open(DATA / f'race{race}.pkl', 'rb'))
    spread = S.reply_spread(runs)
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    vocab = {t: sorted({p for r in g for m, _ in r['pairs'] for p in P.asked_properties(m) if 2 < len(p) < 40}, key=len, reverse=True)
             for t, g in by.items()}
    size = {}
    for t, g in by.items():
        sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
        size[t] = 'several' if sizes and sizes.most_common(1)[0][0] > 1 else 'one'
    for r in runs:
        r['classes'] = []
        r['heard'] = set()
        r['cats'] = set()
        for _, reply in r['pairs']:
            kind, props = S.reply_class(reply, spread, vocab[r['task']])
            r['classes'].append((kind, props))
            if kind == 'requirement':
                r['heard'] |= props
                for hit in CATEGORY.finditer(reply):
                    inside = S.named(hit.group(1), vocab[r['task']])
                    for prop in inside or props:
                        r['cats'].add((prop, hit.group(2).strip().lower()))
    held = {t: {p for p, n in collections.Counter(p for r in g for p in r['heard']).items() if n >= 2} for t, g in by.items()}
    return runs, by, vocab, size, held, spread
