"""Shared definitions for the Curlew2 / sasu_v8 / train race comparison (races 50, 51, 52).

Reads the caches written by load.py. Nothing downloaded is executed.

Definitions (used by every table):
- question: a message of the form "what/which <p1>, <p2> or <p3> would you like|should|do you ... [for the <item>]?";
  its properties are the listed names, in order (split on commas and "or"), as in race_process_probe.asked_properties.
- task vocabulary: every property any run in the field named in a question on the task.
- reply pools: a reply text (case and space folded) that appears in 5 or more tasks of the race is a pool reply (the
  shopper's fixed generic replies; spread is 1-3 tasks for stated requirements, 6+ for pool replies, nothing between).
  Pool replies are classed by exact membership: no preference, confused, pacing (regexes of shopper_replies.py plus a
  hand-checked override table below; every world's pool comes out 10 per class).
- requirement reply: a non-pool reply that names a vocabulary property or has the form "<property> of the <item>".
  Properties heard: those it names. Anything else is unclassed.
- held-back property of a task: heard by >= 2 runs in the field (every agent with released feedback in the race).
- item count of a task: the most common line count of passing placed orders; if none passed with an order, the most
  common line count of placed orders. one item = 1 line, several items = 2+ lines.
- accepted listings: listings in the final order of a passing placed run.
- passable task: some run in the field passed; passable by order: some run passed with a placed order.
"""
import collections
import gzip
import json
import random
import re
from math import comb

BASE = '/tmp/claude-0/s/135468745016/scratchpad/curlew2-races'
CURLEW = '06b0998b-85f8-7f0a-8000-20bc63d2e41d'
SASU = '06b18422-cab0-7988-8000-c61201e76116'
TRAIN = {'r50': '06b1a93e-1129-7e5d-8000-8f587de472cd', 'r51': '06b1c18e-4993-77b8-8000-9f3b3fb20d6a',
         'r52': '06b1d546-b2a6-7e6d-8000-5092ead76fef'}
TRAIN_VAL = {'r51': '5CAQA'}  # race 51: train's other validator run had a model-credit outage
RACES = ['r50', 'r51', 'r52']
SPREAD = 5

QRE = re.compile(r'(?:what|which) (.+?) (?:would you like|should|do you)', re.I)
ITEM = re.compile(r'(?:would you like|do you want|should|are you after|do you prefer)[^?]*? for (?:the |your |each |these |those )?(.+?)\?', re.I)
OF_THE = re.compile(r"\b([a-z][a-z0-9 /&'-]{1,40}?) of the [a-z]", re.I)
BADPROP = {'and', 'or', 'the', 'a', 'an', 'any', 'one'}
LEADSTOP = set("i i'm i'll i've i'd im afraid only look at put keep with on about regarding when it comes to where goes my rule answer count consider set settled firm need want my the a an is for as in that this so and but nothing else will do won't not anything except sticking stick dead after mind made up".split())

PACING = re.compile(r"just the first|ask the first|the first of those|most pressing|apiece|leave the rest|one at a|in turn|"
                    r"one question|single (?:enquiry|query|question)|its own turn|slow the pace|pace it|one subject|first bit|"
                    r"after i've answered|wait for my answer|first on its own|one go|split that up|in turns|one query|"
                    r"one matter|single matter|single file|separately|space (?:them|out)|in sequence|one topic|first question|"
                    r"one thing|single item|separate your|hold the rest|stack|one burner|one-burner|between questions|"
                    r"arrives on its own|land together|before the second|take each as it comes|hold back the others|"
                    r"in order and i'll answer|ask me the next|first one for now|one handle", re.I)
CONFUSED = re.compile(r"did not land|fog|blew right by|repeat|everyday words|clear it up|clearer|come again|lost me|lost you|"
                      r"didn't follow|simpl|another way|more coffee|at sea|port from starboard|shorter words|greek|"
                      r"not following|can't follow|cannot tell what|do not understand|lost on|start that over|put that differently|"
                      r"send it afresh|slipped past|puzzle out|half the steps|honestly lost|make it out|tell me again|"
                      r"sailed straight over|my understanding|slipped through|baffled|fathom|gunwale|no idea what|confus|"
                      r"muddle|scrambled|struggling|try again|once more|that again|in one ear|double dutch|caught half|"
                      r"missed the sense|what did that mean|what do you mean|what did you mean|didn't register|lost my place|"
                      r"stuck on your|try that again|not sink in|spinning my wheels|stalled|bobblehead|jargon|whiteout|"
                      r"couldn't work out|kettle whistled|instant coffee|nan would|new to the shop|roundabout|worked example|"
                      r"grade three|meaning entirely|word it another|bring it round|start that over|tangled", re.I)
