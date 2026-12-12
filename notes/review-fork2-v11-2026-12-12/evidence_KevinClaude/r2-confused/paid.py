"""(1c) Confused replies in fork_2 paid runs: scan eval/*/events/*.json 'ask' events (q, a).
Rule: exact race confused templates (either race) + broad confusion regex (superset) for audit; also fixed-string clustering."""
import sys, os, json, glob, re, collections
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-confused')
import classify as K
ROOT = '/work/_tensor/oro/private/oro/forks/fork_2/eval'
BROAD = re.compile(r"\bagain\b|simpl|plain(er)? (words|language|version|english)|lost (me|you|my)|i'm lost|greek|(not|n't) follow|didn't catch|caught half|confus|puzzl|tangl|one ear|break (it|that) down|another way|what was that|struggl|rephrase|everyday|come again|pardon|scrambl|maths exam|didn't register|at sea|double dutch|long words|squint|translator|too clever|jumble|whizzed|bearings|repeat|untangle|clearer|what do you mean|what did you mean|don't understand|not sure what you", re.I)
CONF_ALL = K.CONFUSED[50] | K.CONFUSED[49]
asks = 0; exact = 0; broad = collections.Counter(); per_run = collections.Counter(); reps = collections.Counter(); files = 0
keys = collections.Counter()
for run in sorted(os.listdir(ROOT)):
    for f in glob.glob(os.path.join(ROOT, run, 'events', '*.json')):
        files += 1
        try: ev = json.load(open(f))
        except Exception as ex: keys['bad_json'] += 1; continue
        for e in ev if isinstance(ev, list) else []:
            if not isinstance(e, dict) or e.get('kind') != 'ask': continue
            keys[tuple(sorted(e.keys()))] += 1
            a = e.get('a')
            if not isinstance(a, str): continue
            asks += 1; per_run[run] += 1; reps[a] += 1
            if a in CONF_ALL: exact += 1
            if BROAD.search(a): broad[a] += 1
print('event files', files, 'ask events with reply text', asks, 'runs with asks', len(per_run))
print('ask event key sets', keys.most_common(5))
print('exact race confused-template matches:', exact)
print('broad confusion-regex hits:', sum(broad.values()), 'distinct', len(broad))
for a, n in broad.most_common(40): print('   ', n, '|', a[:200])
print('distinct replies', len(reps), 'top fixed replies:')
for a, n in reps.most_common(40): print('   ', n, '|', a[:160])
