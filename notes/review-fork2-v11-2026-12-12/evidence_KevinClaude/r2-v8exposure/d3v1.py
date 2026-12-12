"""(c) D3 silent_hold / V1 binding trigger proxy on placed race orders (records the agent itself read).
A heard need = (property, value, shopper item) from a shopper reply of the form '<property> of the <item> ... <value>'.
D3 trigger (agent_v8.py silent_on 13056-13064, silent_hold 13066-13091): buy call with >= tail+value_room (12) steps
left, and a cart line whose record has no key named for the property and does not contain the value.
V1 proxy (bound_key 11407): the line's record has no key named exactly for the property but a key sharing a word."""
import sys, re, pickle, collections
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-v8exposure')
import dlg
D = '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-v8exposure/'
NEED = re.compile(r"([a-z][\w /&'-]*?) of (?:the|my) ([\w ,&/'-]+?)(?= (?:must|comes?|coming|set|has|gets|simply|sorted|matching|department|is|are|to|in|fails|arriving|landing|lands?|except|than|regarding|where|when|showing|shows?|stays|stay|being|needs?|should|will|has|matches)\b|[,.;?:!]|$)(.*)", re.I)
LEAD = re.compile(r"^\s*(?:simply |really |just |still )?(?:has to |must |needs? to |should |will )?(?:comes? (?:in |out |down )?(?:as|to|at|matching)|coming (?:in )?(?:as|to|at)|land(?:s|ing)? (?:on|as)|set (?:to|as|at)|sorted out as|gets|arriving as|showing up as|shows? up as|to be|be|is|are|as|at|on|matching|come (?:in|out) (?:as|matching)|given as|fails to come in as|stays)\s+", re.I)
AFTER = re.compile(r"(?:i'm after|it's|i want|only accept|accept|after|but|anything but|sticking (?:to|with)|stick (?:to|with)|keep(?:ing)? (?:it )?(?:to|at)|looking at|firm on|set on) ([\w .+/-]{1,30}?)(?= and nothing| nothing| when| where| in terms| for| as far|[,.;!?]| or | so |$)", re.I)
STOP = set("i i'd i'm need on regarding sure make can you promise that the my rule is firm but so and when it comes to in terms with having where anything fails sorted out as be sticking will i'll standing set get gets just we're clear only looking at agree about do not shifted for as far concerned nowt else won't settle made up mind".split())
def needs_of(reply):
    out = []
    for m in NEED.finditer(reply):
        pre = [w for w in m.group(1).lower().split() if w not in STOP]
        if not pre: continue
        prop = ' '.join(pre[-2:])
        rest = LEAD.sub('', m.group(3).strip(), count=1)
        val = re.split(r"[,.;?!]| like | or | and | for me| please| that's| i'm| rather| only\b| full stop| no two", rest)[0].strip()
        val = ' '.join(val.split()[:4]).lower()
        if not val or re.match(r"^(?:is|firm|concerned|final)\b", val):
            b = AFTER.search(reply)
            val = b.group(1).strip().lower() if b else ''
        out.append((prop, val, m.group(2).strip().lower()))
    return out
def stem(w): return re.sub(r'(?<=[a-z]{3})(?:es|s)$', '', w)
def words(t): return {stem(w) for w in re.findall(r'[a-z0-9]+', t.lower()) if len(w) > 1}
def keyed(pairs, prop):
    pw = words(prop); exact = near = False
    for k in pairs:
        kw = words(k.replace('_', ' ').replace('-', ' '))
        if kw == pw or (pw and pw <= kw and len(kw - pw) <= 1): exact = True
        elif pw & kw - {'type', 'size'}: near = True
    return exact, near
def run(name, opath, cpath, agents):
    obs = pickle.load(open(opath, 'rb'))
    eps = dlg.episodes(cpath)
    lim = collections.defaultdict(int)
    for e in eps:
        if not e['missing']: lim[e['task']] = max(lim[e['task']], e['steps'])
    st = collections.Counter()
    for e in eps:
        if e['missing'] or e['agent'] not in agents: continue
        o = obs.get((e['agent'], e['run'], e['task']))
        if not o or o['term'] != 'placed_order' or not o['basket']: continue
        st['orders'] += 1; st['orders_passed'] += o['passed']
        needs = [n for m in e['msgs'] for n in needs_of(m['reply']) if m['kind'] not in ('confused', 'pacing')]
        if not needs: continue
        st['orders_with_heard_need'] += 1
        silent_any = near_any = False; unread = False
        for prop, val, item in needs:
            lines = [l for l in o['basket'] if l in o['recs'] and words(item) & words(o['recs'][l][1])] or [l for l in o['basket'] if l in o['recs']]
            if not lines: unread = True; continue
            for l in lines[:1]:
                pairs, text = o['recs'][l]
                exact, near = keyed(pairs, prop)
                in_text = bool(val) and all(w in words(text) for w in words(val) if not w.isdigit()) and bool(words(val))
                if not exact and not in_text: silent_any = True
                if not exact and near: near_any = True
        left = lim[e['task']] - (o['buy_step'] or o['steps'])
        st['unread_line'] += unread
        st['silent'] += silent_any; st['silent_passed'] += silent_any and o['passed']
        st['silent_room'] += silent_any and left >= 13; st['silent_room_passed'] += silent_any and left >= 13 and o['passed']
        st['v1_near_key'] += near_any
    print(f'== {name} {"+".join(agents)}: ' + ', '.join(f'{k} {v}' for k, v in st.items()))
    return st
if __name__ == '__main__':
    # sanity: show some extracted needs
    eps = dlg.episodes(D + 'c50.pkl'); n = 0
    for e in eps:
        for m in e['msgs']:
            for x in needs_of(m['reply']):
                if n < 12: print('   need', x, '<-', m['reply'][:110]); n += 1
    run('race50', D + 'o50.pkl', D + 'c50.pkl', ('train',))
    run('race50', D + 'o50.pkl', D + 'c50.pkl', ('sasu_v8',))
    run('race49', D + 'o49.pkl', D + 'c49.pkl', ('sasu_v8',))
