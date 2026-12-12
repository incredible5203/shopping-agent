# Independent re-derivation of LI-3's lane[0] comparison (train vs sasu_v8, races 50/51), with own parsing:
# - questions: own regex over the agent's message text; props split on commas/or/and
# - reply class: generic if the normalised reply text occurs in >= 5 tasks of the race; requirement = non-generic reply
#   that names a property (word-boundary match) from the task's question vocabulary
# - point: (item words, property) heard in >= K runs (variants: any agent; other agents only)
# - item: the item phrase of the question; a run's item = distinct content-word set; matched to points by shared word
# - task shape: several-item if the commonest placed order has > 1 line (else one-item); tasks with no placed order: by
#   whether questions name >1 distinct item phrase across the field
import pickle, re, sys, collections, math
CACHE = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/lane-inputs/cache'
Q = re.compile(r"\b(?:what|which)\s+(.+?)\s+(?:would you like|would you prefer|do you want|do you need|do you prefer|should (?:it|they|the \w+) (?:be|have)|are you (?:after|looking for))"
               r"(?:\s+(?:for|on|with|in)\s+(?:the |your |each |these |those |a |an )?([^?.,;]+?))?\s*(?:[?.,;]|$)", re.I)
STOPW = {'the','a','an','and','or','of','for','your','my','set','sets','pair','pairs','item','items','one','each','these','those',
         'new','some','women','woman','men','man','kids','kid','girls','boys','unisex','adult','baby','size','other','product','products'}
def norm(s): return ' '.join(re.sub(r'[^a-z0-9 ]+', ' ', s.lower()).split())
def iwords(s):
    out = set()
    for w in re.findall(r'[a-z]+', (s or '').lower()):
        if len(w) < 3 or w in STOPW: continue
        if w.endswith('ies') and len(w) > 5: w = w[:-3] + 'y'
        elif w.endswith('s') and not w.endswith('ss') and len(w) > 4: w = w[:-1]
        out.add(w)
    return frozenset(out)
def questions(msg):
    out = []
    for m in Q.finditer(msg or ''):
        props = [norm(p) for p in re.split(r',\s*(?:or\s+|and\s+)?|\s+or\s+|\s+and\s+', m.group(1))]
        props = [p for p in props if p and len(p) < 40]
        if props: out.append((props, iwords(m.group(2) or '')))
    return out
def sign_p(a, b):
    n = a + b
    if n == 0: return 1.0
    k = min(a, b); return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)
