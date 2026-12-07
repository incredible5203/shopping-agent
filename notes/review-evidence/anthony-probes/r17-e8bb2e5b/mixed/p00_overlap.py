"""Overlap scan of the held-out corpus against the team's tests/, notes/ (incl. the 30 public goals) and
winners/research. One grep -F pass over all files with every held-out sentence and every 5-word window.
Usage: p00_overlap.py <label>   (writes nothing; prints the scan; save as overlap_<label>.txt)"""
import os, re, sys, subprocess, json, hashlib, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import corpus as C
ROOT = '/work/_tensor/oro/private/oro'
label = sys.argv[1] if len(sys.argv) > 1 else 'scan'
sents = []
def add(kind, t): sents.append((kind, t))
for t, _ in C.HO_STEPS: add('steps', t.format(s=25))
for t, _ in C.HO_MSGS: add('messages', t)
for t in C.HO_NOFIT: add('no_fit', t)
for t in C.HO_STOCK: add('stock', t)
for t in C.HO_OBJECTIVE: add('objective', t)
for t in C.HO_BUDGET_CENTS: add('budget', t.format(cents=1450))
for t in C.FILLER: add('filler', t)
for k, f in C.MONEY_FORMS.items(): add('money:' + k, f['text'] % {'dollars': '14.50', 'commas': '1,450', 'dollars_int': '9', 'int': '300'}[f['fmt']])
for t in C.INDIFF_FRESH: add('reply:indiff', t)
for t in C.NEED_FRESH: add('reply:need', t.format(value='black'))
for t in getattr(C, 'NEED_FRESH_NE', []): add('reply:need_ne', t.format(value='pink'))
if hasattr(C, 'UNCLEAR_REPLY'): add('reply:unclear', C.UNCLEAR_REPLY)
add('reply:confirm', C.CONFIRM_FRESH); add('reply:money', C.MONEY_FRESH.format(b=1450))
for g in C.GOALS:
    add('item:' + g['gid'], g['ho_item'][0])
    if 'ho_excl' in g: add('excl:' + g['gid'], g['ho_excl'][0])
for sk, s in C.TOOL_SURFACES.items():
    for role in ('search', 'detail', 'message', 'cart', 'add', 'order', 'decline'):
        add('tooldesc:%s:%s' % (sk, role), s[role][1])
tool_names = sorted({s[r][0] for s in C.TOOL_SURFACES.values() for r in ('search', 'detail', 'message', 'cart', 'add', 'order', 'decline')})
keys = sorted({k for s in C.TOOL_SURFACES.values() for k in list(s['rec'].values()) + list(s['search'][3].values())} | {'page_key', 'next_key', 'total_hits', 'item_ref', 'words'})

norm = lambda t: re.sub(r'\s+', ' ', t.casefold().strip().rstrip('.!?'))
pats = {}
for kind, t in sents:
    n = norm(t)
    pats.setdefault(n, set()).add('SENT ' + kind)
    w = re.findall(r"[a-z0-9$',]+", n)
    for i in range(len(w) - 4):
        pats.setdefault(' '.join(w[i:i + 5]), set()).add('5GRAM ' + kind)
for name in tool_names:
    pats.setdefault(name, set()).add('TOOLNAME')
pf = __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), '.pats_%s.txt' % label)
open(pf, 'w').write('\n'.join(sorted(pats)) + '\n')
corpus_sha = hashlib.sha256(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'corpus.py'), 'rb').read()).hexdigest()[:12]
print('# overlap scan "%s" at %s; corpus.py sha256=%s; %d held-out sentences, %d patterns (sentences + 5-word windows + tool names)' % (
    label, datetime.datetime.now().isoformat(timespec='seconds'), corpus_sha, len(sents), len(pats)))
print('# scanned: %s/tests, %s/notes (includes the 30 public goals in problems.json), %s/winners/research' % (ROOT, ROOT, ROOT))
hits = {}
for sub in ('tests', 'notes', 'winners/research'):
    # -o prints each matched pattern (case-insensitive); whitespace in files is not normalised (conservative for multi-line)
    p = subprocess.run(['grep', '-rFoiaI', '-f', pf, os.path.join(ROOT, sub)], capture_output=True, text=True, errors='replace')
    for line in p.stdout.splitlines():
        fn, _, m = line.partition(':')
        # grep -o with -r prints "file:match"; file names have no colon here
        hits.setdefault(m.casefold(), set()).add(os.path.relpath(fn, ROOT))
print('\n## matches (pattern -> origin kinds -> files)')
n_sent = 0
for m in sorted(hits):
    kinds = pats.get(m, {'?'})
    if any(k.startswith('SENT') for k in kinds): n_sent += 1
    fs = sorted(hits[m])
    print('%r <- %s\n    %d files: %s' % (m, sorted(kinds), len(fs), fs[:6]))
print('\n## totals: %d patterns matched (%d whole held-out sentences); tool names matched: %s' % (len(hits), n_sent, sorted(m for m in hits if m in tool_names)))
print('## record/search keys used by the re-randomised surfaces (informational, not grepped as they are common words):', keys)
