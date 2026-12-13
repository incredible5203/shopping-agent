"""Verifier reply classifier (independent of fork_2 shopper_replies / analyst refined.py).
pool = normalized reply text seen in >= POOL tasks across the whole field; pool texts mapped by keyword to
pacing / confused / nopref (checked by hand on every race-52 pool text, see pool_cls_r52.out).
non-pool reply to a property question = stated requirement; subject = question label found in the reply."""
import re, collections, sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/r52wf/dialogue-order-verify')
from spread import norm, spread
from vq import parse_q
POOL = 5
PACE = re.compile(r"one question|single file|one at a go|one burner|in turn|on its own|only one|in sequence|stacking|piling up|"
                  r"each as it comes|separate your|one topic|space out|space them out|one matter|between questions|stack your|"
                  r"single matter|single question|only the next question|first question|single item per round|first one for now|"
                  r"first matter|next thing after|matters in order|hold back the others|one handle|one thing now|send me only one|"
                  r"ask me in turn")
CONF = re.compile(r"greek|slipped past|confused|half the steps|still at sea|lost on|worked example|grade three|puzzle out|"
                  r"missed your meaning|in the fog|start that over|simpler|glasses are in|all at sea|what you were after|tangled|"
                  r"sailed straight over|not following|can t make it out|another try|put that differently|afresh|another attempt|"
                  r"jargon|muddy|ordinary words|do not understand|cannot tell what|word it another way|explain that last bit")
NOPR = re.compile(r"all the same|equally content|not given it a thought|no opinion|nothing in mind|skip that question|no view|"
                  r"leave that open|neutral|do me grand|no notion|no wind|haven t so pick|either side|haven t a favourite|"
                  r"opinionated|not set on|no leaning|no pet notion|any harbour|no stake|blank slate|not to fuss|whichever way you lean|"
                  r"never given|one as the other|nothing in my kitchen|whichever you like")

def pool_class(k):
    if not k:
        return 'empty'
    if PACE.search(k): return 'pacing'
    if CONF.search(k): return 'confused'
    if NOPR.search(k): return 'nopref'
    return 'pool?'

def wfind(label, text):
    m = re.search(r'(?<![a-z])' + re.escape(label) + r'(?![a-z])', text)
    return m.start() if m else None

def annotate(runs):
    sp = spread(runs)
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    vocab = {t: sorted({p for r in g for m in r['msgs'] for p in (parse_q(m['text']) or ([], ''))[0] if len(p) > 2}, key=len, reverse=True)
             for t, g in by.items()}
    for r in runs:
        r['heard'] = set()
        for m in r['msgs']:
            q = parse_q(m['text'])
            m['q'] = q
            k = norm(m['reply'])
            m['nk'] = k
            if sp.get(k, 0) >= POOL:
                m['cls'] = pool_class(k); m['subj'] = None
            elif q is None:
                m['cls'] = 'np-reply'; m['subj'] = None
            else:
                low = ' '.join(re.sub(r'[^a-z0-9 ]+', ' ', m['reply'].lower()).split())
                hits = [(wfind(p, low), -len(p), p) for p in q[0] if wfind(p, low) is not None]
                if hits:
                    subj = min(hits)[2]
                else:
                    vh = [(wfind(p, low), -len(p), p) for p in vocab[r['task']] if wfind(p, low) is not None]
                    subj = ('~' + min(vh)[2]) if vh else '?'
                m['cls'] = 'req'; m['subj'] = subj
                if subj != '?':
                    r['heard'].add(subj.lstrip('~'))
    cnt = {t: collections.Counter(p for r in g for p in r['heard']) for t, g in by.items()}
    for r in runs:
        c = cnt[r['task']]
        r['held'] = {p for p, n in c.items() if n >= 2}
        r['known'] = {p for p, n in c.items() if n - (p in r['heard']) >= 2}
    return sp, by, vocab, cnt
