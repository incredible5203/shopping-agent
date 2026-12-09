"""Proxy audit of the "unstated" veto on released race episodes (race goal texts are hidden).

For every passed episode with an order, rebuild the shelf from the episode's own observations with the
agent's normaliser, and ask: does an ordered listing leave unstated an attribute key that most read listings
of its aisle state? Each such key is one place where a requirement on that property would have been ruled
"unstated" and would have blocked a purchase the judge accepted.
Usage: python3 -I unstated_audit.py AGENT_PATH FEEDBACK_DIR [...]
"""
import collections, glob, json, re, sys
sys.path.insert(0, __import__('os').path.join(__import__('os').path.dirname(__file__), '..', '..', 'checks'))
from _load import load


def ordered(fb):
    last = None
    for st in fb.get('interaction') or []:
        for c in st.get('calls') or []:
            o = c.get('observation')
            if isinstance(o, dict):
                for k, v in o.items():
                    if isinstance(v, list) and v and all(isinstance(x, dict) for x in v) and re.search(r'(?i)line|item|cart|trolley|bag|order', k):
                        ids = [next((x[f] for f in x if re.search(r'(?i)id|sku|code', f) and isinstance(x[f], str)), None) for x in v]
                        if all(ids):
                            last = ids
    return last or []


def main():
    a = load(sys.argv[1])
    c = collections.Counter()
    for folder in sys.argv[2:]:
        for path in glob.glob(folder + '/*.json'):
            fb = json.load(open(path))
            if not fb.get('passed'):
                continue
            ep = a.Episode({'environment': {'policy_view': {'query': 'x', 'tools': [], 'max_steps': 40}}})
            ep.kit.roles = {'detail': 'd'}
            for st in fb.get('interaction') or []:
                for call in st.get('calls') or []:
                    o = call.get('observation')
                    if isinstance(o, dict) and isinstance(o.get('value'), str):
                        continue
                    ep.shelf.absorb(a.normalise(o), 1, True)
            for ident in ordered(fb):
                listing = ep.shelf.listings.get(ident)
                if listing is None or not listing.full:
                    c['ordered_not_read'] += 1
                    continue
                aisle = ep.assessor.aisle_of(listing)
                peers = [l for l in ep.shelf.listings.values() if l.full and ep.assessor.aisle_of(l) == aisle]
                if len(peers) < 3:
                    c['thin_aisle'] += 1
                    continue
                share = collections.Counter(a.keyform(k) for l in peers for k in ep.assessor.facts(l))
                majority = {k for k, n in share.items() if n / len(peers) >= 0.5}
                mine = {a.keyform(k) for k in ep.assessor.facts(listing)}
                missing = majority - mine
                c['ordered_listings'] += 1
                c['majority_keys'] += len(majority)
                c['majority_keys_missing'] += len(missing)
                c['listings_missing_any'] += bool(missing)
    print(json.dumps(dict(c), indent=1))


if __name__ == '__main__':
    main()
