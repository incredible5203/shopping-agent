"""Refined reply classes for race 52 (also usable for other races): pool texts (spread >= POOL tasks) are mapped to
pacing / confused / no preference by phrase rules checked by hand on every race-52 pool text (pool_map52.out);
texts in fewer tasks are stated requirements; the property they name is taken from the task vocabulary, else from
'<prop> of the' / 'with <prop>' / '<prop> stays pinned' forms."""
import re, sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import shopper_replies as S  # noqa
POOL = 9
PACE = re.compile(r"one question|single (?:question|matter|item|file)|one matter|one topic|one thing|only the next|first question|"
                  r"first one for now|first matter|in turn|in sequence|space (?:out|them)|separate your|stack|one at a|"
                  r"between questions|on its own|each as it comes|hold back the others|piling up|one burner|one-burner|"
                  r"send (?:the matters|me only one)|three questions|after i've answered|after i have answered|slow down|just the one|"
                  r"in order and i'll answer|one handle|then the next|before the next|each of your questions", re.I)
CONF = re.compile(r"confus|again|another (?:way|try|attempt)|afresh|differently|simpl|plain|ordinary words|jargon|lost|"
                  r"at sea|greek|worked example|missed your meaning|can't tell|cannot tell|can't make it out|not following|"
                  r"puzzle|recipe with half|repeating that|slipped past|start that over|over me|do not understand|fog|tangled", re.I)
NOPR = re.compile(r"no (?:view|opinion|leaning|notion|stake|pet notion|favourite|wind)|haven.t a favourite|all the same|pick (?:freely|whatever)|"
                  r"content|never given|not set on|either side|happy with any|any of them|whichever|in your hands|"
                  r"choose (?:freely|what|as)|blank slate|not to fuss|opinionated|neutral|not given it a thought|skip that|"
                  r"leave that|nothing in mind|nothing in my kitchen|nothing about it|happy with one as the other|do me grand|"
                  r"whatever (?:suits|you fancy|turns up|sits)|wide open|use your own", re.I)

def pool_class(text):
    if PACE.search(text):
        return 'pacing'
    if NOPR.search(text):
        return 'no preference'
    if CONF.search(text):
        return 'confused'
    old = S.generic_class(text)
    if old:
        return old
    return 'pool other'

STATE_PROP = [re.compile(p, re.I) for p in (r"\b([a-z][a-z ]{1,30}?) of the [a-z]", r"\bwith ([a-z][a-z ]{1,30}?) i'll",
              r"\b([a-z][a-z ]{1,30}?) stays pinned", r"rule about ([a-z][a-z ]{1,30}?) has", r"only (?:show me|consider) (?:things whose )?([a-z][a-z ]{1,30}?) (?:that|lands|comes)")]

def refined(text, spread, vocab):
    text = str(text or '')
    if not text.strip():
        return 'none', set()
    if spread.get(S.key(text), 0) >= POOL:
        return pool_class(text), set()
    props = S.named(text, vocab)
    hit = S.OF_THE.search(text)
    if hit:
        inside = S.named(hit.group(1), vocab)
        if inside:
            return 'requirement', {max(inside, key=len)}
    if props:
        # first-mentioned property in text order
        low = text.lower()
        best = min(props, key=lambda p: (low.find(p), -len(p)))
        return 'requirement', {best}
    for rx in STATE_PROP:
        m = rx.search(text)
        if m:
            return 'requirement', {' '.join(m.group(1).lower().split()[-2:])}
    return 'requirement', {'?'}
