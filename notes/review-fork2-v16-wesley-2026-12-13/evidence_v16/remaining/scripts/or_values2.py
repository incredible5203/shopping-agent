"""Races 50-52: requirement replies (cls2) with ' or ' after removing the shopper templates that use 'or' as a
connective, not as a value list: 'or I ...' (or else), 'below or above', and cross-reference requirements
('whatever the listing/page ...'). Prints every remaining reply for manual reading. Usage: python3 -I -B or_values2.py ANN_PKL ..."""
import pickle, sys, re, collections
TEMPL = [r"\bor (?:i|i'd|i'll|i'm|else|we|my)\b", r'\bbelow or above\b', r'\babove or below\b', r'whatever (?:the|is on the) (?:listing|page)', r'the very same as what the listing', r'compatible with whatever']
for path in sys.argv[1:]:
    d = pickle.load(open(path, 'rb'))
    req = {}; left = {}
    for r in d:
        for m in r['msgs']:
            if m.get('cls2') != 'requirement':
                continue
            key = (r['task'], m['reply']); req[key] = m
            low = m['reply'].lower()
            if not re.search(r'\bor\b', low):
                continue
            stripped = low
            for t in TEMPL:
                stripped = re.sub(t, ' ', stripped)
            if re.search(r'\bor\b', stripped) and not re.search(r'whatever (?:the|is on the) (?:listing|page)|very same as what the listing|compatible with whatever', low):
                left[key] = m
    tasks = {t for t, _ in left}
    print('==', path.split('/')[-1], '| unique requirement replies', len(req), '| with a value-list or after removing templates', len(left), 'in', len(tasks), 'tasks')
    for (t, reply), m in sorted(left.items()):
        print(f'   {t} | {reply[:220]}')