NOPREF = re.compile(r"could not tell you which|never given it|relaxed about it|any old thing|no particular|in your hands|"
                    r"never bothered|sits well with me|skip that|will do me|not something i care|take it or leave it|"
                    r"open season|won't be picky|happy with|no view|no leaning|nothing in mind|all the same|free hit|"
                    r"nothing i'd rule|what would you pick|which one would you back|content with|neither option bothers|"
                    r"go with anything|trusts the driver|no bother|haven't really thought|leave that open|zero opinion|"
                    r"don't mind|any of them|i'm open|not fussed|can't say i mind|neither here nor there|anything goes|"
                    r"pick freely|whichever|more opinions|not something i've|nowt|anything'll|no say|no opinion|"
                    r"nothing springs|not got a favourite|you choose|surprise me|not attached|as open as|cruising|"
                    r"not given (?:it|that) a|crossed my mind|choose freely|any colour|cat chooses|leave (?:it|that) open|"
                    r"either side|neutral|no stake|blank slate|wide open|not to fuss|go along|ask the cat|calling for any|"
                    r"no pet notion|haven't a favourite|moment's thought|as happy with one|no notion|no wind blowing|"
                    r"haven't, so pick|not set on anything|do me grand|i'd be content|no reason to start|hold no view|"
                    r"to taste|whatever turns up|nothing about it troubles|equally content|none on which", re.I)
OVERRIDE = {  # hand-checked pool texts that the regexes above would class wrongly or not at all
    "that topic leaves me neutral, much like the weather outside my office window.": 'no preference',
    "i'm open on that, since my mind simply has no stake in it.": 'no preference',
    "could you run that past me again, like you're explaining it to a year four?": 'confused',
    "is there an easier way to put that? it sounded like a maths exam to me.": 'confused',
    "is it a big thing? only i'd go with whatever's usual.": 'no preference',
    "easy does it; i can only answer the first, then you ask the next.": 'pacing',
    "slow down, would you? give me the first, and we'll do the rest after.": 'pacing',
    "let's not fill the van before we've loaded the first plank; ask me the first matter on its own.": 'pacing',
    "too many long words for a tuesday, so please try me again in plain speech.": 'confused',
    "honestly, i've never given that a thought, so choose as you see fit.": 'no preference',
}


def key(text):
    return re.sub(r'\s+', ' ', str(text or '').strip().lower())


def ordered_props(message):
    m = QRE.search(str(message or '').split('?')[0])
    if not m:
        return []
    out = []
    for p in re.split(r',| or ', m.group(1).lower()):
        p = p.strip()
        p = re.sub(r'^(?:and|or) ', '', p).strip()
        if p and p not in out and p not in BADPROP and 1 < len(p) < 40:
            out.append(p)
    return out


def item_of(message):
    m = ITEM.search(str(message or ''))
    return m.group(1).strip().lower() if m else None


def pool_class(text):
    k = key(text)
    if k in OVERRIDE:
        return OVERRIDE[k]
    if PACING.search(k):
        return 'pacing'
    if CONFUSED.search(k):
        return 'confused'
    if NOPREF.search(k):
        return 'no preference'
    return 'generic other'


def named(text, vocabulary):
    low, out, taken = str(text).lower(), set(), []
    for prop in vocabulary:  # longest first
        if re.search(r'\b' + re.escape(prop) + r'\b', low) and not any(prop in q for q in taken):
            out.add(prop)
            taken.append(prop)
    return out


def load(race, with_nofb=False):
    runs = [json.loads(l) for l in gzip.open(f'{BASE}/cache/{race}.jsonl.gz', 'rt')]
    return runs if with_nofb else [r for r in runs if not r.get('nofb')]


def who(race, r):
    """'C', 'S', 'T' or None for a run."""
    if r['ver'] == CURLEW:
        return 'C'
    if r['ver'] == SASU:
        return 'S'
    if r['ver'] == TRAIN[race]:
        if race in TRAIN_VAL and not r['val'].startswith(TRAIN_VAL[race]):
            return None
        return 'T'
    return None


def mode(counter):
    return max(sorted(counter), key=lambda k: counter[k]) if counter else None


