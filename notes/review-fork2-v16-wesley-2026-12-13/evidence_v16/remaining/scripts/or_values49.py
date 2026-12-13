"""Race 49 (no cached classifier): every unique shopper reply that reads as a requirement by a crude keyword test,
with ' or ' left after removing the connective templates. Prints the remaining replies for manual reading.
Usage: python3 -I -B or_values49.py RAW"""
import json, gzip, glob, sys, re, collections
raw = sys.argv[1]
REQ = re.compile(r"\b(?:only|firm|must|has to|have to|set on|fixed|sticking|insist|stays?|locked|holding out|nothing else|need)\b", re.I)
TEMPL = [r"\bor (?:i|i'd|i'll|i'm|else|we|my)\b", r'\bbelow or above\b', r'\babove or below\b']
XREF = re.compile(r'(?:listing|page) (?:for|of|from)|defers to|points to|whatever', re.I)
seen = set(); req = 0; left = []
for f in glob.glob(raw + '/feedback/*/*.json.gz'):
    try:
        b = json.load(gzip.open(f)).get('body') or {}
    except Exception:
        continue
    for st in b.get('interaction') or []:
        msg = st.get('shopper_message')
        if not msg:
            continue
        key = (b.get('task_id'), str(msg))
        if key in seen:
            continue
        seen.add(key)
        if not REQ.search(str(msg)):
            continue
        req += 1
        low = str(msg).lower()
        for t in TEMPL:
            low = re.sub(t, ' ', low)
        if re.search(r'\bor\b', low) and not XREF.search(low):
            left.append(key)
print('race 49: unique replies', len(seen), '| requirement-like', req, '| with a value-list or (templates and cross-references removed)', len(left), 'in', len({t for t, _ in left}), 'tasks')
for t, m in sorted(left)[:60]:
    print('  ', t, '|', m[:200])
