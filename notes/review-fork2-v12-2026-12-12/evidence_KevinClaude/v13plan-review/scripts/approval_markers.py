"""Do race observations ever mention approval/confirmation duties (e.g., a refusal note on checkout)?
Counts observation texts of order/checkout/purchase calls that mention approval-like words, per race, and the runs'
outcomes; also shopper replies that mention approval/confirmation."""
import collections, glob, gzip, json, re
RAW = {49: '/work/_tensor/oro/harvest/race49-2026-12-10/raw', 50: '/work/_tensor/oro/harvest/race50-2026-12-11/raw',
       51: '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}
ORDER = re.compile(r'order|checkout|check_out|purchase|buy|place|submit|finali', re.I)
WORDS = re.compile(r'approv|confirm with|check with me|ask me (?:first|before)|before (?:you )?(?:order|buy|purchas)|sign[- ]off|my (?:ok|okay|go-ahead)|go-ahead', re.I)
for race, raw in RAW.items():
    obs_hits = collections.Counter()
    reply_hits = collections.Counter()
    ex = []
    for f in sorted(glob.glob(raw + '/feedback/*/*.json.gz')):
        b = json.load(gzip.open(f))['body']
        for s in b.get('interaction') or []:
            for c in s.get('calls') or []:
                if ORDER.search(str(c.get('tool_name'))):
                    t = json.dumps(c.get('observation'))
                    if WORDS.search(t) and len(t) < 3000:
                        obs_hits[b.get('passed')] += 1
                        if len(ex) < 4:
                            ex.append(t[:300])
            if s.get('shopper_message') and WORDS.search(str(s['shopper_message'])):
                reply_hits[b.get('passed')] += 1
    print(f'race {race}: order-call observations with approval words {dict(obs_hits)}; shopper replies with approval words {dict(reply_hits)}')
    for e in ex:
        print('    ', e)