def prep(race):
    """Field runs with derived fields, and per-task facts."""
    runs = load(race)
    by_task = collections.defaultdict(list)
    for r in runs:
        r['who'] = who(race, r)
        by_task[r['task']].append(r)
        r['msgs'] = [e for e in r['ev'] if e['role'] == 'msg']
        for e in r['msgs']:
            e['props'] = ordered_props(e['text'])
            e['item'] = item_of(e['text'])
    spread = collections.defaultdict(set)
    for r in runs:
        for e in r['msgs']:
            if e['reply']:
                spread[key(e['reply'])].add(r['task'])
    pool = {k: pool_class(k) for k, v in spread.items() if len(v) >= SPREAD}
    vocab = {t: sorted({p for r in g for e in r['msgs'] for p in e['props']}, key=len, reverse=True) for t, g in by_task.items()}
    for r in runs:
        r['heard'] = set()
        for e in r['msgs']:
            e['rclass'], e['rprops'] = classify(e['reply'], pool, vocab[r['task']])
            if e['rclass'] == 'requirement':
                r['heard'] |= e['rprops']
    task = {}
    for t, g in by_task.items():
        cnt = collections.Counter(p for r in g for p in r['heard'])
        held = {p for p, n in cnt.items() if n >= 2}
        passed_orders = [r for r in g if r['passed'] and r['term'] == 'placed_order']
        lines = collections.Counter(len(r['order']) for r in passed_orders if r['order'])
        if not lines:
            lines = collections.Counter(len(r['order']) for r in g if r['term'] == 'placed_order' and r['order'])
        n_items = mode(lines)
        accepted = set()
        for r in passed_orders:
            accepted |= {i for i, q in r['order']}
        task[t] = {'held': held, 'items': n_items, 'shape': ('several' if n_items and n_items > 1 else 'one' if n_items else 'unknown'),
                   'accepted': accepted, 'passable': any(r['passed'] for r in g), 'passable_order': bool(passed_orders),
                   'passed_orders': {json.dumps(sorted(i for i, q in r['order'])) for r in passed_orders},
                   'world': g[0]['world'], 'field_runs': len(g)}
    worlds_pacing = {r['world'] for r in runs for e in r['msgs'] if e['rclass'] == 'pacing'}
    return runs, by_task, task, pool, worlds_pacing


def classify(reply, pool, vocabulary):
    if reply is None or not str(reply).strip():
        return 'none', set()
    k = key(reply)
    if k in pool:
        return pool[k], set()
    hit = OF_THE.search(str(reply))
    if hit:
        inside = named(hit.group(1), vocabulary)
        if inside:
            return 'requirement', {max(inside, key=len)}
        props = named(reply, vocabulary)
        if props:
            return 'requirement', props
        words = hit.group(1).lower().split()
        tail = []
        for w in reversed(words):
            if w in LEADSTOP or len(tail) == 3:
                break
            tail.insert(0, w)
        return 'requirement', {' '.join(tail) if tail else words[-1]}
    props = named(reply, vocabulary)
    if props:
        return 'requirement', props
    return 'unclassed', set()


# ----------------------------------------------------------------------------- task-paired statistics

def sign_test(wins, losses):
    n = wins + losses
    if n == 0:
        return 1.0
    k = min(wins, losses)
    p = sum(comb(n, i) for i in range(0, k + 1)) / 2 ** n * 2
    return min(1.0, p)


def paired(a, b, reps=10000, seed=7):
    """a, b: {task: value}. Returns dict with n, means, diff, 95% task-bootstrap CI, wins/losses/ties, sign-test p."""
    tasks = sorted(set(a) & set(b))
    if not tasks:
        return None
    d = [a[t] - b[t] for t in tasks]
    n = len(d)
    mean = sum(d) / n
    rng = random.Random(seed)
    boots = []
    for _ in range(reps):
        s = 0.0
        for _ in range(n):
            s += d[rng.randrange(n)]
        boots.append(s / n)
    boots.sort()
    lo, hi = boots[int(0.025 * reps)], boots[int(0.975 * reps) - 1]
    wins = sum(x > 1e-12 for x in d)
    losses = sum(x < -1e-12 for x in d)
    return {'n': n, 'a': sum(a[t] for t in tasks) / n, 'b': sum(b[t] for t in tasks) / n, 'diff': mean, 'lo': lo, 'hi': hi,
            'wins': wins, 'losses': losses, 'ties': n - wins - losses, 'p': sign_test(wins, losses)}


def fmt(res, pct=False, digits=2):
    if res is None:
        return 'n/a'
    if pct:
        return (f"{res['a']:6.1%} vs {res['b']:6.1%}  diff {res['diff'] * 100:+5.1f} pp [{res['lo'] * 100:+.1f}, {res['hi'] * 100:+.1f}]"
                f"  tasks +{res['wins']}/-{res['losses']}/={res['ties']} p={res['p']:.3f} (n={res['n']})")
    f = f'{{:.{digits}f}}'
    return (f"{f.format(res['a'])} vs {f.format(res['b'])}  diff {res['diff']:+.{digits}f} [{res['lo']:+.{digits}f}, {res['hi']:+.{digits}f}]"
            f"  tasks +{res['wins']}/-{res['losses']}/={res['ties']} p={res['p']:.3f} (n={res['n']})")


def per_task(runs, fn, cond=None):
    """{task: mean of fn(run)} over runs (fn may return None to skip)."""
    acc = collections.defaultdict(list)
    for r in runs:
        if cond and not cond(r):
            continue
        v = fn(r)
        if v is not None:
            acc[r['task']].append(v)
    return {t: sum(v) / len(v) for t, v in acc.items() if v}
