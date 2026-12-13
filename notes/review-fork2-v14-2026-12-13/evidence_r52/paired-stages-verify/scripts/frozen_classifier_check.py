"""P7 check: run the frozen shopper_replies.generic_class (analyst's unchanged copy, imported read-only from their
scratch 'frozen' dir) on the race-52 pool replies and on cross-reference requirement replies; weight by field counts."""
import sys, json, pickle, collections, importlib.util, os
sys.dont_write_bytecode = True
FROZEN = '/tmp/claude-1001/s/316611170844/scratchpad/r52wf/paired/frozen/shopper_replies.py'
spec = importlib.util.spec_from_file_location('sr_frozen', FROZEN); S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)
M, attrs, klist = pickle.load(open('out/r52_model.pkl', 'rb'))
pool = json.load(open('out/pool_labels.json'))
sys.path.insert(0, os.path.join(os.getcwd(), 'scripts')); import model as MD
pool.update(MD.OVERRIDE)
cnt = collections.Counter(x['reply'] for m in M for x in m['msgs'])
tab = collections.Counter()
for rep, lab in pool.items():
    g = S.generic_class(rep) or 'generic other'
    tab[(lab, g)] += cnt[rep]
print('pool replies: my label -> frozen generic_class, weighted by field occurrences')
for k in sorted(tab): print('  ', k, tab[k])
print('pacing replies classed other by frozen:', sum(v for (l, g), v in tab.items() if l == 'pacing' and g != 'pacing'), 'of', sum(v for (l, g), v in tab.items() if l == 'pacing'))
# requirement replies (non-pool) under frozen reply_class with a vocabulary of the question's props
tab2 = collections.Counter(); ex = collections.defaultdict(list)
for m in M:
    for x in m['msgs']:
        if x['cls'] != 'requirement': continue
        vocab = sorted(set(x['asked'] or []) | {x['prop']}, key=len, reverse=True)
        k, props = S.reply_class(x['reply'], {}, vocab)
        xref = 'xref' if 'whatever' in x['reply'] else 'plain'
        tab2[(xref, k)] += 1
        if k != 'requirement' and len(ex[(xref, k)]) < 3: ex[(xref, k)].append(x['reply'][:140])
print('requirement replies (my class) -> frozen reply_class (spread ignored)')
for k in sorted(tab2): print('  ', k, tab2[k])
for k, v in ex.items():
    for e in v: print('     ex', k, e)
