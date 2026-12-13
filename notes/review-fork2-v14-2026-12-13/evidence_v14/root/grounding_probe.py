"""v14's heard-need grounding (Interview.grounded_needs -> _need_grounded) applied to the repo's recorded HEAR readings
of real race replies (race_hear_probe.jsonl, race_hear_plain_probe.jsonl). The question text is not in those rows, so
the question is taken as empty: this is a lower bound on what grounding keeps (a question can only add grounding)."""
import importlib.util, json, sys, collections
sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/checks')
import finish as F
A, _client = F.load(sys.argv[1])
for path in sys.argv[2:]:
    c = collections.Counter(); drops = []
    for line in open(path):
        r = json.loads(line)
        for need in r.get('needs') or []:
            prop, colon, value = need.partition(':')
            names = A._plain_words(prop)
            if not (colon and names):
                c['kept (no property)'] += 1; continue
            ok = A._need_grounded(names, A._bare_value(value), '', r['answer'])
            c[(r['race'], 'kept' if ok else 'dropped')] += 1
            if not ok: drops.append((r['race'], need[:70], r['answer'][:140]))
    print('==', path.split('/')[-1]); [print('  ', k, v) for k, v in sorted(c.items(), key=str)]
    for d in drops[:12]: print('   DROP', d)
