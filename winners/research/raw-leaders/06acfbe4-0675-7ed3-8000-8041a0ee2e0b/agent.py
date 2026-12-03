"""ShoppingBench agent laid out as a staged pipeline over one explicit episode record.

Two gateways own all outside traffic: StoreGateway (environment envelopes, turn accounting and what every
observation teaches about the catalogue) and ModelGateway (reader calls, model order, spend). The episode
record holds one sub-record per concern (wants, talk, hunt, proof, pick); the stage functions below take that
record explicitly. Driver.run walks the stages in order:
RequestReader -> Clarifier (LineInterpreter on every shopper line) -> Searcher -> Verifier (evidence) ->
Ranker -> Carting -> Checkout.
"""
import difflib
import json
import math
import re

from src.agent.proxy_client import ProxyClient

__all__ = ["agent_main"]


def is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def is_map(v):
    return isinstance(v, dict)


def is_list(v):
    return isinstance(v, list)


def is_text(v):
    return isinstance(v, str)


def decode_problem(pd):
    if isinstance(pd, str):
        try:
            pd = json.loads(pd)
        except Exception:
            pd = {}
    return pd if isinstance(pd, dict) else {}


def offered_tools(listing):
    found = {}
    for spec in listing or []:
        if not isinstance(spec, dict):
            continue
        fn = spec.get("function") if isinstance(spec.get("function"), dict) else spec
        label = fn.get("name")
        if label:
            found[label] = spec
    return found


def shopper_text(said):
    if isinstance(said, dict):
        said = said.get("content") or said.get("text")
    if isinstance(said, list):
        said = "\n".join(str(x) for x in said if x)
    if isinstance(said, str) and said.strip():
        return said.strip()
    return None


SPEND_CAP = 0.05

GROUP_MAX = 16

DEFAULT_TURNS = 20

COMPARE_BATCH = 5

OPEN_ROOM0 = 250

SEARCH_ROOM0 = 80

JUDGE_BATCH = 18

JUDGE_ROOM0 = 120

CALL_BUDGET = 40

TURN_RESERVE = 6

NEAREST_REACH = 1.35

OPEN_REACH = 1.6

SEARCH_LEN = 200

MSG_LEN = 400

QUESTION_LIMIT = 14

QUESTION_FREE_TURNS = 10

EXTRA_AFTER_FIND = 2

PROPS_BEFORE_USE = 4

FIGURE_ROOM0 = 150

T_FIRM = 1.0

T_SURE = 0.85

T_LIKELY = 0.5

T_UNSURE = 0.3

T_FAINT = 0.1

COMMITS_MAX = 5

ORDER_TRIES = 3


TOL = 1e-09

HALF_CENT = 0.005

CONTENT_STOP = {'that', 'with', 'this', 'from', 'have', 'will', 'into', 'your', 'they', 'what'}

PURCHASE_STEMS = ('budget', 'stock', 'price', 'categor', 'availab')

JOIN_WORDS = {'and', 'for', 'other', 'with', 'the'}

SHELF_JOIN = {'and', 'the', 'for', 'with'}

PAIR_FUNC = {'a', 'an', 'the', 'of', 'with', 'and', 'or', 'for', 'in', 'to'}

LABEL_FUNC = {'the', 'of', 'for', 'a', 'an', 'and', 'with', 'in', 'to', 'on'}

ARTICLES_POSS = {'the', 'a', 'an', 'my', 'our'}

def lower(t):
    t = str(t or '').lower()
    t = re.sub('(\\d) ?(?:\'\'|″|”|\\")(?=[\\s,;:/\\)\\]x×*\\-]|$)', '\\1 inch', t)
    return re.sub('\\s+', ' ', t).strip()

_WORD_RE = re.compile('[^\\W_]+(?:\\.\\d+)?')

def words(t):
    return _WORD_RE.findall(lower(t))

def singular(w):
    if 4 < len(w) and w.endswith('ies'):
        return w[:-3] + 'y'
    if 4 < len(w) and w.endswith(('ches', 'shes', 'sses', 'xes')):
        return w[:-2]
    if 3 < len(w) and w.endswith('s') and (not w.endswith('ss')):
        w = w[:-1]
    if 4 < len(w) and w.endswith('ie'):
        return w[:-2] + 'y'
    return w[:-2] + 'f' if 4 < len(w) and (w.endswith('ve') or w.endswith('fe')) else w

def unit_form(w):
    w = (w or '').lower()
    return w[:-1] if len(w) == 3 and w.endswith('s') else singular(w)

_CLOSE_RE = re.compile('(\\d)\\s+([^\\W\\d_]{1,4})(?!\\w)')

def close_up(t):
    return _CLOSE_RE.sub('\\1\\2', lower(t))

def near_equal(a, b):
    if a == b:
        return True
    s, l = (b, a) if not len(b) >= len(a) else (a, b)
    if 4 > len(s) or s[:1].isdigit():
        return False
    return True if l.startswith(s) and len(l) - len(s) <= 2 else respelled(s, l)

def stems(t):
    return {singular(w) for w in words(close_up(t))}

def sing_words(t):
    return [singular(w) for w in words(t)]

def form_of(t):
    return ' '.join((singular(w) for w in words(close_up(t))))

def label_key(t):
    t = str(t or '').replace('&', ' and ')
    return ' '.join((singular(w) for w in words(t) if w != 'and'))

def key_inside(k, text_key):
    return False if not k else ' ' + k + ' ' in ' ' + text_key + ' '

def money(v):
    if isinstance(v, bool):
        return None
    neg = False
    if is_text(v):
        neg = re.match('[^\\d]*-', v) is not None
        t = re.sub('[^\\d.,]', '', v)
        t = (t.replace(',', '.') if t.count(',') == 1 and re.search(',\\d{1,2}$', t) else t.replace(',', '')) if not (',' in t and '.' in t) else t.replace('.', '').replace(',', '.') if not t.rfind('.') > t.rfind(',') else t.replace(',', '')
        v = t
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    if neg:
        f = -f
    return None if f != f or 0 >= f else f

def name_words(t):
    out = []
    for w in words(str(t or '').replace('_', ' ')):
        w = singular(w)
        if w == 'of':
            continue
        if w == 'colour':
            w = 'color'
        out.append(w)
    return out

def similarity(a, b):
    return difflib.SequenceMatcher(None, a or '', b or '').ratio()

SWAP_MIN = 6

SHADES = (('beige', 'cream', 'nude', 'oatmeal', 'ecru'), ('brown', 'tan', 'coffee', 'chocolate', 'mocha'), ('red', 'maroon', 'burgundy', 'wine', 'crimson', 'scarlet'), ('pink', 'rose', 'blush'), ('purple', 'violet', 'lavender', 'lilac', 'mauve'), ('blue', 'navy', 'teal', 'cyan'), ('green', 'olive', 'emerald', 'sage'), ('yellow', 'lemon'), ('orange', 'peach', 'apricot', 'tangerine'), ('grey', 'gray', 'charcoal', 'slate'), ('white', 'ivory', 'snow'), ('black', 'jet', 'onyx'), ('gold', 'golden'), ('silver',))

SHADE_OF = {s: fam[0] for fam in SHADES for s in fam}

def shade_names(value):
    w = [x for x in re.split('[^a-z]+', lower(value)) if x]
    if len(w) != 1:
        return []
    out = []
    for fam in SHADES:
        if w[0] in fam:
            out += [s for s in fam if s != w[0]]
    return out

def respelled(a, b):
    wa, wb = ((a or '').split(), (b or '').split())
    if len(wa) != len(wb) or not wa:
        return False
    diff = [(x, y) for x, y in zip(wa, wb) if x != y]
    if len(diff) != 1:
        return False
    x, y = diff[0]
    s, l = (y, x) if not len(y) >= len(x) else (x, y)
    if 4 > len(s) or len(l) - len(s) > 2:
        return False
    if len(l) == len(s):
        if SWAP_MIN > len(s) or not s.isalpha() or (not l.isalpha()):
            return False
        d = [i for i in range(len(s)) if s[i] != l[i]]
        return False if not d or 1 > d[0] else len(d) == 1 or (len(d) == 2 and d[1] == d[0] + 1 and (s[d[0]] == l[d[1]]) and (s[d[1]] == l[d[0]]))
    k = len(l) - len(s)
    for i in range(1, len(s)):
        if l[:i] == s[:i] and l[i + k:] == s[i:] and l[i:i + k].isalpha():
            return True
    return False

def content_words(t):
    return {singular(w) for w in words(t) if 4 <= len(w) and w not in CONTENT_STOP and (singular(w) not in CONTENT_STOP)}

def same_root(a, b):
    if a == b:
        return True
    n = 0
    for x, y in zip(a, b):
        if x != y:
            break
        n = n + 1
    return 5 <= n and n >= 0.7 * min(len(a), len(b))

def within(a, b):
    ca = content_words(a)
    return False if not ca else ca <= content_words(b)

def purchase_term(t):
    return any((w.startswith(PURCHASE_STEMS) for w in words(t)))

def figures(t):
    return [float(x) for x in re.findall('\\d+(?:\\.\\d+)?', str(t or '').replace(',', ''))]

def has_digit(t):
    return any((c.isdigit() for c in str(t or '')))

def says_value(line, value):
    figs = figures(value)
    if figs:
        lf = figures(line)
        return all((any((abs(f - g) < 1e-09 for g in lf)) for f in figs))
    vw = [w for w in words(value) if 3 <= len(w)]
    if not vw:
        return True
    lw = set(words(line))
    ls = {singular(w) for w in lw} | stems(line)
    for w in vw:
        if w in lw or singular(w) in ls:
            return True
    return False

def says_amount(text, amount):
    return any((abs(f - amount) <= HALF_CENT for f in figures(text)))

def collapse(t):
    return re.sub('\\s+', ' ', str(t or '')).strip()

def norm_search(t):
    return collapse(t)[:SEARCH_LEN].lower().strip()

def head_word_of(name):
    ws = [w for w in words(str(name or '').replace('_', ' '))]
    if not ws:
        return ''
    if 'of' in ws[1:]:
        i = ws.index('of', 1)
        return singular(ws[i - 1])
    return singular(ws[-1])

def split_entries(t):
    return [p for p in re.split('[,;/|]', str(t or ''))]

def entry_form(piece):
    return ' '.join((singular(w) for w in words(close_up(piece))))

def entries_of(t):
    out = []
    for p in split_entries(lower(t)):
        f = entry_form(p)
        if f:
            out.append(f)
    return out

def fmt_num(x):
    if x is None:
        return ''
    if abs(x - round(x)) < 1e-09:
        return str(int(round(x)))
    s = ('%.6f' % x).rstrip('0').rstrip('.')
    return s

def is_colour_name(t):
    t = str(t or '').lower()
    return 'colour' in t or 'color' in t

def plural_word(w):
    lw = w.lower()
    if lw.endswith('s'):
        return w
    if lw.endswith(('x', 'ch', 'sh')):
        return w + 'es'
    if lw.endswith('ife'):
        return w[:-3] + 'ives'
    if lw.endswith(('lf', 'rf', 'oaf', 'eaf')):
        return w[:-1] + 'ves'
    return w[:-1] + 'ies' if 2 <= len(lw) and lw.endswith('y') and (lw[-2] not in 'aeiou') else w + 's'

MODELS = ['zai-org/GLM-5.2-TEE', 'moonshotai/Kimi-K2.6-TEE']

INFER_PATH = '/inference/chat/completions'

ENV_PATH = '/environment/call'

def repair_cut(text, want):
    if not is_text(text):
        return None
    pos = [i + 1 for i, ch in enumerate(text) if ch in ']}"']
    pos = pos[-400:]
    for p in reversed(pos):
        t = text[:p].rstrip().rstrip(',').rstrip()
        stack = []
        ins = False
        esc = False
        for ch in t:
            if ins:
                if esc:
                    esc = False
                elif ch == '\\':
                    esc = True
                elif ch == '"':
                    ins = False
                continue
            if ch == '"':
                ins = True
            elif ch in '[{':
                stack.append(ch)
            elif ch in ']}':
                if stack:
                    stack.pop()
        if ins:
            continue
        closers = ''.join(('}' if c != '[' else ']' for c in reversed(stack)))
        try:
            v = json.loads(t + closers)
        except Exception:
            continue
        if isinstance(v, want):
            return v
    return None

def norm_list(x):
    if is_list(x):
        return x
    if is_text(x):
        try:
            v = json.loads(x)
            if is_list(v):
                return v
        except Exception:
            pass
        v = repair_cut(x, list)
        return v if is_list(v) else []
    return []

def str_list(x, n=None):
    out = [e.strip() for e in (x if is_list(x) else norm_list(x)) if is_text(e) and e.strip()]
    return out if not n else out[:n]

def extract_args(resp, name):
    try:
        msg = resp['choices'][0]['message']
    except Exception:
        return None
    if not is_map(msg):
        return None
    for tc in msg.get('tool_calls') or []:
        try:
            a = tc['function']['arguments']
        except Exception:
            continue
        if is_map(a):
            return a
        if is_text(a):
            try:
                v = json.loads(a)
                if is_map(v):
                    return v
            except Exception:
                v = repair_cut(a, dict)
                if is_map(v):
                    return v
    txt = msg.get('content')
    if is_text(txt) and '{' in txt:
        try:
            v = json.loads(txt[txt.index('{'):txt.rindex('}') + 1])
        except Exception:
            return None
        if is_map(v):
            return v[name] if is_map(v.get(name)) else v
    return None

def tool_schema(props, required):
    return {'type': 'object', 'properties': props, 'required': required}

S_STR = {'type': 'string'}

S_NUM = {'type': 'number'}

S_INT = {'type': 'integer'}

S_BOOL = {'type': 'boolean'}

S_STRS = {'type': 'array', 'items': {'type': 'string'}}

def d_str(desc):
    return {'type': 'string', 'description': desc}

def d_strs(desc, n=None):
    out = {'type': 'array', 'items': {'type': 'string'}, 'description': desc}
    if n:
        out['maxItems'] = n
    return out

# ====================================================================== gateways


class ModelGateway:
    """Every reader call: models tried in order, one forced tool, spend kept under the cap."""

    def __init__(self, client):
        self.client = client
        self.spent = 0.0
        self.n_llm = 0

    def spend_ok(self):
        return self.spent < SPEND_CAP

    def _charge(self, resp):
        usage = resp.get("usage") or {}
        bag = usage if isinstance(usage, dict) else None
        cost = None if bag is None else bag.get("cost")
        if cost is None:
            cost = resp.get("cost")
        if is_num(cost):
            self.spent += float(cost)
            return
        asked_n = 0 if bag is None else (bag.get("prompt_tokens") or 0)
        wrote_n = 0 if bag is None else (bag.get("completion_tokens") or 0)
        try:
            self.spent += (float(asked_n) + 4.0 * float(wrote_n)) * 1e-6
        except Exception:
            pass

    def ask(self, name, system, user, schema, budget=900, second_only=False, optional=True, desc=""):
        if optional and not self.spend_ok():
            return None
        tool = {"type": "function", "function": {"name": name, "description": desc or name, "parameters": schema}}
        lineup = MODELS[1:] if second_only else MODELS
        for model in lineup:
            body = {"model": model,
                    "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
                    "tools": [tool], "tool_choice": {"type": "function", "function": {"name": name}},
                    "temperature": 0, "max_tokens": max(int(budget), 900)}
            low = model.lower()
            if "glm" not in low and "kimi" not in low:
                body["reasoning_effort"] = "low"
            else:
                body["reasoning"] = {"enabled": False}
            self.n_llm += 1
            try:
                resp = self.client.post(INFER_PATH, body)
            except Exception:
                resp = None
            if isinstance(resp, dict):
                self._charge(resp)
                args = extract_args(resp, name)
                if isinstance(args, dict):
                    return args
        return None


class StoreGateway:
    """The environment endpoint: envelopes, the turn budget, the dialogue log and the catalogue as seen so far."""

    def __init__(self, client, binding, tools, max_turns, group, task_id):
        self.client = client
        self.binding = binding
        self.tools = tools
        self.max_turns = max_turns
        self.group = group
        self.task_id = task_id
        self.brain = None
        self.turn = 0
        self.over = False
        self.dialogue = []
        self.lines = []
        self.rows = {}
        self.row_order = []
        self.row_turn = {}
        self.shelf_mark = {}
        self.filter_label = None
        self.pages = {}
        self.page_order = []
        self.page_gen = 0
        self.price = {}
        self.stock = {}
        self.seen_turn = {}
        self.cart = []
        self.adds = 0
        self.failed = 0
        self.lost_turn = False

    # -- budget and clock
    def late(self):
        return self.turns_left() <= TURN_RESERVE or (self.brain is not None and self.brain.n_llm >= CALL_BUDGET)

    def tool_ok(self, name):
        return name in self.tools

    def turns_left(self):
        return self.max_turns - self.turn

    def can_abstain(self):
        spec = self.tools.get("place_test_order") or {}
        props = {}
        for path in (("function", "parameters", "properties"), ("parameters", "properties")):
            try:
                node = spec
                for key in path:
                    node = node[key]
            except Exception:
                continue
            props = node
            break
        return isinstance(props, dict) and "abstain" in props

    def note(self, text):
        self.dialogue.append({"note": str(text)[:500]})

    # -- one store turn
    def send(self, actions):
        batch = [(n, a) for n, a in actions if n in self.tools][:self.group]
        if not batch or self.over or self.turns_left() <= 0:
            return []
        self.turn += 1
        self.lost_turn = False
        stamp = "%s-%d" % (self.task_id, self.turn)
        calls = []
        for k, (n, a) in enumerate(batch, 1):
            calls.append({"call_id": "%s-%d" % (stamp, k), "action": {"name": n, "args": a}})
        envelope = dict(self.binding)
        envelope.update({"call_id": stamp, "idempotency_key": stamp, "turn": self.turn, "calls": calls})
        try:
            res = self.client.post(ENV_PATH, envelope)
        except Exception:
            res = None
        ok = isinstance(res, dict) and isinstance(res.get("calls"), list)
        if not ok:
            self.failed += 1
            self.lost_turn = True
            if self.failed >= 2 or self.turns_left() <= 0:
                self.over = True
        else:
            self.failed = 0
        self.dialogue.append({"turn": self.turn, "actions": [[n, a] for n, a in batch], "result": res if ok else None})
        return self._absorb(batch, res) if ok else []

    def _absorb(self, batch, res):
        replies = res["calls"]
        seen = []
        for k, (n, a) in enumerate(batch):
            reply = replies[k] if k < len(replies) and isinstance(replies[k], dict) else {}
            outer = reply.get("observation")
            inner = outer.get("observation") if isinstance(outer, dict) else None
            if not isinstance(inner, (dict, list)):
                inner = {}
            if (isinstance(outer, dict) and outer.get("done")) or reply.get("done"):
                self.over = True
            try:
                self.learn(n, a, inner)
            except Exception:
                pass
            seen.append(inner)
        said = shopper_text(res.get("user_message"))
        if said:
            self.lines.append(said)
        return seen

    # -- what observations teach
    def learn(self, name, args, obs):
        handler = {"search": self._took_rows, "filter": self._took_rows, "view": self._took_page,
                   "compare": self._took_pages, "inspect_stock": self._took_stock,
                   "add_to_cart": self._took_add}.get(name)
        if handler is not None:
            handler(name, args, obs)

    def _took_rows(self, name, args, obs):
        found = obs.get("results") if isinstance(obs, dict) else obs
        if not isinstance(found, list):
            return
        shelf = args.get("category") if name == "filter" else None
        any_row = False
        for row in found:
            if not isinstance(row, dict) or row.get("product_id") is None or row.get("sku") is None:
                continue
            any_row = True
            lk = (str(row["product_id"]), str(row["sku"]))
            if lk not in self.rows:
                self.rows[lk] = row
                self.row_order.append(lk)
                self.row_turn[lk] = self.turn
            if shelf and lk not in self.shelf_mark:
                self.shelf_mark[lk] = shelf
            self.update_ps(row["product_id"], row["sku"], row.get("price"), row.get("in_stock"))
        if shelf and any_row and not self.filter_label:
            self.filter_label = shelf

    def _took_page(self, name, args, obs):
        if isinstance(obs, dict):
            inner = obs.get("product")
            self.add_page(inner if isinstance(inner, dict) else obs)

    def _took_pages(self, name, args, obs):
        listed = obs.get("compared") if isinstance(obs, dict) else obs
        for d in listed if isinstance(listed, list) else ():
            self.add_page(d)

    def _took_stock(self, name, args, obs):
        if isinstance(obs, dict):
            self.update_ps(obs.get("product_id"), obs.get("sku"), obs.get("price"), obs.get("in_stock"))

    def _took_add(self, name, args, obs):
        added = obs.get("added") if isinstance(obs, dict) else None
        if not isinstance(added, dict):
            return
        pid = added.get("product_id", args.get("product_id"))
        sku = added.get("sku", args.get("sku"))
        if pid is None or sku is None:
            return
        lk = (str(pid), str(sku))
        if lk not in self.cart:
            self.cart.append(lk)
        self.adds += 1
        self.update_ps(pid, sku, added.get("price"), added.get("in_stock"))

    def update_ps(self, pid, sku, price, stock):
        if pid is None or sku is None:
            return
        lk = (str(pid), str(sku))
        if isinstance(price, str):
            price = money(price)
        if is_num(price):
            self.price[lk] = float(price)
        if isinstance(stock, str):
            stock = {"true": True, "false": False}.get(stock.strip().lower())
        if isinstance(stock, bool):
            self.stock[lk] = stock
        self.seen_turn[lk] = self.turn

    def add_page(self, d):
        if not isinstance(d, dict) or d.get("product_id") is None:
            return
        pg = norm_page(d)
        pid = pg["pid"]
        if pid not in self.pages:
            self.page_order.append(pid)
        self.pages[pid] = pg
        self.page_gen += 1
        for sku in pg["vorder"]:
            v = pg["variants"][sku]
            self.update_ps(pid, sku, v["price"], v["stock"])


def norm_options(o):
    if o is None:
        return ''
    if is_map(o):
        return ', '.join((str(v) for v in o.values() if v is not None))
    return ', '.join((str(v) for v in o if v is not None)) if is_list(o) else str(o)

def norm_page(d):
    pid = str(d.get('product_id'))
    facts = d.get('facts') or {}
    fl = []
    if is_map(facts):
        for k, v in facts.items():
            if v is None:
                continue
            if is_list(v):
                v = ', '.join((str(x) for x in v))
            fl.append((str(k), str(v)))
    elif is_list(facts):
        for f in facts:
            if not is_map(f):
                continue
            k = f.get('label') or f.get('name') or f.get('key')
            v = f.get('value')
            if k is not None and v is not None:
                fl.append((str(k), str(v)))
    variants = {}
    vorder = []
    for v in d.get('variants') or []:
        if not is_map(v) or v.get('sku') is None:
            continue
        sku = str(v.get('sku'))
        variants[sku] = {'sku': sku, 'options': norm_options(v.get('options')), 'price': v.get('price'), 'stock': v.get('in_stock')}
        if sku not in vorder:
            vorder.append(sku)
    path = [str(x) for x in d.get('category_path') or [] if x is not None]
    if is_text(d.get('category_path')):
        path = [p.strip() for p in d['category_path'].split('>') if p.strip()]
    return {'pid': pid, 'title': str(d.get('title') or ''), 'brand': str(d.get('brand') or ''), 'path': path, 'facts': fl, 'variants': variants, 'vorder': vorder}

PREFIX_WORDS = {'kilo': 1000.0, 'milli': 0.001, 'centi': 0.01, 'deci': 0.1}

PREFIX_ALL = [('kilo', 1000.0), ('milli', 0.001), ('centi', 0.01), ('deci', 0.1), ('k', 1000.0), ('m', 0.001), ('c', 0.01), ('d', 0.1)]

FIG_LEFT = '(?<!\\w|\\.)'

FWU_RE = re.compile(FIG_LEFT + '(\\d+(?:\\.\\d+)?)\\s*([^\\W\\d_]+)')

FOUND_RE = re.compile(FIG_LEFT + '(\\d+(?:\\.\\d+)?)\\s*([^\\W\\d_]+)(?!\\d+(?:\\.\\d+)?(?![^\\W_]|\\.))')

MEAS_RE = re.compile('(?<![\\d.])\\d+(?:\\.\\d+)?\\s*[^\\W\\d_]*(?:\\s*[x×*]\\s*\\d+(?:\\.\\d+)?\\s*[^\\W\\d_]*)+')

SIZE_CODE_RE = re.compile('x+[sl]|x*[sml]')

def same_unit(a, b):
    a, b = (unit_form(a), unit_form(b))
    if len(b) >= len(a):
        s, l = (a, b)
    else:
        s, l = (b, a)
    if not s:
        return False
    if s[0] != l[0] or 3 >= len(l) or (len(s) == 1 and 6 < len(l)):
        return s == l
    if 2 <= len(s) and l.startswith(s) and (s in PREFIX_WORDS):
        return False
    it = iter(l)
    return all((c in it for c in s))

def _unit_readings(u):
    out = [(u, 1.0)]
    out.extend(((u[len(p):], f) for p, f in PREFIX_ALL if u.startswith(p) and len(p) < len(u)))
    return out

def metric_scale(u1, u2, any_step=False):
    u1, u2 = (unit_form(u1), unit_form(u2))
    for b1, f1 in _unit_readings(u1):
        for b2, f2 in _unit_readings(u2):
            if f1 == f2:
                continue
            if not (b1 == b2 or (1 < len(b1) and 1 < len(b2) and same_unit(b1, b2))):
                continue
            r = f1 / f2
            if any_step:
                return r
            for k in (10.0, 100.0, 1000.0):
                if abs(r - k) < 1e-06 * k or abs(r - 1.0 / k) < 1e-09:
                    return r
    return None

def fwu(text):
    out = [(float(f), unit_form(u), f) for f, u in FWU_RE.findall(lower(text))]
    return out

def decimals_of(figstr):
    return 0 if '.' not in figstr else len(figstr.split('.')[1])

def is_piece_unit(u):
    u = unit_form(u)
    return u in ('pc', 'piece')

def option_parts(opts):
    return [p for p in split_entries(lower(opts))]

def option_pieces(t):
    out = []
    for p in split_entries(str(t or '')):
        out.extend((q for q in p.split('+')))
    return out

def part_wordset(part):
    out = set()
    for reading in (lower(part), close_up(part)):
        for tok in re.split('[\\s\\(\\)\\[\\]\\+]+', reading):
            if not tok:
                continue
            out.add(singular(tok))
            if '-' in tok:
                for piece in tok.split('-'):
                    if piece:
                        out.add(singular(piece))
    return out

def plain_size_code(w):
    return bool(SIZE_CODE_RE.fullmatch(w))

MONEY_STEMS = ('cheap', 'cost', 'price', 'afford', 'expens')

RELATIVE_WORDS = {'which', 'that', 'who', 'whom', 'whose'}

AGENT_VERBS = {'ask', 'choose', 'pick', 'select', 'find', 'check', 'confirm', 'verify', 'compare'}

LINK_WORDS = {'for', 'to', 'its', "it's", 'as'}

PERSON = {'i': 'you', 'me': 'you', 'my': 'your', 'mine': 'yours', 'myself': 'yourself', 'we': 'you', 'us': 'you', 'our': 'your', "i'm": "you're", "i've": "you've", "i'd": "you'd", "i'll": "you'll", 'am': 'are'}

NEEDED_RE = re.compile('^(?:(?:a|an|the|is|are|be|being|been)\\s+)*(?:required|needed|necessary|essential|must|mandatory|included|include|includes|need|needs|requirement|important|a must)$')

CHANGE_STEMS = ('instead', 'replac', 'switch', 'swap', 'chang', 'rather', 'substitut', 'updat')

SYS_READ = "You are assisting a shopping assistant that is getting ready to buy something. Go through the shopper's request below and complete the tool from it. Rely only on what the request actually states.\n\nproduct: the name the shopper uses for the kind of product, reproduced in full and exactly as written. If it begins with a qualifier such as 'other', keep it, and keep every '&' or '/' as well, since store categories are named that way. Do not abbreviate it, and do not replace it with a wider or narrower kind. Omit the article and the requirements.\n\nrequirements: every detail the request gives about the product itself: material, colour, any quantity together with its unit (capacity, dimensions, weight, length, number of pieces, strength), pattern, shape, style, sort or variety, a use or occasion mentioned alongside the product, and the make or object it must fit. A variety given for the product also counts. Almost every request for a single kind of product contains at least one detail of this sort, so check a second time before you return none. Call each property what the shopper calls it; if only the value appears, use the usual name for that kind of detail. Keep the value as short as you can: just the term or the quantity (the number in digits, the unit spelled out in letters), with neither the property name nor the product kind. Each phrase yields exactly one requirement; do not break it up. These are not requirements: the budget, availability or stock, the category, and why the shopper is buying (that is given in a separate sentence).\n- other_spellings (at most 6): alternative ways of writing that value: a different spelling of the term, or the same quantity expressed in another unit or phrasing. For any quantity, always include the unit spelled out completely, even if the request uses an abbreviation (a litre or volt figure written abbreviated also gets the full unit name).\n- alike_words (at most 6): terms sellers use for this same value. Never a piece of it, never a wider class.\n\ndoubted_pair (at most 2): occasionally the request mentions two extras the shopper would like on top of the musts, usually one property value and one brand, while questioning or leaving undecided whether a single product can offer both. That doubt can be stated directly, or the second extra can be tacked on as an additional wish that may not be achievable. When asked later, the shopper chooses whichever of the two matters more. Write each entry as the value plus the noun it describes (for example a finish word plus 'finish', or a maker plus 'brand'). Keep the field empty unless two such extras exist. One favoured thing on its own (a single preferred maker) is neither a must nor a doubted pair; two words drawn from the product's own name never amount to two extras. Take both entries from the sentence that expresses that doubt or extra wish, never from the priority, from a purpose, or from a value demanded elsewhere.\n\npurposes (at most 3): each use or recipient the request mentions: what the product is for, who is going to receive it, or what it has to match or comply with. Any of these can conceal a need that is not spelled out. Requests frequently give two, either in different sentences or linked by a connective, and the second can be just a clause tacked on at the end. Give one entry for each purpose, using the shopper's wording minus the connectives, worded so that it reads naturally after the word 'for'. Do not divide a single purpose across two entries.\n\nask_instruction: a few requests directly tell the assistant to ask, check, or get the shopper's confirmation before choosing, on whether the purpose changes what the product needs. Copy that wording exactly. Most requests contain nothing of the kind. A sentence that gives a purpose or recipient, comments that the purpose matters, says what the product has to agree with, expresses a doubted pair, states a preference, or sets purchase terms (stock, budget) is not an ask_instruction; in that case leave the field empty.\n\npriority: in the shopper's words, the quantity to push as high or as low as possible among suitable products, or the cheapest option. Most requests include one, either in a sentence of its own or beside the budget; do not miss it.\n\npriority_property: the property that priority ranks by, named the way a listing would label it in one to three plain words; empty when there is no priority or it is the price.\n\nbrand: a maker, but only if it is required. A preferred maker, or one wanted only when available, is not required: leave the field empty.\n\ncategory: a store category, but only if the shopper explicitly refers to something as a category; empty otherwise.\n\nbudget: the most the shopper will spend, as a number; 0 if no limit is given.\n\noptions_to_inspect: if the request asks for at least a certain number of suitable options to be opened, compared or reviewed before a decision is made, give that number; if not, 0.\n\npurpose_hints: one entry for each purpose, in the same order as purposes: exactly three properties of the product, separated by semicolons, ordered from the one this use most plausibly pins down to the least. Reason from the use itself: a present, a recipient's taste, matching something already owned or following a list points at how the product looks (colour first, or the material when the request already states a colour, then pattern or style); stocking up for a period, shipping or carrying points at how much comes in it (the piece count first, then the weight and the volume); fitting a measured space points at the dimensions; working with chargers, sockets or equipment already owned points at the voltage first. Skip any property the request already states and the property the priority ranks by, and take the next one instead. Each property is one to three plain words naming the property itself as a listing would label it, never the use's relation to it (not 'compatibility' or 'suitability'), and never a vague word such as 'size'. Empty list when there is no purpose.\n\nuse_kinds: one word for each purpose, in the same order: amount (it is about how much comes in the product or how heavy it is), look (a present, a recipient's taste, matching or a list), fit (a measured space), power (equipment already owned) or other.\n\nopen_properties (at most 6): the things about the product that are still undecided, listed in the order they should be asked. A held-back requirement is something ordinary for any kind of product, so do not screen properties by how typical they look. Begin with the purpose_hints that are not yet settled, then follow this fixed sequence, omitting only what is already settled: 1. colour; 2. the number of pieces; 3. the weight; 4. the material; 5. the product's variety, written as the two words 'type of' followed by the main word (or main pair of words) of the product name, never linked with 'and' or '&'; 6. the other quantities in which this kind of product is sold, each named by the measure rather than by the unit. Nothing else may be placed ahead of these. Every name is one to three plain words. A single vague word that leaves the measure or kind unclear is forbidden ('size' alone is the standard example). Omit the priority's quantity, the maker, the spending ceiling, the category and availability.\n\nsearches: precisely six catalogue searches of two to five words each, written the way shoppers type them. Pair the product name with the required values, and add a synonym or alternate spelling where there is one. Write quantities as listings print them, with the number attached to its unit.\n\npriority_searches: if there is a priority, up to four additional searches targeting the listings that score best on it: the product name plus the kind of quantity those listings print. If not, empty."

SCHEMA_READ = tool_schema({'product': d_str('Exactly the name the shopper uses for the kind of product.'), 'category': d_str('A store category the shopper expressly calls a category; otherwise empty.'), 'requirements': {'type': 'array', 'description': 'Product details given in the request.', 'items': {'type': 'object', 'properties': {'property': d_str("The property's name, as the shopper words it."), 'value': d_str('The value, kept as short as possible.'), 'other_spellings': d_strs('Alternative ways of writing the value.', 6), 'alike_words': d_strs('Terms sellers use for this same value.', 6)}, 'required': ['property', 'value', 'other_spellings', 'alike_words']}}, 'budget': {'type': 'number', 'description': 'Maximum spend; 0 if there is none.'}, 'brand': d_str('A required maker; otherwise empty.'), 'priority': d_str('The quantity to push highest or lowest among suitable products, or the cheapest option.'), 'priority_property': d_str('The property the priority ranks by, as a listing labels it; empty for none or the price.'), 'doubted_pair': d_strs('The two extras in doubt, or empty.', 2), 'purposes': d_strs("Uses or recipients, each one reading naturally after 'for'.", 3), 'ask_instruction': d_str("The request's exact words instructing the assistant to ask; otherwise empty."), 'options_to_inspect': {'type': 'integer', 'description': 'Number of suitable options to open before deciding; otherwise 0.'}, 'purpose_hints': d_strs('For each purpose, in order, three properties separated by semicolons, the likeliest first.', 3), 'use_kinds': d_strs('For each purpose, in order: amount, look, fit, power or other.', 3), 'open_properties': d_strs('Up to six different properties still unsettled, in the order to ask them. No duplicates.', 6), 'searches': d_strs('Precisely six catalogue searches.', 6), 'priority_searches': d_strs('Up to four searches targeting the listings that rank top on the priority.', 4)}, ['product', 'requirements', 'budget', 'priority', 'doubted_pair', 'purposes', 'purpose_hints', 'use_kinds', 'ask_instruction', 'options_to_inspect', 'open_properties', 'searches'])

def inch_value(v):
    return re.sub('(\\d) ?(?:\'\'|″|”|\\")(?=[\\s,;:/\\)\\]x×*\\-]|$)', '\\1 inch', v)

def metric_reexpress(v):
    m = re.fullmatch('(\\d+(?:\\.\\d+)?)\\s*([mck]?)([lgm])', lower(v).strip())
    if not m:
        return None
    n = float(m.group(1))
    pre, base = (m.group(2), m.group(3))
    frac = abs(n - round(n)) > 1e-09
    if pre == 'm' and 1000 <= n:
        x, u = (n / 1000.0, base)
    elif pre == 'k':
        x, u = (n * 1000.0, base)
    elif pre == '' and base == 'l':
        x, u = (n * 1000.0, 'ml')
    elif pre == '' and base == 'g' and frac:
        x, u = (n * 1000.0, 'mg')
    elif pre == '' and base == 'm':
        x, u = (n * 100.0, 'cm')
    elif not (pre == 'c' and base == 'm' and frac):
        return None
    else:
        x, u = (n * 10.0, 'mm')
    return None if abs(round(x, 2) - x) > 1e-09 else fmt_num(x) + u

def norm_quotes(t):
    return str(t or '').replace('’', "'").replace('‘', "'").replace('“', '"').replace('”', '"')

def split_sentences(text):
    return [s for s in re.split('(?<=[.!?])\\s+', norm_quotes(text)) if s.strip()]

def split_clauses(sent):
    return [c for c in re.split(',\\s*(?:and|but|while)\\b|;', sent, flags=re.I) if c.strip()]

def say_back(p):
    t = collapse(norm_quotes(p)).strip(' ."')
    head = t.split(',')[0].strip()
    if len(head.split()) >= 3:
        t = head
    ws = t.split()
    while ws and ws[0].lower() in LINK_WORDS:
        ws.pop(0)
    ws = ws[:16]
    ws = [PERSON.get(w.lower(), w) for w in ws]
    return None if 2 > len(ws) else ' '.join(ws)

SYS_HEAR = "You are tracking a conversation between a shopper and a shopping assistant. Given the known state and the shopper's latest message, complete the tool with whatever the message changes.\nadditions: every product requirement introduced by the message that was not known before. property: in the shopper's own terms, with every word of that name kept (a material belonging to a single part is named along with that part). value: kept as short as possible, just the term or the quantity with its unit; never the property's name, and never a word that merely says something is needed. A purpose on its own is not a property, though a property the purpose requires is one. Budget, category and stock are never properties. Each addition can include other_spellings (a different spelling of the term, or the same quantity in another unit; at most 6) and alike_words (terms sellers use for it, never a piece of it or a wider class; at most 6).\nIf a value arrives with no property, work out the property from the nature of the value: a colour term means colour, a substance means material, a quantity means whatever its unit measures. The shopper may answer about a different property than the one just asked; use the asked property's name again only when the value could belong to it.\ndrops: the properties whose previous requirement is replaced or withdrawn by the message.\nWhen a message has several sentences, read them in sequence; for a single property, the later statement takes precedence.\nIf a message swaps, withdraws or adds a value, it alters what the shopper wants, even when it is worded as a question or as a request for confirmation (for example finishing with a tag question): drop the old property and add the new value.\nbudget: only if the message sets a new spending limit; 0 otherwise.\nasks: true if the message poses something to the assistant or expects an answer; false for a comment that requires no reply.\nmarket_reaction: true if the message does nothing but react to a stock or price change of the product just picked (the assistant deals with that by picking again). Such a message can also alter a requirement; in that case fill additions and drops too.\npriority: whatever the message says matters most among suitable products, or empty.\nsearches: up to six searches of two to five words, pairing the product name with the value just added (a synonym or alternate spelling is also worth a try). Empty if nothing was added."

SCHEMA_HEAR = tool_schema({'additions': {'type': 'array', 'items': {'type': 'object', 'properties': {'property': S_STR, 'value': S_STR, 'other_spellings': S_STRS, 'alike_words': S_STRS}, 'required': ['property', 'value']}}, 'drops': S_STRS, 'budget': S_NUM, 'priority': S_STR, 'asks': S_BOOL, 'market_reaction': S_BOOL, 'searches': S_STRS}, ['additions', 'drops', 'budget', 'asks', 'searches'])

PLACEHOLDER_BRANDS = {'', 'none', 'no brand', 'nobrand', 'generic', 'unbranded', 'n/a', 'na', 'null', 'oem'}

def has_change_word(line):
    return any((w.startswith(CHANGE_STEMS) for w in words(line)))

def asks_confirm(text):
    t = lower(text)
    return True if re.search('\\bconfirm', t) else bool(re.search('\\b(?:right|ok|okay)\\s*\\?', t))

PLAIN_Q = 'What will you use it for?'

SYS_SHELF = "A shopper withholds one requirement and discloses it only once the assistant names exactly that property. Choose, in order, the next properties to raise with the shopper. Whatever the item is, the hidden requirement is something ordinary: do not doubt whether a feature looks typical for it.\nUse precisely this order, passing over anything already known or already asked:\n0. when one of the purposes given points to a property of the item (what it must weigh, hold, measure, contain or work with for that use), that property, named in plain words;\n1. the colour;\n2. fact labels describing the article itself, in the order given (labels that most listings have come first), no more than six. Name each in plain words drawn from its label; a label that combines a word with 'type', in either order, becomes that word followed by 'type'. Skip only labels concerning the maker, vendor or the deal (maker, vendor, condition, guarantee, delivery), labels that merely carry the listing's wording or formatting, and the colour label;\n3. the material;\n4. the item's type, expressed as 'type of' followed by the item's one or two main words, never joined with 'and' or '&';\n5. any further feature of the item that differs from listing to listing.\nKeep amounts out of this list; they belong in measures. Never list vendor or deal matters, the quantity the priority ranks by, budget, category or stock.\nNames: each is one to three plain words, phrased as a shopper would say it; one property per entry, never two merged, and no 'and', 'or' or '&'; if the article's name combines two things, take its type from only one of them; never a vague word like a bare 'size'. No more than eight entries.\nmeasures: one entry for each unit listed under amounts: the unit, a colon, and a noun of one or two words for the item's feature that the unit measures, in a shopper's words (a mass unit measures weight). Write 'none' in its place if the unit does not measure the item (a span of time, part of a model code, or a word that merely follows a number). A unit for pieces measures the piece count. List counts and quantities first and lengths and sizes last."

SCHEMA_SHELF = tool_schema({'properties': d_strs('Properties to raise next, most likely first.', 8), 'measures': d_strs("One entry for each unit shown, in the form '<unit>: <noun>' or '<unit>: none'.")}, ['properties', 'measures'])

SYS_DIST = "In listings, amounts appear as a number followed by a unit. Using the snippets, decide for every numbered unit below whether it measures distance (a length, width, height or diameter), is some other kind of measure, or is not a unit at all. Give one mark per unit, in order: the unit's number, then yes when it is a distance and no otherwise."

SCHEMA_DIST = tool_schema({'marks': d_strs("One entry for each unit, in order, in the form '<number>: yes' or '<number>: no', e.g. '1: no'.")}, ['marks'])

SYS_CLASS = "Assign a one-word class to each feature that an assistant might ask a shopper about.\nitem: any description of the article proper, be it what it is, what it contains, its load, or what it does. Examples: pattern, finish, shape, style, ingredients, formulation, scent, power, connectivity, compatibility, capacity, size, and every amount or count. The great majority of entries fall in this class, and it is the answer whenever you are unsure.\nsuits: only the person the article is intended for, for example a skin or hair type, a gender or an age group.\ntreats: only a problem of the person that the article addresses, never a benefit the article provides.\nterms: only a condition of sale, for example warranty, single unit versus multipack, shipping, returns or a bundle offer.\ncode: a model or series name, an identifier, a description or any field that carries the listing's own text or formatting rather than a feature.\nGive a class for every entry, in order, as '<number>: <class word>' (for example '1: item', '2: terms'); never repeat the feature text itself."

SCHEMA_CLASS = tool_schema({'classes': d_strs("One entry for each feature, in order, in the form '<number>: <class>' where class is item, suits, treats, terms or code, e.g. '1: item'.")}, ['classes'])

def singular_last(name):
    ws = name.split()
    if not ws:
        return name
    w = ws[-1]
    if w.endswith('series') or w.endswith('species'):
        pass
    elif 4 < len(w) and w.endswith('ies'):
        w = w[:-3] + 'y'
    elif 4 < len(w) and re.search('(?:ch|sh|ss|x)es$', w):
        w = w[:-2]
    elif 3 < len(w) and w.endswith('s') and (not w.endswith(('ss', 'us', 'is'))):
        w = w[:-1]
    return ' '.join(ws[:-1] + [w])

SYS_JUDGE = "You compare store listings with a shopper's requirements. For each listing, state whether it is the kind of item the shopper wants, and then, taking the requirements one by one, whether the listing's text states that value.\nA requirement counts as met if the listing's text states the value: as the identical word, a plain synonym, a spelling variant, or an equivalent amount in a different unit.\nWhere to look: the variant's options settle colour and size, since they describe precisely what is being sold; if the options show a different colour or a different amount, the requirement fails no matter what the title says. Material and amounts can appear in the title, the options or any fact. Any other property the store keeps as a fact of its own is settled by the fact whose label bears that property's name.\nIf a card contains a segment marked as the facts filed for requirement N, that segment settles requirement N: met when it states the value, unmet when it states a different one, except when the variant's options state the value.\nA fact that states the value settles it, even when the title appears to suggest something else. A value you cannot locate is unmet; make no assumptions.\nAn amount is met if it is one of several measurements given for the variant (one side of a size, or within a range). A number under a fact measuring a different quantity does not meet it.\nmarks: one entry for each listing, in the order shown: the listing number, then K (correct kind of item) or X (not), then a single letter Y or N for each requirement, in order. No listing may be left without a mark.\nproof: only for listings marked K whose letters are all Y. For every requirement, state where it appears (title, options, or the fact label exactly as shown) and the listing's exact words stating it. If a priority is given, also give the listing's numeric value for that priority (0 when there is no priority).\nextra_searches: as many as five further short searches to try, only if no listing meets every requirement."

SCHEMA_JUDGE = tool_schema({'marks': d_strs("One entry for each listing, e.g. '3 K YNY' (number, K or X, then Y/N for each requirement)."), 'proof': {'type': 'array', 'items': {'type': 'object', 'properties': {'listing': S_INT, 'places': S_STRS, 'words': S_STRS, 'priority_number': S_NUM}, 'required': ['listing', 'places', 'words']}}, 'extra_searches': S_STRS}, ['marks'])

SYS_NAMES = "Report, for a single property (a colour, or the item's material), how each numbered listing text names it. Reply with one word for each text:\nonly: the text states the wanted value, either as the same word or as a seller's equivalent term, and states no other value of this property;\namong: the text states the wanted value alongside a second value of this property (two colours, two materials, for example a body made of one material with a lid or handle made of another), without settling which one applies;\nother: the text states some value of this property, but not the wanted one;\nnone: the text states no value of this property whatsoever.\nLighter, darker or qualified versions of the wanted colour (with a modifier placed before it) still count as that colour; the same holds for the colour beside a gemstone name, a scent, a pattern, sizes or product codes. An additional word that is a colour name in its own right (metal names like gold or silver) is not a modifier; a deeper name for the same hue placed next to its base colour is not a different colour. If the text names two colours, in whichever order and even if one appears merely to shade the other, the answer is among. The variant's wording describes precisely what is sold, so a material named there is the item's material even when the title says otherwise. Consider only this property: sizes, codes and quantities are never values of it. Answer every text, in order: its number, followed by the word."

SCHEMA_NAMES = tool_schema({'marks': d_strs("One entry for each text, in order, in the form '<number>: <word>' where the word is one of only, among, other, none, e.g. '1: only'.")}, ['marks'])

NAMES_WORDS = ('only', 'among', 'other', 'none')

SHARES = (0.7, 0.45, 0.25, 0.12, 0.85, 0.55, 0.35, 0.18, 0.08, 0.04)

SYS_WORDS = 'A buyer wants one specific value of one property of an item. List the other terms that sellers use in product names and option labels for precisely that value: synonyms, spelling variants, or the same quantity expressed in other units or notation. Exclude any term that names only part of the value, a nuance of it (for example a related shade), or a broader category. Return no more than six terms, most common first; return an empty list if there are none.'

SCHEMA_WORDS = tool_schema({'terms': S_STRS}, ['terms'])

SYS_SAME = "A wanted amount and a numbered list of amounts are given. List the numbers of the amounts that are exactly the same quantity as the wanted one written in different units or notation (a number of months and a number of years, inches and centimetres, and the like): converting one gives the other exactly, or after the ordinary rounding of the precision shown. Leave out amounts that are merely close, amounts of a different kind of quantity, and any you are unsure about."

SCHEMA_SAME = tool_schema({'same': {'type': 'array', 'items': S_INT, 'description': 'Numbers of the listed amounts equal to the wanted one.'}}, ['same'])

SAME_CALLS_MAX = 8

SYS_HINT = "A shopper names one or more uses for a product. For each use, in order, give exactly three properties of the product, separated by semicolons, ordered from the one the use most plausibly pins down: a present, taste, matching or a list points at how it looks (colour, or the material when a colour is already stated, then pattern or style); stocking up, shipping or carrying points at how much comes in it (the piece count first, then weight and volume); a measured space at the dimensions; chargers, sockets or equipment already owned at the voltage. Skip properties the request already states and the one its priority ranks by. Name each property as a listing labels it, in one to three plain words, never a vague word such as size."

SCHEMA_HINT = tool_schema({'hints': d_strs('One entry for each use, in order.', 3)}, ['hints'])

SYS_RETHINK = "None of the listings seen so far meets every one of the shopper's requirements. Drawing on everything shown, suggest new short catalogue searches that might surface a listing that does: combine the required values with each other and with the title words usual for such listings; try other words sellers use for a value; and try the values on their own, without the item's name. Do not repeat any search already sent. Provide six searches, each two to five words long."

SCHEMA_RETHINK = tool_schema({'searches': S_STRS}, ['searches'])

def dedupe(seq):
    out = []
    for x in seq:
        if x not in out:
            out.append(x)
    return out

LESS_STEMS = ('low', 'least', 'small', 'less', 'min', 'few', 'short')


SYS_RANK = "The shopper has named a quality that makes one suitable item better than the rest. For every listing, locate the quantity this priority concerns, relying only on what the listing itself states. Look at the variant's options before the facts, and at the facts before the title. When the options give the figure, it overrides anything in the title, because titles often list the amounts of all variants. Express each figure as a bare number, with every listing in the same unit, converting as necessary. Write none if the listing gives no figure; do not guess. One entry for each listing: its number, followed by its figure. Also state whether higher or lower is better, and the common unit (empty if the figure is a simple count)."

SCHEMA_RANK = tool_schema({'figures': d_strs("One entry for each listing, in the form '<number>: <figure>' or '<number>: none', e.g. '2: 250'."), 'direction': {'type': 'string', 'enum': ['higher', 'lower']}, 'unit': S_STR}, ['figures', 'direction', 'unit'])

SYS_BETTER = "Of the listings that meet every requirement, the shopper wants whichever ranks highest on their priority. Suggest searches likely to surface even better ones. Sellers place this kind of figure in the title or in the variant's name, and a search that includes the figure written the way sellers write it returns the listings showing it. Sellers write a figure both attached to its unit and with a space before the unit, and the store regards these as different words. Therefore compose searches from the item's name and the required values plus one figure a few steps better than the current best, switching between the attached and the spaced form. If a title lists several amounts (the variants it offers) and one of them is better than the best, search that title's key words together with the better amount and the required values. Include one search made of the words sellers use for the favourable end of the priority. Keep the searches short and never repeat one already sent. No more than eight searches of two to six words."

SCHEMA_BETTER = tool_schema({'searches': S_STRS}, ['searches'])

SYS_NEAREST = "No listing below clearly states all of the requirements, but one of them must be bought. Next to each listing are the requirements it fails to state clearly. Identify the listing whose own text does in fact cover its missing values, just in different words. Search where the store holds each kind of property: colour comes from the options, which describe the variant really being sold; amounts and materials can be in the title, the options or any fact; for every other property the store holds as a separately labelled fact, only that fact counts, and a different value in it means the value is missing. Allowed rewordings: the same quantity in a different unit or notation; a material that is a type of the requested material; another word a seller uses for the value; for a colour, one of its shades or a seller's name for it (these names often borrow a flower, fruit or gemstone). Give the listing's number and, for each missing value in order, that listing's exact words stating it. Give 0 if no listing qualifies. It does not count to guess what the item probably is, to cite a word only associated with the value, or to observe that the value is not excluded."

SCHEMA_NEAREST = tool_schema({'listing': S_INT, 'quotes': S_STRS}, ['listing', 'quotes'])

FIG_RE = re.compile('(?<![^\\W_]|[.,])(\\d+(?:\\.\\d+)?) ?([^\\W\\d_]+)(?![^\\W_])')


# ======================================================================
# episode sub-records (defaults)


class Wants:

    def __init__(self):
        self.item = ''
        self.category = ''
        self.reqs = []
        self.budget = None
        self.brand = ''
        self.brand_wishes = []
        self.priority = None
        self.prefer = False
        self.named = []
        self.purposes = []
        self.options_n = 0
        self.reading = {}
        self.read_failed = False
        self.pair_entries = []
        self.pair_real = False
        self.set_aside = []
        self.pair_question = ''
        self.pair_fallback = False
        self.pair_repeat = False
        self.pair_chosen = False
        self.genuine_instruction = False
        self.told_to_ask = False
        self.invited = False
        self.line = []
        self.first_thoughts = []
        self.plan_lead = []
        self.trusted = set()
        self.late_hints = []
        self.priority_prop = ''
        self.hints = []
        self.change_turn = None


class Talk:

    def __init__(self):
        self.q_count = 0
        self.prop_q_count = 0
        self.use_texts = set()
        self.asked = []
        self.asked_recent = []
        self.ask_log = []
        self.needs_found = 0
        self.needs_expected = 1
        self.first_find_q = None
        self.met = set()
        self.use_asked = set()
        self.reask = []
        self.asked_twice = set()
        self.open_purpose = None
        self.use_shut = False
        self.use_drew_nothing = False
        self.use_drew_limit = False
        self.use_told = False
        self.use_answered = False
        self.plain_pending = False
        self.plain_asked = False
        self.answers = []
        self.repeated = set()
        self.measures = {}
        self.distance_units = set()
        self.units_sorted = set()
        self.set_off = []
        self.held_back = 0
        self.awaiting = False
        self.last_q = ''
        self.last_kind = None
        self.last_prop = None
        self.unanswered = []
        self.newly = []
        self.limit_lines = []
        self.superseded = {}
        self.last_reply = None
        self.resends = 0


class HuntLog:

    def __init__(self):
        self.shelf_reads = 0
        self.fresh_owed = 0
        self.queue = []
        self.sent = set()
        self.shelf_used = []
        self.pending_filters = []
        self.search_room = SEARCH_ROOM0
        self.rethinks = 0
        self.kin_done = set()
        self.probed = set()
        self.widened = False
        self.busy = 0
        self.open_room = OPEN_ROOM0


class Evidence:

    def __init__(self):
        self._cache = {}
        self._spell_cache = {}
        self.weighed = set()
        self.limit_reply = ''
        self.judge_room = JUDGE_ROOM0
        self.judged_shown = 0
        self.verdicts = {}
        self.vcount = 0
        self.stamp = None
        self.reading_stamp = None
        self.lenient = False
        self.names_marks = {}
        self.names_calls = 0
        self.same_calls = 0


class Picks:

    def __init__(self):
        self._fig_cache = {}
        self.pending = None
        self.owed_reaction = False
        self.probe = None
        self.rescued = set()
        self.moved_on = False
        self.swept = set()
        self.rank_fig = {}
        self.rank_unit = None
        self.rank_dir = None
        self.nofig_titles = set()
        self.fig_room = FIGURE_ROOM0
        self.fig_count = 0
        self.lost = set()
        self.lost_titles = set()
        self.market_lost = {}
        self.named_nearest = None
        self.noted_no_over = False
        self.nearest_memo = {}
        self.opened_state = None
        self.choice = None
        self.trust_first = False

# ====================================================================== episode record


class EpisodeState:
    """One episode: the two gateways plus a sub-record per concern. Stages receive it explicitly."""

    def __init__(self, problem_data):
        pd = decode_problem(problem_data)
        env = pd.get("environment") if isinstance(pd.get("environment"), dict) else {}
        view = env.get("policy_view") if isinstance(env.get("policy_view"), dict) else {}
        binding = dict(env.get("binding") or {}) if isinstance(env.get("binding"), dict) else {}
        request = str(view.get("query") or pd.get("query") or "")
        tools = offered_tools(view.get("tools"))
        steps = view.get("max_steps")
        max_turns = int(steps) if is_num(steps) and steps > 0 else DEFAULT_TURNS
        per_turn = view.get("max_calls_per_turn")
        per_turn = int(per_turn) if is_num(per_turn) else 1
        task_id = str(pd.get("problem_id") or pd.get("id") or "episode")
        client = ProxyClient(timeout=90, max_retries=2)
        self.desk = StoreGateway(client, binding, tools, max_turns, max(1, min(GROUP_MAX, per_turn)), task_id)
        self.brain = ModelGateway(client)
        self.desk.brain = self.brain
        self.need = Wants()
        self.need.request = request
        self.talk = Talk()
        self.hunt = HuntLog()
        self.proof = Evidence()
        self.pick = Picks()






# ======================================================================
# stage: RequestReader
# ======================================================================

def build_req(ep, prop, value, spell=None, alike=None):
    sp = [collapse(s) for s in spell or [] if is_text(s) and s.strip()][:6]
    al = [collapse(s) for s in alike or [] if is_text(s) and s.strip()][:6]
    v = inch_value(collapse(value))
    v = re.sub('(\\d)-([^\\W\\d_])', '\\1 \\2', v)
    p = collapse(prop)
    if re.fullmatch('\\d+(?:\\.\\d+)?', v) and 1 <= len(p) <= 3 and p.isalpha():
        v = v + ' ' + p
    filed = not has_digit(v) and (not is_colour_name(p)) and ('material' not in p.lower())
    mr = metric_reexpress(v)
    if mr and (not any((close_up(s).replace(' ', '') == mr for s in sp))):
        sp.append(mr)
    return {'prop': p, 'value': v, 'spell': sp, 'alike': al, 'filed': filed, 'stated': False, 'chosen': False}

def state_text(ep, reqs=None):
    reqs = reqs if reqs is not None else ep.need.reqs
    out = ["Shopper's request: " + ep.need.request]
    if ep.need.change_turn is not None:
        out.append('Things have changed since the request: where they disagree, the requirements and budget listed below are what hold now.')
    out.append('Product: ' + (ep.need.item or '-'))
    out.append('Requirements: ' + ('; '.join(('%s = %s' % (r['prop'], r['value']) for r in reqs)) or 'none'))
    out.append('Budget: ' + ('none' if ep.need.budget is None else fmt_num(ep.need.budget)))
    if ep.need.priority:
        out.append('Priority among suitable products: ' + ep.need.priority)
    return '\n'.join(out)

def value_is_use(ep, value, uses):
    vw = [w for w in words(value) if 4 <= len(w)]
    if not vw or has_digit(value):
        return False
    rq = lower(ep.need.request)
    rem = rq
    for u in uses:
        if u:
            rem = rem.replace(u, ' ')
    if rem == rq:
        return False
    uw = set()
    for u in uses:
        uw.update(words(u))
    rw = set(words(rem))
    for w in vw:
        if not any((same_root(w, x) for x in uw)):
            return False
        if any((same_root(w, x) for x in rw)):
            return False
    return True

def value_beside_purpose(ep, value, uses):
    lv = [w for w in words(value) if 4 <= len(w)]
    if not lv or has_digit(value) or (not uses):
        return None
    pw = {singular(w) for w in words(ep.need.item) if 3 <= len(w)}
    cand = None
    for s in split_sentences(ep.need.request):
        sw = words(s)
        if not all((w in sw for w in lv)):
            continue
        if has_digit(s) or {singular(w) for w in sw} & pw or all((len(content_words(s) & content_words(u)) < 2 for u in uses)):
            return None
        for c in split_clauses(s):
            lc = lower(c)
            toks = list(re.finditer('[^\\W_]+', lc))
            cw = [m.group(0) for m in toks]
            if not all((w in cw for w in lv)):
                continue
            ing = next((i for i, w in enumerate(cw) if w.endswith('ing') and 5 < len(w)), None)
            first = next((i for i, w in enumerate(cw) if lv[0] in w), None)
            if ing is None or first is None or first <= ing:
                return None
            cand = lc[toks[ing].start():].strip(' .,;:!?')
    return cand

def phrase_from(ep, toks, need=3):
    for j, w in enumerate(toks):
        if not (w in ARTICLES_POSS or (w.endswith('ing') and 5 < len(w))):
            continue
        ph = toks[j:]
        return ' '.join(ph) if need <= len(ph) else None
    return None

def clause_scan(ep):
    product = content_words(ep.need.item) | content_words(ep.need.category) | {singular(w) for w in words(ep.need.item) if 3 <= len(w)}
    taken = [content_words(r['value']) for r in ep.need.reqs] + [content_words(e) for e in ep.need.pair_entries]
    taken = [t for t in taken if t]
    prio = content_words(ep.need.priority or '')
    added = []

    def known():
        return ep.need.purposes + added

    def ok(ph):
        cw = content_words(ph)
        if not cw or cw & product:
            return False
        if any((len(cw & content_words(k)) >= 2 for k in known())):
            return False
        if any((cw >= t for t in taken)):
            return False
        return True
    for sent in split_sentences(ep.need.request):
        if len(known()) >= 2:
            break
        m = re.match("\\s*(?:since|because|as)\\s+(?:i\\s+am|i'm|we\\s+are|we're)\\s+([^,]{8,80}),", sent, re.I)
        if m:
            span = collapse(m.group(1))
            fw = words(span)
            if fw and fw[0].endswith('ing') and ok(span):
                added.append(lower(span))
                continue
        if has_digit(sent) or sent.rstrip().endswith('?'):
            continue
        for cl in split_clauses(sent):
            if len(known()) >= 2:
                break
            lc = lower(cl)
            if purchase_term(lc):
                continue
            ccw = content_words(lc)
            if any((len(ccw & content_words(k)) >= 2 or (content_words(k) and content_words(k) <= ccw) for k in known())):
                continue
            if any((ccw >= t for t in taken)):
                continue
            if len(ccw & prio) >= 2:
                continue
            toks = re.findall("[^\\W_]+(?:'[a-z]+)?", lc)
            if any((t in AGENT_VERBS for t in toks)):
                continue
            produced = False
            i = 0
            while len(toks) > i:
                w = toks[i]
                start = None
                if w in ('for', 'intended', 'suit', 'suits', 'fit', 'fits') or w.startswith('match') or w.startswith('follow'):
                    start = i + 1
                elif w in ('go', 'goes', 'going', 'compatible') and i + 1 < len(toks) and (toks[i + 1] == 'with'):
                    start = i + 2
                elif (w, '' if not i + 1 < len(toks) else toks[i + 1]) in (('based', 'on'), ('according', 'to')):
                    start = i + 2
                if start is None:
                    i = i + 1
                    continue
                ph = phrase_from(ep, toks[start:])
                i = i + 1
                if not ph:
                    continue
                if content_words(ph) & product:
                    continue
                if not any((within(ph, f) for f in added)):
                    if ok(ph):
                        added.append(ph)
                produced = True
                break
            if produced:
                continue
            m2 = re.match("\\s*(?:i\\s+am|i'm|we\\s+are|we're)\\s+([a-z]{3,}ing)\\s+(.+)", lc)
            if m2:
                fw = re.findall('[^\\W_]+', m2.group(2))
                for j in range(min(2, len(fw))):
                    if fw[j] not in ARTICLES_POSS:
                        continue
                    ph = fw[j:]
                    if 3 <= len(ph):
                        ph = ' '.join(ph)
                        if not content_words(ph) & product and (not any((within(ph, f) for f in added))) and ok(ph):
                            added.append(ph)
                    break
    for a in added:
        if 2 > len(ep.need.purposes):
            ep.need.purposes.append(a)

def told_to_ask_test(ep, text):
    t = lower(norm_quotes(text))
    return True if re.search('\\b(?:confirm|tell|ask|check|verify)\\b[^.!?]{0,24}?\\bme\\b', t) else ('let me know' in t)

def grounded(ep, prio, source):
    p = collapse(prio)
    cw = content_words(p)
    if not cw:
        return None
    sw = content_words(source)
    return (None if not sw >= cw else p) if any((w.startswith(MONEY_STEMS) for w in words(p))) else None if not cw & sw else p

def is_wish(ep, value):
    vw = [singular(w) for w in words(value)]
    if not vw:
        return False
    for e in ep.need.pair_entries:
        ew = {singular(w) for w in words(e)}
        if all((w in ew for w in vw)):
            return True
    return False

def read_request(ep):
    user = "The shopper's request, exactly as written:\n" + ep.need.request
    args = ep.brain.ask('plan_purchase', SYS_READ, user, SCHEMA_READ, budget=900, optional=False, desc="Store the purchase plan taken from the shopper's request.")

    def useful(a):
        if not is_map(a):
            return False
        for r in norm_list(a.get('requirements')):
            if is_map(r) and str(r.get('value') or '').strip():
                return True
        return False
    if not useful(args):
        a2 = ep.brain.ask('plan_purchase', SYS_READ, user, SCHEMA_READ, budget=700, second_only=True, optional=False, desc="Store the purchase plan taken from the shopper's request.")
        if useful(a2):
            if not is_map(args):
                args = a2
            else:
                for k, v in a2.items():
                    if v not in (None, '', [], 0):
                        args[k] = v
    if not is_map(args):
        args = {}
        ep.need.read_failed = True
    ep.need.reading = args
    ep.need.item = collapse('' if not is_text(args.get('product')) else args.get('product'))
    ep.need.category = collapse('' if not is_text(args.get('category')) else args.get('category'))
    purposes_raw = [collapse(p) for p in str_list(args.get('purposes')) if collapse(p)]
    uses = [lower(p) for p in purposes_raw]
    reqs = []
    for r in norm_list(args.get('requirements')):
        if not is_map(r):
            continue
        val = r.get('value')
        if val is None or not str(val).strip():
            continue
        rec = build_req(ep, str(r.get('property') or ''), str(val), norm_list(r.get('other_spellings')), norm_list(r.get('alike_words')))
        if purchase_term(rec['prop'] + ' ' + rec['value']):
            continue
        rec['stated'] = True
        reqs.append(rec)
    ep.need.reqs = reqs
    extra_purposes = []
    keep = []
    for r in ep.need.reqs:
        if value_is_use(ep, r['value'], uses):
            continue
        ph = value_beside_purpose(ep, r['value'], uses)
        if ph:
            extra_purposes.append(ph)
            continue
        keep.append(r)
    ep.need.reqs = keep
    b = money(args.get('budget'))
    if b is None:
        sums = re.findall('\\d{1,3}(?:,\\d{3})+\\.\\d{2}(?!\\d)|\\d+\\.\\d{2}(?!\\d)', ep.need.request)
        vals = [float(s.replace(',', '')) for s in sums]
        vals = [v for v in vals if 0 < v]
        b = None if not vals else max(vals)
    ep.need.budget = b
    br = args.get('brand')
    ep.need.brand = '' if not is_text(br) else collapse(br)
    ep.need.prefer = bool(re.search('\\bprefer', ep.need.request.lower())) and (not any(('prefer' in lower(r['prop']) for r in ep.need.reqs)))
    ep.need.named = []
    for m in re.finditer('(\\d{6,})::([A-Za-z0-9_\\-]+)', ep.need.request):
        lk = (m.group(1), m.group(2))
        if lk not in ep.need.named:
            ep.need.named.append(lk)
    pr = args.get('priority')
    ep.need.priority = None if not is_text(pr) else grounded(ep, pr, ep.need.request)
    if ep.need.priority:
        pn = set(name_words(ep.need.priority))
        pw = {w for w in pn if w not in ('a', 'an', 'the')}
        keep = []
        for r in ep.need.reqs:
            vn = [w for w in name_words(r['value']) if w not in ('a', 'an', 'the')]
            if not has_digit(r['value']) and vn and all((w in pw for w in vn)) and set(name_words(r['prop'])) & pn:
                continue
            keep.append(r)
        ep.need.reqs = keep
    ep.need.pair_entries = [collapse(e) for e in str_list(args.get('doubted_pair')) if collapse(e)][:2]
    purposes = purposes_raw + [p for p in extra_purposes]
    purposes = purposes[:3]
    ded = []
    for i, p in enumerate(purposes):
        drop = False
        for j, q in enumerate(purposes):
            if i == j:
                continue
            if within(p, q):
                if not within(q, p):
                    drop = True
                elif i > j:
                    drop = True
            if drop:
                break
        if not drop:
            ded.append(p)
    ep.need.purposes = merge_by_sentence(ep, ded)
    try:
        n = args.get('options_to_inspect')
        n = 0 if not (is_num(n) and float(n) == int(n)) else int(n)
    except Exception:
        n = 0
    ep.need.options_n = max(0, min(8, n))
    handle_ask_instruction(ep, args.get('ask_instruction'))
    if 2 > len(ep.need.purposes):
        clause_scan(ep)
    handle_pair(ep)
    ep.need.invited = bool(ep.need.genuine_instruction) and (not ep.need.purposes)
    ep.talk.needs_expected = max(1, min(2, len(ep.need.purposes)))
    queue_value_searches(ep, front=False)
    add_searches(ep, str_list(args.get('searches')), front=False)
    if ep.need.priority:
        add_searches(ep, str_list(args.get('priority_searches'))[:4], front=False)
    if not ep.hunt.queue:
        add_searches(ep, [' '.join(ep.need.request.split()[:5])], front=False)
    plan_ops = [plain_property(o) for o in norm_list(args.get('open_properties')) if is_text(o)]
    plan_hints = [str(h) if is_text(h) else '' for h in norm_list(args.get('purpose_hints'))]
    if purposes_raw and len(plan_hints) > len(purposes_raw) and (not any(';' in h for h in plan_hints)):
        # one entry per property: three per use in order, or all of them for a single use
        if len(plan_hints) == 3 * len(purposes_raw):
            plan_hints = ['; '.join(plan_hints[3 * i:3 * i + 3]) for i in range(len(purposes_raw))]
        elif len(purposes_raw) == 1:
            plan_hints = ['; '.join(plan_hints)]
    hint_of = {lower(p): plan_hints[i] for i, p in enumerate(purposes_raw) if i < len(plan_hints)}
    raw_hints = [hint_of.get(lower(p)) or next((h for q, h in hint_of.items() if q and lower(p).startswith(q)), '') for p in ep.need.purposes]
    if ep.need.purposes and (not any(h.strip() for h in raw_hints)):
        # the plan left the hints out: one small call for them
        user = "The shopper's request:\n%s\n\nUses:\n%s" % (ep.need.request, '\n'.join('%d. %s' % (i + 1, p) for i, p in enumerate(ep.need.purposes)))
        ha = ep.brain.ask('use_hints', SYS_HINT, user, SCHEMA_HINT, budget=150, desc='The property each use points at.')
        raw_hints = [str(h) if is_text(h) else '' for h in str_list(None if not is_map(ha) else ha.get('hints'))][:len(ep.need.purposes)]
    pp = args.get('priority_property')
    ep.need.priority_prop = plain_property(pp) if is_text(pp) and pp.strip() and ep.need.priority else ''
    per_use = [[plain_property(x) for x in h.split(';') if x.strip()][:3] for h in raw_hints]
    if any(is_colour_name(r['prop']) for r in ep.need.reqs):
        per_use = [['material' if is_colour_name(x) else x for x in hs] for hs in per_use]
    per_use = [[x for x in hs if x and not is_priority_property(ep, x)] for hs in per_use]
    kinds = [lower(k) if is_text(k) else '' for k in norm_list(args.get('use_kinds'))]
    kind_of = {lower(p): kinds[i] for i, p in enumerate(purposes_raw) if i < len(kinds)}
    use_kind = [kind_of.get(lower(p)) or next((k for q, k in kind_of.items() if q and lower(p).startswith(q)), '') for p in ep.need.purposes]
    colour_stated = any((is_colour_name(r['prop']) for r in ep.need.reqs))
    for i, hs in enumerate(per_use):
        kind = use_kind[i] if i < len(use_kind) else ''
        if 'look' in kind and (not colour_stated):
            # a present, a taste, matching or a list: the colour leads
            per_use[i] = ['colour'] + [x for x in hs if not is_colour_name(x)][:2]
        elif 'look' in kind and (not any(('material' in lower(r['prop']) for r in ep.need.reqs))):
            # the colour is stated: the material leads
            per_use[i] = ['material'] + [x for x in hs if 'material' not in lower(x)][:2]
        elif 'amount' in kind and (not count_known(ep)) and (not is_priority_property(ep, 'piece count')):
            # stocking up or shipping: the piece count leads, then the other amounts in the plan's order
            per_use[i] = ['piece count'] + [x for x in hs if not is_count_name(x)][:2]
        elif 'fit' in kind and (not any(('length' in lower(r['prop']) for r in ep.need.reqs))) and (not is_priority_property(ep, 'length')):
            # a measured space: the length leads (the current Readers tell it only when it is named)
            per_use[i] = ['length'] + [x for x in hs if 'length' not in lower(x)][:2]
        elif 'power' in kind and (not any(('volt' in lower(r['prop']) for r in ep.need.reqs))):
            # chargers, sockets or equipment already owned: the voltage leads
            per_use[i] = ['voltage'] + [x for x in hs if 'volt' not in lower(x)][:2]
    ep.need.hints = [hs[0] if hs else '' for hs in per_use]
    hint_line = [hs[0] for hs in per_use if hs]
    late = []
    for i, hs in enumerate(per_use):
        (hint_line if i < len(use_kind) and 'amount' in use_kind[i] else late).extend(hs[1:])
    if not hint_line and plan_ops and (not is_colour_name(plan_ops[0])) and (not is_priority_property(ep, plan_ops[0])):
        hint_line = [plan_ops[0]]
    ep.need.trusted = set(hint_line)
    ep.need.late_hints = [h for h in late if h not in ep.need.trusted]
    admit_names(ep, hint_line)
    admit_names(ep, ['colour'] + plan_ops)
    admit_names(ep, ep.need.late_hints)
    ep.need.plan_lead = [n for n in ep.need.line if n in ep.need.trusted]
    ep.need.first_thoughts = list(ep.need.line[:4])

def merge_by_sentence(ep, purposes):
    """A purpose that only describes an earlier one (a relative clause in the same clause of the request, as in
    'a present for an uncle, who collects old maps') is not a purpose of its own. Purposes joined by other words
    ('..., as part of a party for ...') stay two."""
    clauses = [content_words(c) for x in split_sentences(ep.need.request) for c in split_clauses(x)]
    home = []
    for p in purposes:
        cw = content_words(p)
        best = max(range(len(clauses)), key=lambda i: len(cw & clauses[i]), default=None) if cw else None
        home.append(best if best is not None and len(cw & clauses[best]) >= max(1, len(cw) // 2) else None)
    out = []
    for i, p in enumerate(purposes):
        if home[i] is not None and any(home[j] == home[i] for j in range(i)) and relative_part(ep, p, [purposes[j] for j in range(i) if home[j] == home[i]]):
            continue
        if out and continues(ep, out[-1], p):
            out[-1] = out[-1] + ' for ' + p
            continue
        out.append(p)
    return out

def continues(ep, first, second):
    """Whether the request writes the second purpose straight after the first, joined only by 'for' or 'to'
    (the recipient of a present, the person something is for): then the two are one purpose."""
    rq = ' '.join(words(norm_quotes(ep.need.request)))
    a, b = ' '.join(words(first)), ' '.join(words(second))
    if not a or not b:
        return False
    i = rq.find(a)
    if i < 0:
        return False
    rest = rq[i + len(a):].split()
    k = 0
    while k < len(rest) and k < 2 and rest[k] in ('for', 'to'):
        k += 1
    return 0 < k and ' '.join(rest[k:]).startswith(b)

def relative_part(ep, p, earlier=()):
    """Whether the purpose text is introduced by a relative word, in itself or where the request says it."""
    pw = words(p)
    if any(w in RELATIVE_WORDS or w == 'where' for w in pw[:3]):
        return True
    rq = lower(norm_quotes(ep.need.request))
    seen = set()
    for e in earlier:
        seen.update(words(e))
    for w in pw:
        if len(w) < 4 or w in seen or w in CONTENT_STOP:
            continue
        m = re.search('\\b' + re.escape(w) + '\\b', rq)
        if not m:
            continue
        before = rq[max(0, m.start() - 24):m.start()]
        return bool(re.search('\\b(?:who|whom|whose|which|where|that)\\b[^,.;]*$', before))
    return False

def is_priority_property(ep, name):
    """Whether a property name is the one the shopper's priority ranks by (asking it is wasted)."""
    if not ep.need.priority:
        return False
    nw = set(name_words(name))
    if not nw:
        return False
    if is_count_name(name) and (not ep.need.priority_prop) and re.search('\\b(?:pieces|pcs|number|count|quantity)\\b', lower(ep.need.priority)):
        return True
    if ep.need.priority_prop:
        pw = set(name_words(ep.need.priority_prop))
        return bool(pw) and (nw <= pw or pw <= nw)
    return nw <= set(name_words(ep.need.priority))

def plain_property(name):
    """A property name as a shopper says it: 'how many pieces' is the piece count, a bare 'piece' too."""
    n = ' '.join(words(str(name or '').replace('_', ' ')))
    m = re.match('(?:how many|number of|no of|count of|quantity of) (.+)', n)
    if m:
        n = singular(m.group(1).split()[-1]) + ' count'
    if len(n.split()) == 1 and (is_piece_unit(n) or singular(n) == 'piece'):
        n = 'piece count'
    return n

def handle_ask_instruction(ep, raw):
    ep.need.genuine_instruction = False
    ep.need.told_to_ask = told_to_ask_test(ep, ep.need.request)
    if not is_text(raw):
        return
    q = collapse(norm_quotes(raw)).strip(' ."\'')
    if not q:
        return
    qw = words(q)
    longw = [w for w in qw if 4 <= len(w)]
    pwords = set()
    for p in ep.need.purposes:
        pwords.update(words(p))
    npw = sum((1 for w in longw if any((same_root(w, x) for x in pwords))))
    genuine = 2 <= len(qw) and lower(q) in lower(norm_quotes(ep.need.request)) and (qw[0] not in RELATIVE_WORDS)
    if genuine:
        for p in ep.need.purposes:
            if not (within(q, p) or within(p, q)):
                continue
            genuine = False
            break
    if genuine and longw and (npw >= len(longw) / 2.0):
        genuine = False
    if genuine and 2 > len(ep.need.purposes) and (not told_to_ask_test(ep, q)) and (not purchase_term(q)):
        qcw = content_words(q)
        ok = True
        for e in ep.need.pair_entries:
            ec = content_words(e)
            if ec and qcw >= ec:
                ok = False
        for r in ep.need.reqs:
            rc = content_words(r['value'])
            if rc and qcw >= rc:
                ok = False
        if ok:
            ph = phrase_from(ep, re.findall('[^\\W_]+', lower(q)))
            if ph:
                ep.need.purposes.append(ph)
                genuine = False
    ep.need.genuine_instruction = genuine

def handle_pair(ep):
    ents = ep.need.pair_entries
    ep.need.pair_real = False
    if len(ents) != 2:
        ep.need.pair_entries = []
        return
    rw = set(words(ep.need.request))
    voiced = True
    for e in ents:
        ew = [w for w in words(e) if w not in PAIR_FUNC]
        if not ew:
            voiced = False
            break
        inn = [w for w in ew if w in rw]
        if len(inn) < len(ew) / 2.0:
            voiced = False
            break
        if any((3 <= len(w) or w[:1].isdigit() for w in inn)):
            continue
        voiced = False
        break
    prod = content_words(ep.need.item) | content_words(ep.need.category)
    c1, c2 = (content_words(ents[0]), content_words(ents[1]))
    mistaken = bool(c1) and bool(c2) and (c1 | c2 <= prod)
    for c in (c1, c2):
        for p in ep.need.purposes:
            if c & content_words(p):
                mistaken = True
        if len(c & content_words(ep.need.priority or '')) >= 2:
            mistaken = True
    total = sum((len(words(e)) for e in ents))
    if not (voiced and 16 >= total and (not mistaken)):
        ep.need.pair_entries = []
        return
    ep.need.pair_real = True
    joined = lower(' '.join(ents))
    keep = []
    for r in ep.need.reqs:
        if not (lower(r['value']) and lower(r['value']) in joined):
            keep.append(r)
        else:
            ep.need.set_aside.append(r)
    ep.need.reqs = keep
    ep.need.pair_fallback = True
    if ep.need.brand and all((w in set(words(joined)) for w in words(ep.need.brand))):
        ep.need.brand = ''
    ep.need.pair_question = '%s and %s, which single one of these two is more important to you?' % (ents[0], ents[1])



# ======================================================================
# stage: Clarifier
# ======================================================================

def item_name(ep):
    it = ep.need.item
    return 'the ' + it if it and len(it.split()) <= 3 and (not re.search('[&/,+]', it)) and (not re.search('\\b(?:and|or)\\b', it.lower())) else 'it'

def use_question(ep, i):
    sb = say_back(ep.need.purposes[i])
    hint = ep.need.hints[i] if i < len(ep.need.hints) else ''
    if hint and (not is_colour_name(hint)) and is_open_name(ep, hint):
        if hint not in ep.talk.asked:
            ep.talk.asked.append(hint)
            ep.talk.asked_recent.append(hint)
        ep.need.line = [n for n in ep.need.line if set(name_words(n)) != set(name_words(hint))]
        ep.talk.last_prop = hint
        return 'You want %s for %s. Which %s must it have for that use?' % (item_name(ep), sb, singular_last(hint))
    return 'You want %s for %s. What do you need it to have when you use it that way?' % (item_name(ep), sb)

def reask_question(ep, i):
    sb = say_back(ep.need.purposes[i])
    return 'For %s, what is the one single thing you need %s to have for that use?' % (sb, item_name(ep))

def known_props(ep):
    return [set(name_words(r['prop'])) for r in ep.need.reqs + ep.need.set_aside if name_words(r['prop'])]

def admit_names(ep, names, into=None):
    line = into if into is not None else ep.need.line
    batch = []
    known = known_props(ep)
    asked = [set(name_words(a)) for a in ep.talk.asked]
    inl = [set(name_words(x)) for x in line]
    for nm in names:
        if not is_text(nm):
            continue
        n = lower(nm.replace('_', ' '))
        if re.search('[&/,+]', n) or re.search('\\b(?:and|or)\\b', n):
            continue
        ws = words(n)
        if not ws or 4 < len(ws):
            continue
        n = ' '.join(ws)
        if purchase_term(n) or 'brand' in ws:
            continue
        if is_colour_name(n) and (any(is_colour_name(a) for a in ep.talk.asked) or any(is_colour_name(x) for x in line) or any(is_colour_name(b) for b in batch)):
            continue
        cw = content_words(n)
        if any((len(cw & content_words(p)) >= 2 for p in ep.need.purposes)):
            continue
        if is_priority_property(ep, n):
            continue
        nw = set(name_words(n))
        if not nw:
            continue
        core = nw - {'type'} or nw
        if any((core == (a - {'type'} or a) for a in asked)) or any((core == (x - {'type'} or x) for x in inl)) or any((core == (set(name_words(b)) - {'type'} or set(name_words(b))) for b in batch)):
            continue
        if any((k >= nw or k <= nw for k in known)):
            continue
        placed = False
        if 2 <= len(ws):
            for j, b in enumerate(batch):
                bw = set(name_words(b))
                if not (len(b.split()) >= 2 and (bw > nw or nw > bw)):
                    continue
                batch.insert(j + 1, n)
                placed = True
                break
        if not placed:
            batch.append(n)
    line.extend(batch)
    return line

def is_count_name(n):
    """A property that counts the pieces: 'piece count', 'sachet count', 'quantity', 'number of rolls'."""
    ws = words(str(n or '').replace('_', ' '))
    return bool(ws) and (singular(ws[-1]) in ('count', 'quantity') or is_piece_unit(ws[-1]) or ws[0] == 'number')

def count_known(ep):
    return any((is_count_name(r['prop']) or any((is_piece_unit(u) for _, u, _ in fwu(r['value']))) for r in ep.need.reqs))

def is_open_name(ep, n):
    nw = set(name_words(n))
    if not nw:
        return False
    if is_count_name(n) and count_known(ep):
        return False
    return False if any((nw == set(name_words(a)) for a in ep.talk.asked)) else all((not (nw == k or k >= nw or k <= nw) for k in known_props(ep)))

def open_names(ep):
    return [n for n in ep.need.line if is_open_name(ep, n)]

def next_property(ep, peek=False):
    opens = open_names(ep)
    if peek:
        return None if not opens else opens[0]
    if not opens:
        ep.need.line = []
        return None
    n = opens[0]
    ep.need.line = opens[1:]
    ep.talk.asked.append(n)
    ep.talk.asked_recent.append(n)
    return n

def ranked_labels(ep, pages):
    cnt = {}
    for pg in pages:
        for lab, val in pg['facts']:
            c = cnt.setdefault(lab, {})
            for e in entries_of(val)[:4]:
                c[e] = c.get(e, 0) + 1
    labs = sorted(cnt, key=lambda l: (1 if not 2 <= len(cnt[l]) else 0, -sum(cnt[l].values()), l))
    return [(l, cnt[l]) for l in labs[:14]]

def label_name(ep, name):
    if not name or is_colour_name(name):
        return name
    pages = [pg for pg in ep.desk.pages.values() if on_shelf(ep, pg)] or list(ep.desk.pages.values())
    ranked = ranked_labels(ep, pages)
    nw = set(name_words(name))
    for lab, _ in ranked:
        if set(name_words(lab)) == nw:
            return name
    for lab, c in ranked:
        lw = set(name_words(lab))
        if not lw > nw:
            continue
        if len(words(lab.replace('_', ' '))) > 4:
            continue
        if head_word_of(lab) in nw:
            continue
        if sum((1 for e in c if has_digit(e))) >= len(c) / 2.0:
            continue
        return ' '.join(lab.replace('_', ' ').split()).lower()
    return name

def property_question(ep, name):
    nm = singular_last(label_name(ep, name))
    if nm != name and nm not in ep.talk.asked:
        ep.talk.asked.append(nm)
    return 'What %s do you need?' % nm

def use_due(ep):
    if ep.talk.use_shut:
        return False
    for i in range(purpose_span(ep)):
        if not say_back(ep.need.purposes[i]):
            continue
        if (i not in ep.talk.met or i in ep.talk.reask) and (i not in ep.talk.use_asked or i in ep.talk.reask):
            return True
    return False

def purpose_span(ep):
    return min(3, len(ep.need.purposes)) if 2 <= ep.talk.needs_found and 3 <= len(ep.need.purposes) else min(2, len(ep.need.purposes))

def keep_asking(ep):
    if ep.need.pair_chosen and ep.talk.needs_found == 0 and (ep.talk.q_count - len(ep.talk.use_texts) > 4):
        return False
    if 1 <= ep.talk.needs_found and ep.talk.use_asked and (not ep.talk.use_drew_nothing) and (2 <= ep.talk.prop_q_count) and (not use_due(ep)):
        return False
    extra = EXTRA_AFTER_FIND + (1 if 2 <= len(ep.need.purposes) else 0)
    if 1 <= ep.talk.needs_found and ep.talk.use_drew_nothing and ep.talk.first_find_q is not None and (ep.talk.q_count - ep.talk.first_find_q >= extra):
        return False
    if ep.talk.needs_expected <= ep.talk.needs_found:
        return False
    if QUESTION_LIMIT <= ep.talk.q_count or not ep.desk.tool_ok('message') or ep.desk.over:
        return False
    if ep.desk.turns_left() <= QUESTION_FREE_TURNS or ep.desk.late():
        return False
    return False if any((lk != ep.pick.probe for lk in ep.desk.cart)) else True

def ordinary_question(ep):
    if ep.talk.prop_q_count < PROPS_BEFORE_USE and ep.need.purposes and (not ep.need.pair_real) and (not ep.talk.use_asked):
        # the opener names a property: the purpose's hint, else colour (the current Readers tell a named property
        # and answer the bare use question with the budget line); the use question follows when that fails
        name = next_property(ep)
        if name:
            ep.talk.open_purpose = None
            ep.talk.prop_q_count = ep.talk.prop_q_count + 1
            ep.talk.last_prop = name
            return (property_question(ep, name), 'prop')
    if ep.talk.use_drew_nothing and ep.talk.needs_found == 0 and (not ep.need.pair_chosen) and use_due(ep):
        nxt = next_property(ep, peek=True)
        if nxt and is_colour_name(nxt) and (not any((is_colour_name(a) for a in ep.talk.asked))):
            next_property(ep)
            ep.talk.open_purpose = None
            ep.talk.prop_q_count = ep.talk.prop_q_count + 1
            ep.talk.last_prop = nxt
            return (property_question(ep, nxt), 'prop')
    if not ep.talk.use_shut:
        for i in range(purpose_span(ep)):
            if i in ep.talk.met or not say_back(ep.need.purposes[i]) or i in ep.talk.use_asked:
                continue
            q = use_question(ep, i)
            ep.talk.use_asked.add(i)
            ep.talk.open_purpose = i
            ep.talk.use_texts.add(q)
            return (q, 'use1')
        for i in range(purpose_span(ep)):
            if i not in ep.talk.reask or not say_back(ep.need.purposes[i]):
                continue
            q = reask_question(ep, i)
            ep.talk.use_asked.add(i)
            ep.talk.reask.remove(i)
            ep.talk.asked_twice.add(i)
            ep.talk.open_purpose = i
            ep.talk.use_texts.add(q)
            return (q, 'use2')
    name = next_property(ep)
    ep.talk.open_purpose = None
    if name:
        ep.talk.prop_q_count = ep.talk.prop_q_count + 1
        ep.talk.last_prop = name
        return (property_question(ep, name), 'prop')
    return None

def choose_question(ep):
    if not ep.desk.pages and ep.desk.rows and (2 > ep.talk.held_back):
        ep.talk.held_back = ep.talk.held_back + 1
        return 'WAIT'
    if ep.talk.plain_pending:
        ep.talk.plain_pending = False
        return (PLAIN_Q, 'plain')
    if ep.talk.needs_found == 0 and (not ep.talk.plain_asked) and (not ep.talk.use_answered) and (not ep.need.purposes) and (ep.talk.q_count >= QUESTION_LIMIT - 1):
        return (PLAIN_Q, 'plain')
    q = ordinary_question(ep)
    if q:
        return q
    if ep.desk.pages:
        read_shelf(ep)
        q = ordinary_question(ep)
        if q:
            return q
    if ep.desk.pages and ep.talk.needs_found == 0 and (not ep.talk.plain_asked) and (not ep.talk.use_answered) and (not ep.need.purposes):
        return (PLAIN_Q, 'plain')
    return None if ep.desk.pages or not ep.desk.rows else 'WAIT'

def put_question(ep, q):
    text, kind = q
    text = text[:MSG_LEN]
    ep.talk.last_q = text
    ep.talk.last_kind = kind
    if kind == 'plain':
        ep.talk.plain_asked = True
    ep.talk.q_count = ep.talk.q_count + 1
    ep.talk.awaiting = True
    return ('message', {'content': text})

def log_ask(ep, outcome):
    ep.talk.ask_log.append((ep.talk.last_q, outcome))

def book_answer(ep, line, given, spoke_else, which, nothing, limit_reply=False, chose=False):
    q = ep.talk.last_q
    kind = ep.talk.last_kind
    is_use = q in ep.talk.use_texts
    P = ep.talk.open_purpose
    if line and line in ep.talk.answers:
        log_ask(ep, 'repeated earlier answer')
        ep.talk.use_answered = True
        if is_use and P is not None and (P not in ep.talk.met) and (P not in ep.talk.asked_twice) and (P not in ep.talk.reask):
            ep.talk.reask.append(P)
        return
    if 1 <= given and (not spoke_else):
        ep.talk.answers.append(line)
        if is_use:
            ep.talk.use_told = True
        if kind == 'plain':
            ep.talk.use_answered = True
        openp = [i for i in range(purpose_span(ep)) if i not in ep.talk.met]
        credited = None
        if openp:
            lc = content_words(line)
            scores = [(len(lc & content_words(ep.need.purposes[i])), i) for i in openp]
            best = max((s for s, _ in scores))
            if not 0 < best:
                credited = openp[0] if P not in openp else P
            else:
                tops = [i for s, i in scores if s == best]
                credited = tops[0] if P not in tops else P
        if is_use and P is not None and (len(ep.need.purposes) > P) and content_words(ep.need.purposes[P]) and (P not in ep.talk.asked_twice):
            pc = content_words(ep.need.purposes[P])
            lc = content_words(line)
            ll = lower(line)
            explains = ll.startswith('as ') or bool(re.search('\\b(?:because|since|given)\\b', ll))
            other60 = False
            for j in range(len(ep.need.purposes)):
                if j == P:
                    continue
                oc = content_words(ep.need.purposes[j])
                if oc and len(oc & lc) >= 0.6 * len(oc):
                    other60 = True
            if (explains or other60) and len(pc & lc) < 0.6 * len(pc):
                if P not in ep.talk.reask:
                    ep.talk.reask.append(P)
                ep.talk.needs_expected = max(ep.talk.needs_expected, 2)
                if credited == P:
                    credited = None
        choice = kind == 'pair' and chose
        if kind == 'pair' and (not choice) and (not ep.need.pair_repeat) and (not ep.need.pair_chosen):
            ep.need.pair_repeat = True
        if credited is not None and (not choice):
            ep.talk.met.add(credited)
        log_ask(ep, line[:160])
        if choice:
            ep.need.pair_chosen = True
        else:
            ep.talk.needs_found = ep.talk.needs_found + 1
            if 2 <= ep.talk.needs_found and 3 <= len(ep.need.purposes):
                ep.talk.needs_expected = max(ep.talk.needs_expected, 3)
            if ep.talk.first_find_q is None:
                ep.talk.first_find_q = ep.talk.q_count
        return
    if is_use and line and (not spoke_else):
        ep.talk.use_drew_nothing = True
        ep.talk.use_drew_limit = bool(limit_reply)
        if nothing and (not has_digit(line)):
            ep.talk.use_shut = True
        if limit_reply and (not ep.talk.use_told):
            ep.talk.use_shut = True
        if limit_reply and kind == 'use1' and ep.talk.use_told and (not ep.talk.use_shut):
            for i in range(purpose_span(ep)):
                if not (i in ep.talk.met and i in ep.talk.use_asked and (i not in ep.talk.asked_twice) and (i != P)):
                    continue
                if i not in ep.talk.reask:
                    ep.talk.reask.append(i)
                break
        if ep.need.told_to_ask and (not ep.talk.plain_asked) and (ep.talk.needs_found == 0):
            ep.talk.plain_pending = True
        log_ask(ep, 'no requirement')
        return
    rkey = q if kind != 'prop' else ep.talk.last_prop
    if spoke_else and rkey not in ep.talk.repeated:
        ep.talk.repeated.add(rkey)
        if kind == 'prop':
            if ep.talk.last_prop in ep.talk.asked:
                ep.talk.asked.remove(ep.talk.last_prop)
            ep.need.line.insert(0, ep.talk.last_prop)
        elif kind == 'plain':
            ep.talk.plain_pending = True
            ep.talk.plain_asked = False
        elif is_use:
            for i, p in enumerate(ep.need.purposes):
                sb = say_back(p)
                if sb and sb in q:
                    ep.talk.use_asked.discard(i)
        return
    log_ask(ep, 'not answered' if not line else 'no requirement')
    if line and kind == 'plain':
        ep.talk.use_answered = True

def shelf_units(ep):
    key = ('su', ep.desk.page_gen, shelf_key(ep), len(ep.need.reqs), len(ep.need.set_aside))
    c = ep.proof._cache.get(key)
    if c is not None:
        return c
    known = set()
    for r in ep.need.reqs + ep.need.set_aside:
        for s in [r['value']] + list(r.get('spell') or []):
            for _, u, _ in fwu(s):
                known.add(u)
    use = {}
    figs = {}
    for pg in shelf_pages(ep):
        text = lower(pg['title'] + ' ' + ' '.join((v['options'] for v in pg['variants'].values())))
        for m in re.finditer('(?<![^\\W_]|\\.)(\\d+(?:\\.\\d+)?) ?([^\\W\\d_]{1,10})(?![^\\W\\d_])', text):
            u = unit_form(m.group(2))
            use.setdefault(u, set()).add(pg['pid'])
            figs.setdefault(u, set()).add(float(m.group(1)))
    out = []
    for u in use:
        if any((same_unit(u, k) for k in known)):
            continue
        if 3 <= len(use[u]) and 2 <= len(figs[u]):
            out.append((u, len(use[u]), len(figs[u])))
    out.sort(key=lambda x: (-x[1], x[0]))
    out = out[:8]
    ep.proof._cache[key] = out
    return out

def unit_snippets(ep, u, n=3):
    out = []
    for pg in shelf_pages(ep):
        text = lower(pg['title'] + ' | ' + ' | '.join((v['options'] for v in pg['variants'].values())))
        for m in re.finditer('(?<![^\\W_]|\\.)(\\d+(?:\\.\\d+)?) ?([^\\W\\d_]{1,10})(?![^\\W\\d_])', text):
            if unit_form(m.group(2)) != u:
                continue
            out.append(text[max(0, m.start() - 12):m.end() + 12])
            break
        if n <= len(out):
            break
    return out

def read_shelf(ep):
    if not ep.desk.pages or not ep.brain.spend_ok() or 4 <= ep.hunt.shelf_reads:
        return
    if 1 <= ep.hunt.shelf_reads and len(open_names(ep)) >= 4:
        return
    ep.hunt.shelf_reads = ep.hunt.shelf_reads + 1
    judge(ep)
    spages = shelf_pages(ep)
    order = [lk for lk, _ in sorted(ep.proof.verdicts.items(), key=lambda x: x[1]['order'])]
    shown = []
    seenk = set()
    for lk in order:
        if 12 <= len(shown):
            break
        if not (fits_words(ep, lk) and affordable(ep, lk)):
            continue
        pg = ep.desk.pages[lk[0]]
        k = (lower(pg['title']), lower(pg['variants'][lk[1]]['options']))
        if k in seenk:
            continue
        seenk.add(k)
        shown.append(lk)
    for lk in order:
        if 4 <= len(shown):
            break
        v = ep.proof.verdicts[lk]
        if not (v['kind'] and (not fits_words(ep, lk))):
            continue
        pg = ep.desk.pages[lk[0]]
        k = (lower(pg['title']), lower(pg['variants'][lk[1]]['options']))
        if k in seenk:
            continue
        seenk.add(k)
        shown.append(lk)
    units = shelf_units(ep)
    rl = ranked_labels(ep, spages)
    parts = [state_text(ep)]
    parts.append('Purposes: ' + ('none' if not ep.need.purposes else '; '.join(ep.need.purposes)))
    if ep.talk.ask_log:
        parts.append('Questions asked so far and what came of them:\n' + '\n'.join(('- %s -> %s' % (q, o) for q, o in ep.talk.ask_log)))
    parts.append('Ideas from before any listing was read: ' + ('none' if not ep.need.line else ', '.join(ep.need.line)))
    if shown:
        parts.append('Listings that already fit (or are the right kind):\n' + '\n'.join((card(ep, i + 1, lk) for i, lk in enumerate(shown))))
    lab_lines = []
    for lab, c in rl:
        common = sorted(c.items(), key=lambda x: (-x[1], x[0]))[:5]
        lab_lines.append('%s (%d entries): %s' % (lab, sum(c.values()), ', '.join((e[:24] for e, _ in common))))
    parts.append('Fact labels on the %d listings read from this shelf:\n%s' % (len(spages), '\n'.join(lab_lines) or 'none'))
    parts.append('Amounts by unit:\n' + ('\n'.join(('%s: used by %d listings, %d different figures' % u for u in units)) or 'none'))
    a = ep.brain.ask('pick_properties', SYS_SHELF, '\n\n'.join(parts), SCHEMA_SHELF, budget=300, desc='Which properties to ask about next, plus the quantity each unit measures.')
    props = []
    meas = []
    if is_map(a):
        pr = a.get('properties')
        if is_text(pr):
            pr = [x for x in re.split('[\\n;,]', pr) if x.strip()]
        if is_list(pr):
            props = [x.strip() for x in pr if is_text(x) and x.strip()][:8]
        ms = a.get('measures')
        if is_list(ms):
            meas = [x for x in ms if is_text(x)]
    shown_units = {u for u, _, _ in units}
    pairs = []
    for m in meas:
        if ':' not in m:
            continue
        up, mp = m.split(':', 1)
        mu = re.search('[^\\W\\d_]+', up)
        if not mu:
            continue
        unit = unit_form(mu.group(0))
        measure = ' '.join(words(mp))
        pairs.append((unit, measure))
    to_sort = [u for u, mm in pairs if mm and mm != 'none']
    sort_distance_units(ep, to_sort, shown_units)
    measures = []
    for unit, measure in pairs:
        if unit in ep.talk.distance_units and measure and (measure != 'none'):
            measure = 'length'
        if unit not in shown_units or not measure or measure == 'none':
            continue
        measure = plain_property(measure)
        mw = measure.split()
        if not mw or mw[0] == 'how' or 3 < len(mw):
            continue
        ep.talk.measures[measure] = unit
        if measure not in measures:
            measures.append(measure)
    if not props and (not measures):
        return
    first = [n for n in ep.need.line if n in ep.need.first_thoughts]
    colour = [n for n in first if is_colour_name(n)]
    lead = [n for n in ep.need.plan_lead if n in ep.need.line] + [p for p in props[:1] if not is_colour_name(p)]
    filed = []
    if ep.hunt.shelf_reads == 1:
        n_pages = len(spages)
        for p in props:
            pw = set(name_words(p))
            for lab, c in rl:
                lw = set(name_words(lab))
                carried = sum((1 for pg in spages if any((l2 == lab for l2, _ in pg['facts']))))
                if not (carried * 3 >= n_pages and 2 <= len(c) and pw and (lw >= pw or pw >= lw)):
                    continue
                filed.append(p)
                break
    rest = [p for p in props if p not in filed]
    mixed = []
    for i in range(max(3, len(rest))):
        if 3 > i and len(measures) > i:
            mixed.append(measures[i])
        if len(rest) > i:
            mixed.append(rest[i])
    new = []
    admit_names(ep, lead, into=new)
    new += colour
    admit_names(ep, [n for n in first + props if 'material' in n], into=new)
    admit_names(ep, filed, into=new)
    admit_names(ep, [n for n in ep.need.late_hints if n in ep.need.line], into=new)
    admit_names(ep, [n for n in first + props if n.startswith('type of')], into=new)
    admit_names(ep, measures, into=new)
    admit_names(ep, rest[:4], into=new)
    admit_names(ep, [n for n in first if not is_colour_name(n)], into=new)
    admit_names(ep, rest[4:], into=new)
    ep.need.line = new
    set_aside_step(ep)
    purpose_move(ep)

def sort_distance_units(ep, units, shown_units):
    todo = []
    for u in units:
        if u in shown_units and u not in ep.talk.units_sorted and (u not in todo):
            todo.append(u)
    if not todo or not ep.brain.spend_ok():
        return
    for u in todo:
        ep.talk.units_sorted.add(u)
    user = 'Units:\n' + '\n'.join(('%d. %s -- %s' % (i + 1, u, ' | '.join(unit_snippets(ep, u))) for i, u in enumerate(todo)))
    a = ep.brain.ask('distance_units', SYS_DIST, user, SCHEMA_DIST, budget=120, desc='For every unit, whether it measures a length.')
    if not is_map(a):
        return
    marks = a.get('marks')
    if is_text(marks):
        marks = [x for x in re.split('[\\n;,]', marks) if x.strip()]
    if not is_list(marks):
        return
    for i, m in enumerate(marks):
        if not is_text(m):
            continue
        mm = re.match('\\s*\\[?(\\d+)', m)
        pos = i if not mm else int(mm.group(1)) - 1
        yn = re.findall('\\b(yes|no)\\b', m.lower())
        if 0 <= pos < len(todo) and yn and (yn[-1] == 'yes'):
            ep.talk.distance_units.add(todo[pos])

def set_aside_step(ep):
    cands = []
    for n in ep.need.line:
        if n in ep.proof.weighed or n in ep.talk.measures or is_colour_name(n) or n.startswith('type of'):
            continue
        if re.search('\\b(?:count|number|quantity|piece|pieces)\\b', n):
            continue
        cands.append(n)
    if cands and ep.brain.spend_ok():
        for n in cands:
            ep.proof.weighed.add(n)
        spages = shelf_pages(ep)
        rl = ranked_labels(ep, spages)
        lines = []
        for i, n in enumerate(cands):
            nw = set(name_words(n))
            vals = []
            for lab, c in rl:
                lw = set(name_words(lab))
                if not (nw and lw and (lw >= nw or nw >= lw)):
                    continue
                vals = [e[:24] for e, _ in sorted(c.items(), key=lambda x: (-x[1], x[0]))[:4]]
                break
            lines.append('%d. %s%s' % (i + 1, n, '' if not vals else ' (listings say: %s)' % ', '.join(vals)))
        user = 'Item: %s\nFeatures:\n%s' % (ep.need.item or '-', '\n'.join(lines))
        a = ep.brain.ask('classify_features', SYS_CLASS, user, SCHEMA_CLASS, budget=200, desc='The class word that fits each feature.')
        marks = None if not is_map(a) else a.get('classes')
        if is_text(marks):
            marks = [x for x in re.split('[\\n;,]', marks) if x.strip()]
        if is_list(marks):
            for i, m in enumerate(marks):
                if not is_text(m):
                    continue
                mm = re.match('\\s*\\[?(\\d+)', m)
                pos = i if not mm else int(mm.group(1)) - 1
                cls = None
                for w in re.findall('[a-z]+', m.lower()):
                    if w in ('item', 'suits', 'treats', 'terms', 'code'):
                        cls = w
                if 0 <= pos < len(cands) and cls and (cls != 'item') and (cands[pos] not in ep.talk.set_off):
                    ep.talk.set_off.append(cands[pos])
    ep.need.line = [n for n in ep.need.line if n not in ep.talk.set_off] + [n for n in ep.need.line if n in ep.talk.set_off]

def purpose_clause(ep, p):
    cw = content_words(p)
    best, score = p, 0
    for sent in split_sentences(ep.need.request):
        for c in split_clauses(sent):
            n = len(cw & content_words(c))
            if n > score:
                best, score = c, n
    return best if score else p

def purpose_move(ep):
    pcw = set()
    for p in ep.need.purposes[:purpose_span(ep)]:
        pcw |= content_words(purpose_clause(ep, p))
    if not pcw:
        return
    colour = [n for n in ep.need.line if is_colour_name(n)]
    pointed = []
    for n in ep.need.line:
        if is_colour_name(n):
            continue
        hw = head_word_of(n)
        if 4 <= len(hw) and any((hw == w or same_root(hw, w) for w in pcw)):
            pointed.append(n)
    hinted = [n for n in ep.need.line if n in ep.need.trusted]
    pointed = [n for n in pointed if n not in hinted]
    colour = [n for n in colour if n not in hinted]
    rest = [n for n in ep.need.line if n not in colour and n not in pointed and n not in hinted]
    ep.need.line = hinted + pointed + colour + rest

def ask_loop(ep):
    opening = False
    while keep_asking(ep):
        if ep.desk.pages:
            read_shelf(ep)
        q = choose_question(ep)
        if q is None:
            break
        has_q = q != 'WAIT'
        room = ep.desk.group - (0 if not has_q else 1)
        store = []
        if 0 < room:
            if opening:
                store = open_actions(ep, room * COMPARE_BATCH)[:room]
            if not store:
                store = shelf_filters(ep, room // 2)
                store += fill_turn(ep, room - len(store))
                if not store:
                    store = open_actions(ep, room * COMPARE_BATCH)[:room]
            opening = not opening
        if not has_q and (not store):
            break
        if has_q and (not store) and 0 < room:
            store = busy_work(ep, room)
        acts = []
        if has_q:
            acts.append(put_question(ep, q))
        acts += store
        ep.desk.send(acts)
        hear(ep)


def busy_work(ep, room):
    """Store work to send beside a question when the search queue and the unopened rows have run dry: the shopper
    leaves a question that arrives on a turn without any store action unanswered most of the time."""
    acts = open_actions(ep, room * COMPARE_BATCH, len(ep.desk.pages) + room * COMPARE_BATCH)[:room]
    if acts:
        return acts
    if ep.desk.tool_ok('inspect_stock'):
        seen = [lk for lk in ep.desk.row_order if affordable(ep, lk)] or list(ep.desk.row_order)
        if seen:
            ep.hunt.busy += 1
            lk = seen[ep.hunt.busy % len(seen)]
            return [inspect_act(ep, lk)]
    if ep.desk.tool_ok('search') and ep.need.item:
        return [search_action(ep, ep.need.item)]
    return []



# ======================================================================
# stage: LineInterpreter
# ======================================================================

def taken_back_of(ep, r):
    v = lower(r['value'])
    for old, new in ep.talk.superseded.items():
        if new == v:
            return old
    return ''

def req_pairs(ep, reqs=None):
    reqs = reqs if reqs is not None else ep.need.reqs
    return sorted(((lower(r['prop']), lower(r['value'])) for r in reqs))

def mentions_req(ep, line, r):
    ls = stems(line) | set(name_words(line))
    pn = name_words(r['prop'])
    if pn and all((w in ls for w in pn)):
        return True
    for f in spellings(ep, r)[0]:
        fw = f.split()
        if fw and all((w in ls for w in fw)):
            return True
    return False

def is_limit_reply(ep, line):
    if not ep.talk.awaiting or ep.need.budget is None:
        return False
    l2 = line.replace(',', '')
    if '%.2f' % ep.need.budget not in l2:
        return False
    if not all((abs(f - ep.need.budget) <= HALF_CENT for f in figures(line))):
        return False
    return False if any((mentions_req(ep, line, r) for r in ep.need.reqs + ep.need.set_aside)) else True

def kept_alongside(ep, r, line, adds):
    if r.get('stated'):
        return False
    if says_value(line, r['value']):
        return False
    return False if has_change_word(line) else any((lower(a['prop']) == lower(r['prop']) and a['value'].strip() and (lower(a['value']) != lower(r['value'])) for a in adds))

def hear_quiet(ep):
    if ep.desk.lines:
        hear(ep)

def hear(ep):
    changed = False
    asks = False
    if ep.talk.awaiting and (not ep.desk.lines):
        ep.talk.awaiting = False
        lost = ep.desk.lost_turn
        book_answer(ep, '', 0, lost, '', False)
    ep.desk.lost_turn = False
    while ep.desk.lines:
        msg = ep.desk.lines.pop(0)
        parts = [l.strip() for l in str(msg).split('\n') if l.strip()]
        if 1 < len(parts):
            ep.desk.lines[0:0] = parts
            continue
        if not parts:
            continue
        c, a = hear_line(ep, parts[0], changed)
        changed = changed or c
        asks = asks or a
    if readmit(ep):
        changed = True
    return (changed, asks)

def hear_reading(ep, line):
    user = state_text(ep) + '\n\n'
    if ep.talk.awaiting and ep.talk.last_q:
        user += "The assistant's last question was: " + ep.talk.last_q + '\n'
    user += "The shopper's new message:\n" + line
    a = ep.brain.ask('read_message', SYS_HEAR, user, SCHEMA_HEAR, budget=1500, optional=False, desc="How the shopper's latest message alters the order.")
    return (a, user)

def clean_adds(ep, raw):
    out = []
    for a in norm_list(raw):
        if not is_map(a):
            continue
        v = a.get('value')
        if v is None or not str(v).strip():
            continue
        out.append({'prop': collapse(a.get('property') or ''), 'value': collapse(v), 'spell': norm_list(a.get('other_spellings')), 'alike': norm_list(a.get('alike_words'))})
    return out

def impossible(ep, a, line, answering):
    v = lower(a['value'])
    if NEEDED_RE.match(v):
        return True
    if answering:
        vn = set(name_words(a['value']))
        if vn:
            for ap in ep.talk.asked_recent[-4:]:
                if vn <= set(name_words(ap)):
                    return True
            if vn == set(name_words(ep.need.item)):
                return True
    ll = lower(line)
    if 'instead of' in ll:
        i = ll.index('instead of')
        before, after = (ll[:i], ll[i + len('instead of'):])
        if v and says_value(after, a['value']) and (not says_value(before, a['value'])):
            return True
    return False

REQUIRED_PHRASE_RE = re.compile('\\bthe ([a-z0-9][a-z0-9 \\-]*?) (?:is|are) (?:required|needed|essential|necessary|a must)\\b')
UNIT_VALUE_RE = re.compile('(\\d+(?:\\.\\d+)?)\\s*([^\\W\\d_][^\\d]*)')
FIGURE_IN_LINE_RE = re.compile('(?<![^\\W_]|[.,])(\\d+(?:\\.\\d+)?) ?([^\\W\\d_]+)')


class Hearing:
    """One shopper line being taken in: the reader's account of it and the running tally of what it changed."""

    def __init__(self, ep, line, answering):
        self.ep = ep
        self.line = line
        self.answering = answering
        self.adds = []
        self.drops = []
        self.budget = 0
        self.priority = ''
        self.asks = False
        self.market = False
        self.searches = []
        self.given = 0
        self.replaced = 0
        self.changed = False
        self.chose = False
        self.withdrawn = []

    def possible(self, add):
        return not impossible(self.ep, add, self.line, self.answering)

    def withdraw(self, req):
        self.ep.need.reqs.remove(req)
        self.withdrawn.append(req)
        self.replaced += 1
        self.changed = True


def _second_reading(ep, h):
    prompt = [state_text(ep), '\n\n']
    if ep.talk.last_q:
        prompt.append("The assistant's last question was: " + ep.talk.last_q + '\n')
    prompt.append("The shopper's new message:\n" + h.line)
    return ep.brain.ask('read_message', SYS_HEAR, ''.join(prompt), SCHEMA_HEAR, budget=1500, second_only=True,
                        optional=False, desc="How the shopper's latest message alters the order.")


def _needed_value_fix(h):
    # "<prop words> <value>: required" read as value=required -> move the last prop word into the value
    for add in h.adds:
        if NEEDED_RE.match(lower(add['value'])) is None:
            continue
        parts = add['prop'].split()
        if len(parts) > 1 and says_value(h.line, parts[-1]):
            add['prop'], add['value'] = ' '.join(parts[:-1]), parts[-1]


def _required_phrase(ep, h):
    found = REQUIRED_PHRASE_RE.search(lower(h.line))
    if found is None:
        return
    phrase = found.group(1)
    recent = ep.talk.asked_recent[-4:]
    skip = set(name_words(ep.need.item)).union({'of', 'a', 'an'}, *[set(name_words(p)) for p in recent])
    rest = [w for w in words(phrase) if w not in skip and singular(w) not in skip]
    if not 0 < len(rest) < 4:
        return
    phrase_words = set(name_words(phrase))
    hit = next((p for p in reversed(recent) if set(name_words(p)) & phrase_words), None)
    if hit is not None:
        h.adds = [{'prop': hit, 'value': ' '.join(rest), 'spell': [], 'alike': []}]


def _item_word_swap(ep, h):
    item_words = set(name_words(ep.need.item))
    low_line = lower(h.line)
    for add in h.adds:
        parts = add['prop'].split()
        value_words = set(name_words(add['value']))
        if len(parts) < 2 or not value_words or not value_words <= item_words:
            continue
        if lower(add['value']) + ' ' + lower(parts[-1]) not in low_line:
            continue
        if all(says_value(h.line, w) for w in parts[:-1]):
            add['prop'], add['value'] = add['value'] + ' ' + parts[-1], ' '.join(parts[:-1])


def _read_line(ep, h):
    first, _ = hear_reading(ep, h.line)
    reading = first if is_map(first) else {}
    h.adds = clean_adds(ep, reading.get('additions'))
    impossible_n = len(h.adds) - sum(1 for add in h.adds if h.possible(add))
    if impossible_n or (h.answering and not h.adds):
        again = _second_reading(ep, h)
        if is_map(again):
            fresh = clean_adds(ep, again.get('additions'))
            if any(h.possible(add) for add in fresh):
                reading, h.adds = again, fresh
    _needed_value_fix(h)
    if h.adds and h.answering and all(not h.possible(add) for add in h.adds):
        _required_phrase(ep, h)
    h.adds = list(filter(h.possible, h.adds))
    _item_word_swap(ep, h)
    h.drops = list(filter(None, str_list(reading.get('drops'))))
    h.budget = reading.get('budget')
    h.priority = reading.get('priority') if is_text(reading.get('priority')) else ''
    h.asks = reading.get('asks') is True
    h.market = reading.get('market_reaction') is True
    h.searches = str_list(reading.get('searches'))


def _still_wanted(line, value):
    for sentence in split_sentences(line):
        low = lower(sentence)
        hit = re.search('\\bstill\\b', low)
        if hit and says_value(low[hit.end():], value):
            return True
    return False


def _drop_requirements(ep, h, added_values):
    for name in h.drops:
        for r in list(ep.need.reqs):
            if lower(r['prop']) == lower(name) and mentions_req(ep, h.line, r) \
                    and not kept_alongside(ep, r, h.line, h.adds):
                h.withdraw(r)
    if not (h.drops and added_values) or h.withdrawn:
        return
    line_stems = stems(h.line)
    single = []
    for r in ep.need.reqs:
        if lower(r['value']) in added_values:
            continue
        own = stems(r['value'])
        if own and line_stems >= own and says_value(h.line, r['value']) and not _still_wanted(h.line, r['value']):
            single.append(r)
    if len(single) == 1:
        h.withdraw(single[0])


def _restated_amounts(h):
    low_line = lower(h.line)
    for old in h.withdrawn:
        shape = UNIT_VALUE_RE.fullmatch(lower(old['value']))
        if not shape:
            continue
        amount, unit = float(shape.group(1)), shape.group(2).strip()
        base_unit = unit_form(unit.split()[0])
        other = {float(m.group(1)) for m in FIGURE_IN_LINE_RE.finditer(low_line)
                 if same_unit(unit_form(m.group(2)), base_unit) and abs(float(m.group(1)) - amount) > 1e-09}
        if len(other) == 1:
            h.adds.append({'prop': old['prop'], 'value': fmt_num(other.pop()) + ' ' + unit, 'spell': [], 'alike': []})


def _shaped_requirement(ep, h, add):
    """The requirement an addition becomes, or None when it must be skipped."""
    rec = build_req(ep, add['prop'], add['value'], add['spell'], add['alike'])
    if purchase_term(rec['prop'] + ' ' + rec['value']):
        return None
    if not (h.answering or has_digit(rec['value'])):
        moved = relabel_by_shelf(ep, rec, h.line)
        if moved is not rec:
            extra = set(name_words(moved['value'])) - set(name_words(moved['prop']))
            if extra and extra == set(name_words(ep.need.item)):
                return None
            rec = moved
    if not says_value(h.line, rec['value']):
        return None
    if not has_digit(rec['value']) and any(within(rec['value'], p) for p in ep.need.purposes):
        return None
    low = lower(rec['value'])
    if low in ep.talk.superseded and not says_value(h.line, ep.talk.superseded[low]):
        return None
    return rec


def _counterpart(ep, h, rec):
    """(skip, match): the stated requirement this one replaces, if any."""
    low = lower(rec['value'])
    same = [r for r in ep.need.reqs if lower(r['prop']) == lower(rec['prop'])]
    match = next((r for r in same if lower(r['value']) == low or says_value(h.line, r['value'])), None)
    if match is None and same:
        match = same[0]
    if match is not None:
        if lower(match['value']) == low:
            return True, None
        if kept_alongside(ep, match, h.line, h.adds):
            match = None
    twins = [r for r in ep.need.reqs if lower(r['value']) == low]
    prop_words = set(name_words(rec['prop']))
    line_words = set(name_words(h.line))
    separate = False
    if h.answering and prop_words and line_words >= prop_words and not prop_words <= set(name_words(ep.need.request)):
        separate = not any(set(name_words(t['prop'])) and set(name_words(t['prop'])) <= line_words for t in twins)
    if match is None:
        return bool(twins) and not separate, None
    if h.answering and not mentions_req(ep, h.line, match):
        rec['prop'] = 'requirement'
        return False, None
    if h.answering and match.get('stated') and not has_change_word(h.line):
        if match in ep.need.reqs:
            ep.need.reqs.remove(match)
        return False, None
    return False, match


def _carry_over(ep, h, rec):
    banned = {close_up(s) for w in h.withdrawn
              for s in [w['value']] + list(w.get('spell') or []) + list(w.get('alike') or [])}
    for key in ('spell', 'alike'):
        rec[key] = [s for s in rec[key] if close_up(s) not in banned]
    if h.answering and ep.talk.last_kind == 'pair' and is_wish(ep, rec['value']):
        rec['chosen'] = True
        h.chose = True
    same_prop = [w for w in h.withdrawn if lower(w['prop']) == lower(rec['prop'])]
    if same_prop:
        old = same_prop[0]
    elif len(h.withdrawn) == 1:
        old = h.withdrawn[0]
    else:
        return
    old_value, new_value = old['value'].strip(), rec['value'].strip()
    if re.fullmatch('\\d+(?:\\.\\d+)?', new_value) and re.fullmatch('\\d+(?:\\.\\d+)?\\s*[^\\W\\d_].*', old_value):
        rec['value'] = new_value + ' ' + re.sub('^\\d+(?:\\.\\d+)?\\s*', '', old_value)
        rec['filed'] = False
    if lower(old['value']) != lower(rec['value']):
        ep.talk.superseded[lower(old['value'])] = lower(rec['value'])


def _take_addition(ep, h, add):
    if not add['value'].strip():
        return
    rec = _shaped_requirement(ep, h, add)
    if rec is None:
        return
    skip, match = _counterpart(ep, h, rec)
    if skip:
        return
    if match is not None:
        if match in ep.need.reqs:
            ep.need.reqs.remove(match)
        h.withdrawn.append(match)
        h.replaced += 1
    else:
        h.given += 1
    _carry_over(ep, h, rec)
    if has_digit(rec['value']) and not rec.get('spell') and ep.brain.spend_ok():
        # a quantity heard without other spellings: the sellers' forms of it (12 months, 1 year)
        user = 'Item: %s\nProperty: %s\nValue: %s' % (ep.need.item or '-', rec['prop'], rec['value'])
        a = ep.brain.ask('seller_terms', SYS_WORDS, user, SCHEMA_WORDS, budget=200, desc='Alternative words sellers use for the value.')
        rec['spell'] = [t for t in str_list(None if not is_map(a) else a.get('terms')) if t][:6]
    ep.need.reqs.append(rec)
    h.changed = True
    if 'brand' in rec['prop'].lower():
        queue_filters(ep)
        add_searches(ep, [rec['value'] + ' ' + ep.need.item, rec['value']], front=True)


def _new_budget(ep, h):
    figure = money(h.budget)
    if figure is None or not says_amount(h.line, figure):
        return False
    if any(ep.desk.price.get(lk) is not None and abs(ep.desk.price[lk] - figure) <= HALF_CENT for lk in ep.desk.cart):
        return False
    if not (ep.need.budget is None or abs(figure - ep.need.budget) > 1e-09):
        return False
    tighter = ep.need.budget is None or ep.need.budget > figure
    ep.need.budget = figure
    h.changed = True
    ep.talk.limit_lines.append(h.line)
    if tighter:
        queue_filters(ep)
    return True


def _new_priority(ep, h):
    if not (h.priority and h.priority.strip()):
        return
    kept = grounded(ep, h.priority, h.line)
    if not kept:
        return
    ep.need.priority = kept
    ep.need.priority_prop = ''
    h.changed = True
    ep.pick.rank_fig, ep.pick.rank_unit, ep.pick.nofig_titles, ep.pick._fig_cache = {}, None, set(), {}


def _refresh_after_change(ep, h):
    ep.need.change_turn = ep.desk.turn
    current = set()
    for r in ep.need.reqs:
        current.update(words(close_up(r['value'])))
    still = {lower(r['value']) for r in ep.need.reqs}
    for old in h.withdrawn:
        if lower(old['value']) in still:
            continue
        gone = [x for x in words(close_up(old['value'])) if x not in current]
        if gone:
            ep.hunt.queue = [q for q in ep.hunt.queue if not all(x in words(q) for x in gone)]
    if h.given or h.replaced:
        ep.hunt.fresh_owed, ep.hunt.shelf_used = 2, []
    queue_value_searches(ep, front=True, extra=h.searches)
    ep.hunt.search_room = max(ep.hunt.search_room, len(ep.hunt.sent) + 16)
    ep.hunt.rethinks = 0
    ep.hunt.open_room = max(ep.hunt.open_room, len(ep.desk.pages) + 40)
    ep.pick.fig_room = max(ep.pick.fig_room, ep.pick.fig_count + 54)
    ep.proof.judge_room = max(ep.proof.judge_room, ep.proof.judged_shown + 36)


def _replay_reply(ep):
    ep.talk.resends += 1
    for raw in ep.talk.last_reply[1].split('\n'):
        item = re.sub('^- ', '', raw.strip())
        if item and item not in ep.talk.unanswered:
            ep.talk.unanswered.append(item)
    ep.talk.last_reply = None


def hear_line(ep, line, changed_before):
    snap_pairs, snap_reqs, snap_budget = req_pairs(ep), list(ep.need.reqs), ep.need.budget
    h = Hearing(ep, line, ep.talk.awaiting)
    limit_reply = is_limit_reply(ep, line)
    ep.talk.awaiting = False
    if not limit_reply:
        _read_line(ep, h)
    elif line != ep.proof.limit_reply:
        ep.proof.limit_reply = line
        ep.proof._cache.clear()
    empty_answer = h.answering and not (h.adds or h.drops or money(h.budget) or (h.priority or '').strip() or h.market)
    if h.market:
        offered = money(h.budget)
        if offered is None or ep.need.budget is None or ep.need.budget <= offered:
            h.budget = 0
    added_values = [lower(x['value']) for x in h.adds if x['value'].strip() and not purchase_term(x['value'])]
    _drop_requirements(ep, h, added_values)
    if h.withdrawn and not added_values:
        _restated_amounts(h)
    for add in h.adds:
        _take_addition(ep, h, add)
    if req_pairs(ep) != snap_pairs:
        ep.talk.newly.append((line, [r['value'] for r in ep.need.reqs if (lower(r['prop']), lower(r['value'])) not in snap_pairs]))
    else:
        ep.need.reqs = snap_reqs
        h.changed, h.given, h.replaced = False, 0, 0
    budget_changed = _new_budget(ep, h)
    _new_priority(ep, h)
    moved = req_pairs(ep) != snap_pairs or ep.need.budget != snap_budget
    spoke_else = h.replaced > 0 or budget_changed or h.market
    if h.replaced > 0 or budget_changed or (moved and not h.answering):
        ep.pick.moved_on = True
    owes = (h.asks and not h.market and not ep.pick.owed_reaction) or (moved and not (h.answering and not spoke_else))
    if owes and line not in ep.talk.unanswered:
        ep.talk.unanswered.append(line)
    if h.answering:
        book_answer(ep, line, h.given, spoke_else, '', empty_answer, limit_reply=limit_reply,
                    chose=h.chose and h.given > 0)
    if h.changed or changed_before:
        _refresh_after_change(ep, h)
    line_asks = False
    if h.market:
        ep.pick.owed_reaction = False
        for lk in ep.desk.cart:
            if lk in ep.desk.seen_turn:
                ep.desk.seen_turn[lk] = -1
    elif h.asks:
        if ep.pick.owed_reaction:
            ep.pick.owed_reaction = False
        else:
            line_asks, ep.pick.pending = True, line
    if h.market and ep.talk.last_reply and ep.talk.last_reply[0] == ep.desk.turn and ep.talk.resends < 2:
        _replay_reply(ep)
    return (h.changed, line_asks)


def relabel_by_shelf(ep, rec, line=''):
    if is_colour_name(rec['prop']):
        return rec
    pnw = set(name_words(rec['prop']))
    if not pnw:
        return rec
    spages = [pg for pg in ep.desk.pages.values() if on_shelf(ep, pg)] or list(ep.desk.pages.values())
    per = {}
    for pg in spages:
        for lab, val in pg['facts']:
            ents = [set((singular(w) for w in words(p))) for p in split_entries(lower(val)) if words(p)]
            per.setdefault(lab, []).append(ents)
    vw = [singular(w) for w in words(rec['value'])]

    def wmatch(a, b):
        if a == b:
            return True
        return 4 <= len(a) and (not a[:1].isdigit()) and b.startswith(a) and (len(b) - len(a) <= 2)
    for lab, pages_ents in per.items():
        ln = set(name_words(lab))
        if ln and (pnw >= ln or ln >= pnw):
            for ents in pages_ents:
                for e in ents:
                    if vw and all((any((wmatch(w, x) for x in e)) for w in vw)):
                        return rec
    cands = []
    vn = set(name_words(rec['value']))
    for lab in per:
        cands.append((lab, vw, True))
        ln = set(name_words(lab))
        if not (ln and ln == vn):
            continue
        extra = [w for w in name_words(rec['prop']) if w not in ln]
        if extra:
            cands.append((lab, extra, False))
    lnw = set(name_words(line))
    best = None
    for lab, cw, from_value in cands:
        if not cw:
            continue
        n = 0
        for ents in per[lab]:
            if any((all((w in e for w in cw)) for e in ents)):
                n = n + 1
        if 2 > n:
            continue
        k = (-len(set(name_words(lab)) & lnw), len(words(lab.replace('_', ' '))), -n)
        if best is None or best[0] > k:
            best = (k, lab, cw, from_value)
    if best is None:
        return rec
    _, lab, cw, from_value = best
    prop = ' '.join(lab.replace('_', ' ').split())
    if from_value:
        out = build_req(ep, prop, rec['value'], rec['spell'], rec['alike'])
    else:
        val = ' '.join((w for w in words(rec['prop']) if singular(w) in cw))
        out = build_req(ep, prop, val or rec['value'], [], [])
    return out

def newly_values_for(ep, text):
    vals = set()
    for l, nv in ep.talk.newly:
        if l and l in text:
            for v in nv:
                vals.add(lower(v))
    return vals

def reply_text(ep, covered):
    parts = []
    for r in covered:
        old = taken_back_of(ep, r)
        seg = 'the %s is now %s' % (r['prop'], r['value'])
        if old:
            seg += ' instead of %s' % old
        else:
            others = [o['value'] for o in ep.need.reqs if o is not r and lower(o['prop']) == lower(r['prop']) and (o not in covered)]
            if others:
                seg += ' in addition to %s' % ' and '.join(others)
        parts.append(seg)
    body = parts[0] if not 1 < len(parts) else ', '.join(parts[:-1]) + ' and ' + parts[-1]
    msg = 'Yes, confirmed: %s. Nothing else changes and your budget stays the same.' % body
    return msg[:MSG_LEN]

def answer_text(ep, text, extra=None, check_confirm=True):
    if ep.desk.over or not ep.desk.tool_ok('message') or ep.desk.turns_left() <= 2:
        return False
    for l in text.split('\n'):
        l2 = re.sub('^- ', '', l.strip())
        if l2 in ep.talk.unanswered:
            ep.talk.unanswered.remove(l2)
    vals = newly_values_for(ep, text)
    covered = [r for r in ep.need.reqs if lower(r['value']) in vals]
    if not covered and check_confirm and asks_confirm(text):
        covered = [r for r in ep.need.reqs if says_value(text, r['value'])]
    if not covered:
        return False
    msg = reply_text(ep, covered)
    ep.desk.send([('message', {'content': msg})] + list(extra or []))
    ep.talk.last_reply = (ep.desk.turn, text)
    return True

def reply_before_paying(ep):
    lines = ep.talk.unanswered[-4:]
    ep.talk.unanswered = []
    if not lines:
        return False
    text = '\n'.join(('- ' + l for l in lines))
    return answer_text(ep, text)

def answer_pending(ep):
    if ep.pick.pending is None:
        return False
    line = ep.pick.pending
    if ep.desk.over or not ep.desk.tool_ok('message') or ep.desk.turns_left() <= 2:
        return False
    ep.pick.pending = None
    return answer_text(ep, line)



# ======================================================================
# stage: Searcher
# ======================================================================

def shelf_phrase(ep):
    return ep.need.category or ep.need.item

def search_value(ep, r):
    cv = close_up(r['value'])
    if not re.search('\\d[.,]\\d', r['value']):
        ws = words(cv)
    else:
        ws = [p.strip('.,;:!?()[]"\'') for p in cv.split()]
        ws = [w for w in ws if w]
    pn = set(name_words(r['prop']))
    kept = []
    for w in ws:
        sw = singular(w)
        if sw == 'colour':
            sw = 'color'
        if sw in pn:
            continue
        kept.append(w)
    if kept and (not any((has_digit(w) for w in kept))) and all((3 >= len(w) for w in kept)):
        kept = ws
    if not kept:
        kept = ws
    return ' '.join(kept)

def add_searches(ep, cands, front=False):
    acc = []
    for c in cands:
        if not is_text(c):
            continue
        s = norm_search(c)
        if not s or s in ep.hunt.sent or s in ep.hunt.queue or (s in acc):
            continue
        acc.append(s)
    if not front:
        ep.hunt.queue.extend(acc)
    else:
        ep.hunt.queue[0:0] = acc
    return acc

def head_item_word(ep):
    iw = item_words(ep)
    return '' if not iw else iw[-1]

def _spelling_searches(reqs, shelf, head_word):
    closed = [close_up(r['value']) for r in reqs]
    found = []
    for i, r in enumerate(reqs):
        for sp in (r.get('spell') or [])[:3]:
            spelt = close_up(sp)
            if spelt == closed[i]:
                continue
            swapped = ' '.join(closed[:i] + [spelt] + closed[i + 1:])
            found.append(swapped + ' ' + shelf)
            numeric = has_digit(sp)
            if numeric and len(reqs) > 1:
                found.append(swapped)
            if numeric and head_word and len(shelf.split()) > 1:
                metric = metric_reexpress(r['value'])
                if metric and metric == spelt.replace(' ', ''):
                    found.append(swapped + ' ' + head_word)
    return found


def _newest_forms(newest_req, newest, earlier, shelf):
    full = ' '.join(words(close_up(newest_req['value'])))
    if not full or has_digit(full):
        return []
    pieces = full.split()
    last = pieces[-1]
    flipped = last[:-1] if last.endswith('s') and len(last) > 3 else last + 's'
    forms = ([full] if full != newest else []) + [' '.join(pieces[:-1] + [flipped])]
    return [collapse(earlier + ' ' + f + ' ' + shelf) for f in forms]


def value_searches(ep, reqs=None):
    reqs = ep.need.reqs if reqs is None else reqs
    vals = list(filter(None, [search_value(ep, r) for r in reqs]))
    shelf = shelf_phrase(ep)
    label = store_label(ep)
    if label and vals and lower(label) != lower(shelf):
        add_searches(ep, [' '.join(vals) + ' ' + label, vals[-1] + ' ' + label], front=False)
    by_brand = []
    if ep.need.brand:
        by_brand = [' '.join(words(ep.need.brand)) + ' ' + ' '.join(vals) + ' ' + shelf, ep.need.brand + ' ' + shelf]
    if not (vals and shelf):
        return dedupe(by_brand + ([shelf] if shelf else []))
    every, newest = ' '.join(vals), vals[-1]
    out = [every + ' ' + shelf] + by_brand + [newest + ' ' + shelf, vals[0] + ' ' + shelf]
    out.extend(_spelling_searches(reqs, shelf, head_item_word(ep)))
    item_list = item_words(ep)
    out.extend(every + ' ' + w for w in item_list[:3])
    if len(vals) > 1:
        out.append(every)
    out.extend(newest + ' ' + w for w in item_list[:2])
    last_req = reqs[-1]
    earlier = ' '.join(vals[:-1])
    out[3:3] = _newest_forms(last_req, newest, earlier, shelf)
    target = close_up(last_req['value'])
    alike = last_req.get('alike') or []
    out.extend(collapse(earlier + ' ' + close_up(a) + ' ' + shelf) for a in alike[:2] if close_up(a) != target)
    if alike and close_up(alike[0]) != target:
        out.extend(collapse(earlier + ' ' + close_up(alike[0]) + ' ' + w) for w in item_list[:2])
    return [collapse(x) for x in out]


def _counted(texts, keep):
    tally = {}
    for text in texts:
        for w in set(words(text)):
            if keep(w):
                tally[w] = tally.get(w, 0) + 1
    return tally


def _ranked_words(tally, least, skip=()):
    return sorted((w for w, n in tally.items() if n >= least and w not in skip), key=lambda w: (-tally[w], w))


def _commonest_item_word(item_list, titles):
    scored = []
    for k, w in enumerate(item_list):
        root = singular(w)
        scored.append((sum(1 for t in titles if root in {singular(x) for x in words(t)}), k))
    return item_list[max(scored)[1]] if scored else ''


def _option_words(ep, known, skip):
    tally = {}
    for pid in ep.desk.page_order:
        pg = ep.desk.pages.get(pid)
        if not pg or not on_shelf(ep, pg):
            continue
        in_title = set(words(pg['title']))
        fresh = {w for v in pg['variants'].values() for w in words(v['options'])
                 if w not in in_title and len(w) >= 4 and not w.isdigit() and w not in known and w not in skip}
        for w in fresh:
            tally[w] = tally.get(w, 0) + 1
    return tally


def shelf_word_searches(ep, count, reqs=None):
    reqs = ep.need.reqs if reqs is None else reqs
    seen = shelf_titles(ep)
    distinct = dedupe([lower(t) for t in seen])
    if len(distinct) < 3 or not reqs:
        return []
    vals = list(filter(None, [search_value(ep, r) for r in reqs]))
    if not vals:
        return []
    item_list = item_words(ep)
    value_words = {w for v in vals for w in words(v)}
    known = set(item_list) | value_words | set(words(ep.need.request)) | SHELF_JOIN
    score = _counted(distinct, lambda w: len(w) >= 3 and not w.isdigit() and w not in known)
    chosen = _ranked_words(score, 2, ep.hunt.shelf_used)[:count]
    ep.hunt.shelf_used.extend(chosen)
    if not chosen:
        return []
    head = _commonest_item_word(item_list, distinct)
    loose = _counted([lower(t) for t in seen], lambda w: len(w) >= 3 and w.isalpha() and w not in SHELF_JOIN
                     and (w not in value_words or w in item_list))
    anchor = None
    if loose:
        top = min(loose, key=lambda w: (-loose[w], w))
        if loose[top] >= len(seen) / 2.0 and singular(top) not in {singular(w) for w in item_list}:
            anchor = top
    every, newest, half = ' '.join(vals), vals[-1], count // 2
    if anchor:
        ws = [w if w == anchor else anchor + ' ' + w for w in chosen]
        out = [w + ' ' + every for w in ws] + [collapse(w + ' ' + every + ' ' + head) for w in ws[:half]]
    else:
        ws = chosen
        out = [collapse(w + ' ' + every + ' ' + head) for w in ws] + [w + ' ' + every for w in ws[:half]]
    out.extend(w + ' ' + newest for w in ws[:half])
    spaced = re.sub('(\\d)([^\\W\\d_])', '\\1 \\2', every)
    split_forms = [w + ' ' + spaced for w in ws[:3]] if spaced != every else []
    out[1:1] = split_forms
    if any(fits(ep, lk) for lk in ep.proof.verdicts if lk not in ep.pick.lost):
        return [collapse(x) for x in out]
    fresh = []
    for w in _ranked_words(_option_words(ep, known, score), 2):
        probe = norm_search(w + ' ' + every)
        if probe not in ep.hunt.sent and probe not in ep.hunt.queue:
            fresh.append(w + ' ' + every)
    at = len(chosen) + len(split_forms)
    out[at:at] = fresh[:max(1, count // 4)]
    return [collapse(x) for x in out]


def queue_value_searches(ep, front=True, extra=None):
    vs = value_searches(ep)
    add_searches(ep, vs + list(extra or []), front=front)

def category_guesses(ep):
    phrase = shelf_phrase(ep)
    if not phrase:
        return []
    ws = phrase.split()
    out = []
    for start in range(0, min(3, len(ws))):
        sub = ws[start:]
        if not sub:
            continue
        if 0 < start and (not re.match('[^\\W\\d_]{3}', sub[0])):
            continue
        if start != 0:
            out.append(' '.join(sub[:-1] + [plural_word(sub[-1])]))
        else:
            out.append(' '.join(sub))
            out.append(' '.join(sub[:-1] + [plural_word(sub[-1])]))
            res = []
            for i, w in enumerate(sub):
                nxt = None if not i + 1 < len(sub) else sub[i + 1]
                if w.endswith(','):
                    res.append(plural_word(w[:-1]) + ',')
                elif not (i == len(sub) - 1 or (nxt is not None and (nxt.lower() == 'and' or nxt[:1] in '&/'))):
                    res.append(w)
                else:
                    res.append(w if not re.search('[^\\W\\d_]$', w) else plural_word(w))
            out.append(' '.join(res))
    return dedupe(out)

def store_label(ep):
    ns = named_shelf(ep)
    if ns:
        return ns
    if ep.desk.filter_label:
        return ep.desk.filter_label
    targets = [x for x in (ep.need.category, ep.need.item) if x]
    tk = [[singular(w) for w in words(t)] for t in targets]
    for pid in ep.desk.page_order:
        pg = ep.desk.pages.get(pid)
        if not pg:
            continue
        for lab in pg['path']:
            lw = [singular(w) for w in words(lab)]
            if lw and lw in tk:
                return lab
    return None

def filter_action(ep, category=None, brand=None, ceiling=None):
    a = {}
    if category:
        a['category'] = category
    if brand:
        a['brand'] = brand
    if ceiling is not None:
        a['max_price'] = round(ceiling, 2)
    a['in_stock'] = True
    a['k'] = 10
    return ('filter', a)

def search_action(ep, q):
    return ('search', {'query': norm_search(q), 'k': 10, 'in_stock': True})

def shelf_filters(ep, count):
    label = store_label(ep)
    if not label or not ep.desk.tool_ok('filter'):
        return []
    out = []
    brands = dedupe([b for b in [ep.need.brand] + list(ep.need.brand_wishes) if b])
    for b in brands:
        if count <= len(out):
            break
        m = '[filter] %s | %s' % (lower(label), lower(b))
        if m in ep.hunt.sent:
            continue
        ep.hunt.sent.add(m)
        out.append(filter_action(ep, label, b, ep.need.budget))
    if ep.need.budget is None:
        return out
    for sh in SHARES:
        m = '[filter] %s @ %.2f' % (lower(label), sh)
        if m in ep.hunt.sent:
            continue
        if count <= len(out) or ep.hunt.search_room <= len(ep.hunt.sent):
            break
        ep.hunt.sent.add(m)
        out.append(filter_action(ep, label, None, ep.need.budget * sh))
    return out

def queue_filters(ep):
    brand = None
    for r in ep.need.reqs:
        if 'brand' not in r['prop'].lower():
            continue
        brand = r['value']
        break
    label = store_label(ep)
    cats = category_guesses(ep)[:2] if not label else [label]
    ep.hunt.pending_filters.extend((filter_action(ep, c, brand, ep.need.budget) for c in cats))
    if brand:
        ep.hunt.pending_filters.append(filter_action(ep, None, brand, ep.need.budget))

def fill_turn(ep, room):
    acts = []
    if not ep.desk.tool_ok('filter'):
        ep.hunt.pending_filters = []
    else:
        while ep.hunt.pending_filters and room > len(acts):
            acts.append(ep.hunt.pending_filters.pop(0))
        if not acts:
            ep.hunt.pending_filters = []
    while room > len(acts) and ep.hunt.queue and (ep.hunt.search_room > len(ep.hunt.sent)):
        s = ep.hunt.queue.pop(0)
        if s in ep.hunt.sent:
            continue
        ep.hunt.sent.add(s)
        acts.append(search_action(ep, s))
    return acts

def shelf_titles(ep):
    seen = [str(ep.desk.rows[lk].get('title') or '') for lk in ep.desk.row_order if lk in ep.desk.shelf_mark]
    seen += [ep.desk.pages[p]['title'] for p in ep.desk.page_order if p in ep.desk.pages and on_shelf(ep, ep.desk.pages[p])]
    return [t for t in seen if t]

def kin_pending(ep):
    if 4 <= len(ep.hunt.kin_done):
        return False
    for lk in ep.proof.verdicts:
        if not fits_words(ep, lk):
            continue
        pg = ep.desk.pages.get(lk[0])
        if pg and lower(pg['title']) not in ep.hunt.kin_done:
            return True
    return False

def all_values(ep, reqs=None):
    reqs = reqs if reqs is not None else ep.need.reqs
    return ' '.join((v for v in (search_value(ep, r) for r in reqs) if v))

def kin_searches(ep):
    out = []
    allv = all_values(ep)
    for lk, v in sorted(ep.proof.verdicts.items(), key=lambda x: x[1]['order']):
        if not fits_words(ep, lk):
            continue
        pg = ep.desk.pages.get(lk[0])
        if not pg:
            continue
        t = lower(pg['title'])
        if t in ep.hunt.kin_done or 4 <= len(ep.hunt.kin_done):
            continue
        ep.hunt.kin_done.add(t)
        tw = words(t)
        if 2 > len(tw):
            continue
        out.append(allv + ' ' + ' '.join(tw[:10]))
        out.append(allv + ' ' + ' '.join(tw[:5]))
        out.append(allv + ' ' + ep.need.item + ' ' + ' '.join(tw[:3]))
        if 10 < len(tw):
            out.append(allv + ' ' + t)
        opts = pg['variants'][lk[1]]['options']
        if opts:
            out.append(' '.join(words(opts)) + ' ' + ' '.join(tw[:10]))
        if lower(pg['brand']) not in PLACEHOLDER_BRANDS:
            out.append(allv + ' ' + pg['brand'] + ' ' + ep.need.item)
        out.append(allv + ' ' + ' '.join(tw[:2]))
        others = set()
        for lk2 in ep.desk.row_order:
            t2 = lower(str(ep.desk.rows[lk2].get('title') or ''))
            if t2 and t2 != t:
                others.update(words(t2))
        best = ''
        for w in tw:
            if 5 <= len(w) and (not w[:1].isdigit()) and (w not in others) and (len(best) < len(w)):
                best = w
        if best:
            out.append(best)
    return [collapse(x) for x in out]

def variant_searches(ep):
    seen = set()
    for pg in ep.desk.pages.values():
        seen.update(words(close_up(pg['title'])))
    out = []
    for lk, v in sorted(ep.proof.verdicts.items(), key=lambda x: x[1]['order']):
        if 4 <= len(ep.hunt.probed):
            break
        if not v['kind'] or v['src'] != 'words' or (not ep.need.reqs):
            continue
        low = [r for r in ep.need.reqs if plainness(ep, lk[0], lk[1], r) < 1]
        if not low or not all((req_kind(ep, r) in ('colour', 'amount') for r in low)):
            continue
        pg = ep.desk.pages.get(lk[0])
        t = '' if not pg else lower(pg['title'])
        if not t or t in ep.hunt.probed:
            continue
        ep.hunt.probed.add(t)
        t10 = ' '.join(words(t)[:10])
        for r in low:
            forms = [close_up(r['value'])]
            for sp in r.get('spell') or []:
                if not (close_up(sp) != close_up(r['value']) and all((w in seen for w in words(close_up(sp))))):
                    continue
                forms.append(close_up(sp))
                break
            forms += list(r.get('alike') or [])
            out.extend((f + ' ' + t10 for f in forms[:3]))
    return [collapse(x) for x in out]

def look(ep, rounds=9, enough=2):
    for rnd in range(1, rounds + 1):
        if ep.desk.over or ep.desk.turns_left() <= TURN_RESERVE or ep.desk.late():
            break
        acts = open_actions(ep, ep.desk.group * COMPARE_BATCH)
        read = False
        if acts:
            ep.desk.send(acts[:ep.desk.group])
            hear_quiet(ep)
            read = True
        judge(ep)
        ranked = ranked_of(ep)
        solid = [lk for lk in ranked if solid_of(ep, lk)]
        firm = [lk for lk in solid if firm_of(ep, lk)]
        if firm and (not ep.desk.cart) and ep.talk.needs_found >= ep.talk.needs_expected and cart_probe(ep, 14):
            # the shopper's change comes with the first add: draw it while most of the turns are left
            continue
        if enough <= len(firm):
            return
        if enough <= len(solid) and (not kin_pending(ep)) and (3 <= rnd):
            return
        turn = []
        fresh = False
        if 0 < ep.hunt.fresh_owed and enough > len(solid):
            sw = shelf_word_searches(ep, 8)
            if sw:
                fresh = True
                ep.hunt.fresh_owed = ep.hunt.fresh_owed - 1
                vs = []
                for s in value_searches(ep):
                    n = norm_search(s)
                    if n and n not in ep.hunt.sent and (n not in vs):
                        vs.append(n)
                vs = vs[:ep.desk.group // 2]
                add_searches(ep, sw, front=True)
                ep.hunt.queue = vs + [q for q in ep.hunt.queue if q not in vs]
                turn = fill_turn(ep, ep.desk.group)
        if not fresh:
            add_searches(ep, kin_searches(ep), front=True)
            if enough > len(solid):
                add_searches(ep, variant_searches(ep), front=True)
            if len(ep.hunt.queue) < ep.desk.group / 2.0:
                add_searches(ep, shelf_word_searches(ep, 6), front=False)
            turn = shelf_filters(ep, ep.desk.group // 2)
            turn += fill_turn(ep, ep.desk.group - len(turn))
        if not turn and (not read):
            break
        if not turn:
            continue
        ep.desk.send(turn)
        hear_quiet(ep)
    if not ep.desk.over and ep.desk.turns_left() > TURN_RESERVE:
        acts = open_actions(ep, ep.desk.group * COMPARE_BATCH)
        if acts:
            ep.desk.send(acts[:ep.desk.group])
            hear_quiet(ep)
    judge(ep)
    if len(ranked_of(ep)) < enough and (not ep.hunt.widened) and (not ep.desk.over):
        widen(ep)
        look(ep, 3, enough)
        return
    for _ in range(2):
        if len(ranked_of(ep)) >= enough:
            return
        judge_call(ep)
    if not (len(ranked_of(ep)) < enough and (not ep.proof.lenient)):
        return
    ep.proof.lenient = True
    judge(ep)

def widen(ep):
    ep.hunt.widened = True
    for r in list(ep.need.reqs):
        if not ep.brain.spend_ok():
            break
        user = 'Item: %s\nProperty: %s\nValue: %s' % (ep.need.item or '-', r['prop'], r['value'])
        a = ep.brain.ask('seller_terms', SYS_WORDS, user, SCHEMA_WORDS, budget=200, desc='Alternative words sellers use for the value.')
        terms = [t for t in str_list(None if not is_map(a) else a.get('terms')) if t][:6]
        if not terms:
            continue
        if has_digit(r['value']):
            r['spell'] = list(r.get('spell') or []) + [t for t in terms if t not in (r.get('spell') or [])]
        else:
            r['alike'] = list(r.get('alike') or []) + [t for t in terms if t not in (r.get('alike') or [])]
        others = ' '.join((o['value'] for o in ep.need.reqs if o is not r))
        add_searches(ep, [collapse(t + ' ' + others + ' ' + ep.need.item) for t in terms[:3]], front=True)

def read_titles(ep):
    out = []
    for p in ep.desk.page_order:
        pg = ep.desk.pages.get(p)
        if not pg:
            continue
        t = pg['title'][:90]
        if t not in out:
            out.append(t)
    return out[-25:]

def rethink_prompt(ep, reqs=None):
    saved = ep.need.reqs
    if reqs is not None:
        ep.need.reqs = reqs
    try:
        st = state_text(ep)
    finally:
        ep.need.reqs = saved
    return '%s\n\nSearches already sent:\n%s\n\nTitles of listings read so far (none of them satisfies all the requirements):\n%s' % (st, '\n'.join(sorted(ep.hunt.sent)[-25:]) or 'none', '\n'.join(read_titles(ep)) or 'none')

def rethink(ep):
    if 2 <= ep.hunt.rethinks or not ep.brain.spend_ok() or ep.desk.late() or (ep.desk.turns_left() <= 8):
        return False
    ep.hunt.rethinks = ep.hunt.rethinks + 1
    a = ep.brain.ask('new_searches', SYS_RETHINK, rethink_prompt(ep), SCHEMA_RETHINK, budget=400, desc='New searches to run against the catalogue.')
    ss = [s for s in str_list([] if not is_map(a) else norm_list(a.get('searches'))) if s][:6]
    if not ss:
        return False
    ep.hunt.search_room = max(ep.hunt.search_room, len(ep.hunt.sent) + len(ss))
    ep.hunt.open_room = max(ep.hunt.open_room, len(ep.desk.pages) + 40)
    add_searches(ep, ss, front=True)
    look(ep, 3, 1)
    return True

def refill(ep, lk, wide):
    pg = ep.desk.pages.get(lk[0])
    title = str((ep.desk.rows.get(lk) or {}).get('title') or '') if not pg else pg['title']
    tw = words(title)
    if 2 > len(tw) or not ep.desk.tool_ok('search'):
        return
    opts = '' if not (pg and lk[1] in pg['variants']) else pg['variants'][lk[1]]['options']
    own = [w for w in words(opts) if not re.fullmatch('[\\d.]+', w)]
    allv = all_values(ep)
    t10, t5, t3 = (' '.join(tw[:10]), ' '.join(tw[:5]), ' '.join(tw[:3]))
    ss = [title, t10]
    if own:
        ss.append(' '.join(own) + ' ' + t10)
    ss += [allv + ' ' + t10, allv + ' ' + t5, allv + ' ' + ep.need.item + ' ' + t3]
    if wide:
        ss.append(allv + ' ' + title)
        ss += shelf_word_searches(ep, 6)
    ss = dedupe([norm_search(s) for s in ss if norm_search(s)])
    acts = [search_action(ep, s) for s in ss]
    lp = ep.desk.price.get(lk)
    label = store_label(ep)
    if wide and label and (lp is not None) and ep.desk.tool_ok('filter'):
        ceil = min(1.1 * lp if ep.need.budget is None else ep.need.budget, 1.1 * lp)
        acts.append(filter_action(ep, label, None, ceil))
        if pg and lower(pg['brand']) not in PLACEHOLDER_BRANDS:
            acts.append(filter_action(ep, label, pg['brand'], ceil))
    ep.desk.send(acts[:ep.desk.group])
    hear_quiet(ep)
    if not ep.desk.over:
        oa = open_actions(ep, 20, len(ep.desk.pages) + 20)
        if oa:
            ep.desk.send(oa[:ep.desk.group])
            hear_quiet(ep)
    judge(ep)



# ======================================================================
# stage: Verifier
# ======================================================================

def rkey_of(ep, r):
    return (r['prop'], r['value'], tuple(r.get('spell') or ()), tuple(r.get('alike') or ()), bool(r.get('filed')))

def req_kind(ep, r):
    v = r['value']
    if has_digit(v):
        return 'amount'
    p = r['prop']
    if is_colour_name(p):
        return 'colour'
    return ('material' if not part_labels(ep, r) else 'fact') if 'material' in p.lower() else 'fact'

def needed_level(ep, r):
    return 3 if req_kind(ep, r) not in ('amount', 'material') else 2

def same_amount(ep, value, spelling):
    vf = fwu(value)
    if not vf:
        return True
    res = re.fullmatch('\\d+(?:\\.\\d+)?(?:\\s*x\\s*\\d+(?:\\.\\d+)?)+', lower(value).strip())
    res_figs = [] if not res else [float(x) for x in re.findall('\\d+(?:\\.\\d+)?', value)]
    for fs, us, _ in fwu(spelling):
        ok = False
        for fv, uv, _ in vf:
            if abs(fv - fs) < 1e-09 and same_unit(uv, us):
                ok = True
                break
            k = metric_scale(uv, us)
            if not (k and abs(fv * k - fs) < 1e-09 * max(1.0, abs(fs))):
                continue
            ok = True
            break
        if not ok and res and any((abs(x - fs) < 1e-09 for x in res_figs)):
            ok = True
        if not ok:
            return False
    return True

def spellings(ep, r):
    key = rkey_of(ep, r)
    c = ep.proof._spell_cache.get(key)
    if c is not None:
        return c
    v = r['value']
    spell = [s for s in r.get('spell') or [] if is_text(s) and s.strip()]
    alike = [s for s in r.get('alike') or [] if is_text(s) and s.strip()]
    if is_colour_name(r['prop']):
        alike = alike + [s for s in shade_names(v) if s not in alike]
    if r.get('filed'):
        own = [v]
        al = spell + alike
    elif not has_digit(v):
        colour = is_colour_name(r['prop'])
        cands = spell + ([] if not colour else alike)
        lv = lower(v)
        close = [c2 for c2 in cands if similarity(lower(c2), lv) >= 0.75]
        for a in alike:
            if a not in close and respelled(lower(a), lv):
                close.append(a)
        own = [v] + close
        al = [s for s in spell if s not in close] + alike
    else:
        if not re.search('\\d\\s*[^\\W\\d_]', lower(v)):
            kept = list(spell)
        else:
            piece = None
            for _, u, _ in fwu(v):
                if not is_piece_unit(u):
                    continue
                piece = u
                break
            kept = []
            foreign = [] if piece else [s for s in spell if not same_amount(ep, v, s) and unrelated_amount(ep, r, s)]
            for s in spell:
                if re.fullmatch('[\\d.,\\s]*', s):
                    continue
                if not same_amount(ep, v, s) and (s not in foreign or not asked_same(ep, r, s, more=foreign, shelf=False)):
                    continue
                if piece and (not (has_digit(s) or any((same_unit(unit_form(w), piece) for w in words(s))))):
                    continue
                kept.append(s)
        own = [v] + kept
        al = list(alike)
    own_f, al_f = ([], [])
    for x in own:
        f = form_of(x)
        if f and f not in own_f:
            own_f.append(f)
    for x in al:
        f = form_of(x)
        if f and f not in al_f:
            al_f.append(f)
    out = (own_f, al_f)
    ep.proof._spell_cache[key] = out
    return out

def other_shade(ep, opts, r):
    if not opts:
        return False
    own, _ = spellings(ep, r)
    vw = set()
    for o in own:
        vw.update(o.split())
    fams = {SHADE_OF[w] for w in vw if w in SHADE_OF}
    if not fams:
        return False
    for part in option_parts(opts):
        for w in part_wordset(part):
            if w in vw:
                continue
            f = SHADE_OF.get(w)
            if f and f not in fams:
                return True
    return False

def shade_kin(ep, r):
    if not is_colour_name(r['prop']):
        return []
    out = []
    for s in shade_names(r['value']):
        f = form_of(s)
        if f and f not in out:
            out.append(f)
    return out

def larger_unit_spellings(ep, r):
    vf = fwu(r['value'])
    if len(vf) != 1:
        return []
    fv, uv, _ = vf[0]
    out = []
    for s in r.get('spell') or []:
        sf = fwu(s)
        if len(sf) != 1:
            continue
        fs, us, _ = sf[0]
        if 0 >= fs or same_unit(uv, us) or metric_scale(uv, us, any_step=True):
            continue
        q = fv / fs
        if 2 <= q and abs(q - round(q)) < 1e-09:
            out.append(s)
    return out

def entries_filed(ep, label):
    key = ('ef', label, ep.desk.page_gen)
    c = ep.proof._cache.get(key)
    if c is not None:
        return c
    out = set()
    for pg in ep.desk.pages.values():
        for lab, val in pg['facts']:
            if lab == label:
                out.update(entries_of(val))
    ep.proof._cache[key] = out
    return out

def head_names_label(ep, head, label, filed):
    lw = set(name_words(label))
    for w in head:
        if any((near_equal(w, l) for l in lw)):
            continue
        if any((w in e.split() for e in filed)):
            return False
    return True

def prop_has_label(ep, r):
    key = ('phl', rkey_of(ep, r), ep.desk.page_gen, shelf_key(ep))
    c = ep.proof._cache.get(key)
    if c is not None:
        return c
    units = set()
    for o in spellings(ep, r)[0]:
        for _, u, _ in fwu(o):
            units.add(u)
    c = False
    for pg in shelf_pages(ep):
        if not any((label_grade(ep, lab, r, units) for lab, _ in pg['facts'])):
            continue
        c = True
        break
    ep.proof._cache[key] = c
    return c

def forms_under(ep, r, label):
    key = ('fu', rkey_of(ep, r), label, ep.desk.page_gen)
    c = ep.proof._cache.get(key)
    if c is not None:
        return c
    own = spellings(ep, r)[0]
    lw = set(name_words(label)) | LABEL_FUNC
    filed = entries_filed(ep, label)
    if any((o in filed for o in own)):
        out = list(own)
    else:
        out = list(own)
        for o in own:
            ws = o.split()
            kept = [w for w in ws if not any((near_equal(w, l) for l in lw))]
            if not (kept and len(ws) > len(kept)):
                continue
            f = ' '.join(kept)
            if f not in out:
                out.append(f)
        if req_kind(ep, r) == 'fact' and (not prop_has_label(ep, r)) and (not any((o in filed for o in out))):
            for o in own:
                ws = o.split()
                for i in range(1, len(ws)):
                    f = ' '.join(ws[i:])
                    if f not in filed:
                        continue
                    if head_names_label(ep, ws[:i], label, filed) and f not in out:
                        out.append(f)
                    break
    ep.proof._cache[key] = out
    return out

def entry_says(ep, entry, forms):
    ew = entry.split()
    for f in forms:
        fw = f.split()
        if fw and all((any((near_equal(w, e) for e in ew)) for w in fw)):
            return True
    return False

def entry_is(ep, entry, label, forms):
    if entry in forms:
        return True
    lw = name_words(label)
    kept = [w for w in entry.split() if not any((near_equal(w, l) for l in lw))]
    e2 = entry if not kept else ' '.join(kept)
    return e2 in forms

def text_words(ep, text):
    out = set()
    for w in words(text):
        out.add(singular(w))
    for w in words(close_up(text)):
        out.add(singular(w))
    return out

def text_says(ep, text, forms):
    tw = text_words(ep, text)
    for f in forms:
        fw = f.split()
        if fw and all((any((near_equal(w, t) for t in tw)) for w in fw)):
            return True
    return False

def says(ep, text, r, loose=False):
    own, al = spellings(ep, r)
    return text_says(ep, text, own if not loose else al)

def says_either(ep, text, r):
    own, al = spellings(ep, r)
    return text_says(ep, text, own) or text_says(ep, text, al)

def states_entry(ep, text, r, label=None):
    own = spellings(ep, r)[0]
    forms = own if not label else forms_under(ep, r, label)
    lw = [] if not label else name_words(label)
    for p in option_pieces(lower(text)):
        for reading in (p, close_up(p)):
            f = ' '.join((singular(w) for w in words(reading)))
            if not f:
                continue
            if f in own or (label and f in forms):
                return True
            if not label:
                continue
            kept = [w for w in f.split() if w not in lw]
            if kept and ' '.join(kept) in forms:
                return True
    return False

def amounts_in(ep, text, r):
    key = ('am', text, rkey_of(ep, r))
    c = ep.proof._cache.get(key)
    if c is not None:
        return c
    own = spellings(ep, r)[0]
    wanted = []
    for o in own:
        for f, u, _ in fwu(o):
            wanted.append((f, u))
    found = [(float(f), unit_form(u)) for f, u in FOUND_RE.findall(lower(text))]
    seen = []
    for _, u in found:
        if u not in seen:
            seen.append(u)
    extra = []
    for f, u in wanted:
        for su in seen:
            k = metric_scale(u, su)
            if k:
                extra.append((round(f * k, 6), su))
    allw = wanted + extra
    wunits = []
    for _, u in allw:
        if u not in wunits:
            wunits.append(u)

    def counts(su, wu):
        if not same_unit(su, wu):
            return False
        if len(wu) == 1 and 1 < len(su):
            longer = [x for x in wunits if 1 < len(x) and same_unit(x, wu)]
            if longer:
                return any((same_unit(su, x) or similarity(su, x) >= 0.75 for x in longer))
        return True
    val, oth = ([], [])
    for f, su in found:
        m = [(wf, wu) for wf, wu in allw if counts(su, wu)]
        if not m:
            continue
        if any((abs(f - wf) < 1e-09 for wf, _ in m)):
            val.append((f, su))
        else:
            oth.append((f, su))
    out = (val, oth)
    ep.proof._cache[key] = out
    return out

def converted(ep, text, r):
    vf = fwu(r['value'])
    if len(vf) != 1:
        return False
    fv, uv, sv = vf[0]
    dv = decimals_of(sv)
    tf = None
    for s in r.get('spell') or []:
        sf = fwu(s)
        if len(sf) != 1 or len(re.findall('\\d+(?:\\.\\d+)?', s)) != 1:
            continue
        fs, us, ss = sf[0]
        if decimals_of(ss) >= dv or same_unit(us, uv) or metric_scale(us, uv, any_step=True):
            continue
        if tf is None:
            tf = fwu(text)
        if any((abs(f - fs) < 1e-09 and same_unit(u, us) for f, u, _ in tf)):
            return True
    return False

HYPHEN_AMOUNT_RE = re.compile('(?<![^\\W_]|[.])(\\d+(?:\\.\\d+)?)-([^\\W\\d_]+)')

def unhyphen(text):
    return HYPHEN_AMOUNT_RE.sub(' ', lower(text))

def has_amount(ep, text, r):
    if not text:
        return False
    val, oth = amounts_in(ep, text, r)
    if val:
        return True
    if not oth and (says(ep, unhyphen(text), r) or converted(ep, text, r)):
        return True
    v = r['value'].strip()
    if re.fullmatch('\\d+(?:\\.\\d+)?', v):
        pw = [w for w in words(r['prop'].replace('_', ' ')) if 3 <= len(w)]
        for m in re.finditer('(?<![^\\W_])(?<![\\d.])' + re.escape(v) + ' ?([^\\W\\d_]+)', lower(text)):
            u = m.group(1)
            if any((same_unit(u, w) for w in pw)):
                return True
    return False

def another_amount(ep, text, r):
    if not text:
        return False
    val, oth = amounts_in(ep, text, r)
    return bool(oth) and (not val)

def both_amounts(ep, text, r):
    val, oth = amounts_in(ep, text, r)
    return bool(val) and bool(oth)

def both_amounts_alike(ep, text, r):
    val, oth = amounts_in(ep, text, r)
    return bool(val) and any((o[1] == v[1] for v in val for o in oth))

def unit_in_label(ep, r, label):
    own = spellings(ep, r)[0]
    units = set()
    for o in own:
        for _, u, _ in fwu(o):
            if not is_piece_unit(u):
                units.add(u)
    lw = {unit_form(w) for w in name_words(label)}
    return bool(units & lw)

def named_otherwise(ep, opts, r):
    pw = [w for w in name_words(r['prop']) if 5 <= len(w)]
    if not pw or not opts:
        return False
    for part in split_entries(lower(opts)):
        if not has_digit(part) or has_amount(ep, part, r):
            continue
        for w in words(part):
            if 4 <= len(w) and any((similarity(w, p) >= 0.8 for p in pw)):
                return True
    return False

def sides_unit(ep, unit):
    key = ('sides', unit, ep.desk.page_gen, shelf_key(ep))
    c = ep.proof._cache.get(key)
    if c is not None:
        return c
    res = False
    for pg in shelf_pages(ep):
        texts = [pg['title']] + [v['options'] for v in pg['variants'].values()] + [val for _, val in pg['facts']]
        for t in texts:
            for m in MEAS_RE.finditer(lower(t)):
                span = m.group(0)
                pieces = [p for p in re.split('\\s*[*×]\\s*|(?<=[\\d\\s])x|x(?=[\\d\\s])', span) if p.strip()]
                pu = []
                for p in pieces:
                    mm = re.match('\\s*(\\d+(?:\\.\\d+)?)\\s*([^\\W\\d_]*)', p)
                    if mm:
                        pu.append(mm.group(2))
                if 2 > len(pu) or not pu[-1]:
                    continue
                if not same_unit(pu[-1], unit):
                    continue
                if not (3 <= len(pu) or all((x and same_unit(x, unit) for x in pu))):
                    continue
                res = True
                break
            if res:
                break
        if res:
            break
    ep.proof._cache[key] = res
    return res

def unit_labelled(ep, pg, r, facts, any_measure=False):
    vf = fwu(r['value'])
    if len(vf) != 1:
        return False
    fv, uv, _ = vf[0]
    if is_piece_unit(uv):
        return False
    spelled = [uv]
    for s in r.get('spell') or []:
        if same_amount(ep, r['value'], s):
            for _, u, _ in fwu(s):
                if u not in spelled:
                    spelled.append(u)
    pnw = name_words(r['prop'])
    for lab, val in facts:
        ents = entries_of(val)
        if len(ents) != 1 or not re.fullmatch('\\d+(?:\\.\\d+)?', ents[0]):
            continue
        ef = float(ents[0])
        lws = [unit_form(w) for w in words(lab.replace('_', ' '))]
        other = [w for w in lws if not any((same_unit(w, s) for s in spelled)) and (not metric_scale(w, uv))]
        names_other = bool(other) and (not any((any((near_equal(w, p) for p in pnw)) for w in other)))
        for w in lws:
            matched = False
            if any((same_unit(w, s) for s in spelled)) and abs(ef - fv) < 1e-09:
                matched = True
            else:
                k = metric_scale(uv, w)
                if k and abs(fv * k - ef) <= 1e-06 * max(1.0, ef):
                    matched = True
            if matched:
                if any_measure or not names_other or (not (sides_unit(ep, w) or sides_unit(ep, uv))):
                    return True
    return False

def unit_labelled_other(ep, pg, r):
    """A fact whose label names the value's unit (or a metric step of it) and whose entry is a bare figure other
    than the value: the store's own measurement disagrees."""
    vf = fwu(r['value'])
    if len(vf) != 1:
        return False
    fv, uv, _ = vf[0]
    if is_piece_unit(uv):
        return False
    for lab, val in pg['facts']:
        ents = entries_of(val)
        if len(ents) != 1 or not re.fullmatch('\\d+(?:\\.\\d+)?', ents[0]):
            continue
        ef = float(ents[0])
        for w in words(lab.replace('_', ' ')):
            w = unit_form(w)
            if len(w) > 3 or not (same_unit(w, uv) or metric_scale(uv, w)):
                continue
            k = 1.0 if same_unit(w, uv) else metric_scale(uv, w)
            if abs(fv * k - ef) > 1e-06 * max(1.0, ef):
                return True
    return False

def states_in_own_unit(ep, text, r):
    """The text states the value in the unit the shopper used (an option saying 250ml for 250 ml)."""
    vf = fwu(r['value'])
    if len(vf) != 1:
        return False
    _, uv, _ = vf[0]
    val, _ = amounts_in(ep, text, r)
    return any((same_unit(u, uv) for _, u in val))

def unrelated_amount(ep, r, text):
    vf = fwu(r['value'])
    tf = fwu(text)
    if len(vf) != 1 or len(tf) != 1 or (not re.fullmatch('\\s*\\d+(?:\\.\\d+)?\\s*[^\\W\\d_]+\\.?\\s*', lower(text))):
        return False
    return not (same_unit(vf[0][1], tf[0][1]) or metric_scale(vf[0][1], tf[0][1], any_step=True) is not None)

def asked_same(ep, r, text, more=(), shelf=True):
    """For an entry stating one amount in a unit the code cannot relate to the wanted one, the model's yes or no.
    One call settles every such entry the shelf shows under the requirement's labels (or, without the shelf,
    the other texts given)."""
    if not unrelated_amount(ep, r, text):
        return False
    want = lower(r['value'])
    key = ('same?', want, lower(collapse(text)))
    if key in ep.proof._cache:
        return ep.proof._cache[key]
    batch = [collapse(text)]
    for m in more:
        e = collapse(m)
        if e not in batch and ('same?', want, lower(e)) not in ep.proof._cache and unrelated_amount(ep, r, e):
            batch.append(e)
    for pg in ep.desk.pages.values() if shelf else ():
        for lab, val in named_facts(ep, pg, r):
            if len(entries_of(val)) != 1:
                continue
            e = collapse(val)
            if e not in batch and ('same?', want, lower(e)) not in ep.proof._cache and unrelated_amount(ep, r, e):
                batch.append(e)
    batch = batch[:16]
    for e in batch:
        ep.proof._cache[('same?', want, lower(e))] = False
    if SAME_CALLS_MAX <= ep.proof.same_calls or not ep.brain.spend_ok():
        return False
    ep.proof.same_calls += 1
    listing = '\n'.join(('%d. %s' % (i + 1, e[:60]) for i, e in enumerate(batch)))
    a = ep.brain.ask('same_amount', SYS_SAME, 'Wanted amount: %s\nAmounts:\n%s' % (r['value'], listing), SCHEMA_SAME, budget=80, desc='Which listed amounts equal the wanted one.')
    for n in norm_list(a.get('same')) if is_map(a) else []:
        k = None if isinstance(n, bool) or not re.fullmatch('\\d+', str(n).strip()) else int(str(n).strip())
        if k and k <= len(batch):
            ep.proof._cache[('same?', want, lower(batch[k - 1]))] = True
    return ep.proof._cache[key]

def larger_unit_entry(ep, r, label, entry_text):
    lus = larger_unit_spellings(ep, r)
    if not lus:
        return False
    for s in lus:
        r2 = {'prop': r['prop'], 'value': s, 'spell': [], 'alike': [], 'filed': False}
        if not has_amount(ep, entry_text, r2):
            continue
        for pg in ep.desk.pages.values():
            for lab, val in pg['facts']:
                if lab == label and has_amount(ep, val, r) and (not amounts_in(ep, val, r)[1]):
                    return False
        return True
    return False

def part_labels(ep, r):
    key = ('pl', r['prop'], ep.desk.page_gen)
    c = ep.proof._cache.get(key)
    if c is not None:
        return c
    pn = set(name_words(r['prop']))
    part = pn - {'material', 'type'}
    out = []
    if part:
        for pg in ep.desk.pages.values():
            for lab, _ in pg['facts']:
                ln = set(name_words(lab))
                if ln and pn >= ln and ln & part and (lab not in out):
                    out.append(lab)
    ep.proof._cache[key] = out
    return out

def label_grade(ep, label, r, own_units):
    lraw = words(label.replace('_', ' '))
    praw = words(r['prop'].replace('_', ' '))
    ln, pn = (set(name_words(label)), set(name_words(r['prop'])))
    if not ln or not pn:
        return None
    if lraw == praw:
        return 1
    if ln == pn:
        return 2
    if pn > ln or ln > pn:
        extra = ln - pn | pn - ln
        return 3 if all((unit_form(e) in own_units for e in extra)) else 4
    return None

def own_labels(ep, r):
    key = ('ol', r['prop'], r['value'], len(r.get('spell') or []), ep.desk.page_gen, shelf_key(ep))
    c = ep.proof._cache.get(key)
    if c is not None:
        return c
    kind = req_kind(ep, r)
    spages = shelf_pages(ep)
    own_units = set()
    for o in spellings(ep, r)[0]:
        for _, u, _ in fwu(o):
            own_units.add(u)
    grades = {}
    counts = {}
    labels_seen = []
    for pg in spages:
        for lab, val in pg['facts']:
            if lab in labels_seen:
                continue
            labels_seen.append(lab)
            g = label_grade(ep, lab, r, own_units)
            if g:
                grades[lab] = g
    for lab in labels_seen:
        n = 0
        forms = None
        for pg in spages:
            for l2, val in pg['facts']:
                if l2 != lab:
                    continue
                ents = entries_of(val)
                if len(ents) != 1:
                    continue
                if forms is None:
                    forms = forms_under(ep, r, lab)
                if entry_is(ep, ents[0], lab, forms):
                    n = n + 1
        counts[lab] = n
    if kind == 'fact' and 'material' in r['prop'].lower() and part_labels(ep, r):
        own = list(part_labels(ep, r))
    elif kind != 'amount':
        own = [l for l in labels_seen if l in grades]
    elif not grades:
        own = []
    else:
        best = min(grades.values())
        own = [l for l in labels_seen if grades.get(l) == best]
    held = []
    if kind != 'colour' and (not any((counts.get(l, 0) > 0 for l in own))):
        mx = 0 if not counts else max(counts.values())
        if 2 <= mx:
            held = [l for l in labels_seen if 2 <= counts[l] and counts[l] >= mx / 3.0 and (l not in own)]
        if kind == 'material' or 'material' in lower(r['prop']):
            held = [l for l in held if 'type' not in name_words(l)]
        if kind == 'amount':
            held = [l for l in held if amount_label(ep, l, spages)]
    sw = set()
    both = set(own) | set(held)
    for pg in spages:
        for lab, val in pg['facts']:
            if lab in both:
                for e in entries_of(val):
                    if len(e.split()) == 1:
                        sw.add(e)
        if kind == 'colour':
            for v in pg['variants'].values():
                for e in entries_of(v['options']):
                    if len(e.split()) == 1 and e.isalpha() and (3 <= len(e)):
                        sw.add(e)
    out = (own, held, sw)
    ep.proof._cache[key] = out
    return out

def amount_label(ep, label, spages):
    ents = [e for pg in spages for lab, val in pg['facts'] if lab == label for e in entries_of(val)]
    if not ents:
        return False
    pure = sum((1 for e in ents if e.split() and all((has_digit(w) or (len(w) <= 4 and e.split().index(w) > 0 and has_digit(e.split()[e.split().index(w) - 1])) for w in e.split()))))
    return pure * 2 >= len(ents)

def named_facts(ep, pg, r):
    own, held, _ = own_labels(ep, r)
    both = set(own) | set(held)
    return [(lab, val) for lab, val in pg['facts'] if lab in both]

def own_named_labels(ep, pg, r):
    pn = set(name_words(r['prop']))
    if not pn:
        return []
    vw = set(sing_words(r['value']))
    if vw and vw <= shelf_name_words(ep):
        return []
    praw = words(r['prop'].replace('_', ' '))
    out = [lab for lab, val in pg['facts'] if entries_of(val) if words(lab.replace('_', ' ')) == praw or set(name_words(lab)) == pn]
    return out

def named_exactly_on_shelf(ep, r):
    praw = words(r['prop'].replace('_', ' '))
    n = 0
    for pg in shelf_pages(ep):
        if any((words(lab.replace('_', ' ')) == praw for lab, _ in pg['facts'])):
            n = n + 1
    return 2 <= n

def lacks_own_name(ep, pg, var, r):
    praw = words(r['prop'].replace('_', ' '))
    if any((words(lab.replace('_', ' ')) == praw for lab, _ in pg['facts'])):
        return False
    return False if var['options'] and says(ep, var['options'], r) else named_exactly_on_shelf(ep, r)

def filed_elsewhere(ep, pg, r, alike=False):
    named = {lab for lab, _ in named_facts(ep, pg, r)}
    pn = set(name_words(r['prop'])) - {'type'}
    for lab, val in pg['facts']:
        if lab in named:
            continue
        ents = entries_of(val)
        if len(ents) == 1 and entry_is(ep, ents[0], lab, forms_under(ep, r, lab)):
            if not alike or set(name_words(lab)) & pn:
                return True
    return False

def shelf_name_words(ep):
    if named_shelf(ep):
        return set(name_words(named_shelf(ep)))
    return set(name_words(ep.need.category)) if ep.need.category else set(name_words(ep.need.item))

def nearness(ep, label, r):
    pn = set(name_words(r['prop']))
    ln = set(name_words(label))
    shared = len(pn & ln)
    extra = ln - pn
    dept = bool(extra) and all((e in shelf_name_words(ep) for e in extra))
    return (shared - len(extra) if not dept else shared, 0 if not dept else 1, shared)

def nearest_verdict(ep, pg, r):
    named = {lab for lab, _ in named_facts(ep, pg, r)}
    pn = set(name_words(r['prop']))
    agree, differ, contra = (None, None, None)
    for lab, val in pg['facts']:
        ents = entries_of(val)
        if not ents:
            continue
        forms = forms_under(ep, r, lab)
        only_is = len(ents) == 1 and entry_is(ep, ents[0], lab, forms)
        bearing = only_is or lab in named or len(set(name_words(lab)) & pn) >= 2
        if not bearing:
            continue
        nr = nearness(ep, lab, r)
        if only_is or (len(ents) == 1 and entry_says(ep, ents[0], forms)):
            if agree is None or agree < nr:
                agree = nr
        else:
            if differ is None or differ < nr:
                differ = nr
            if not any((entry_is(ep, e, lab, forms) for e in ents)):
                if contra is None or contra < nr:
                    contra = nr
    if agree is None:
        return 0 if differ is None else -1
    if differ is None:
        return 1
    if agree == differ and (contra is None or agree > contra):
        return 1
    if differ < agree:
        return 1
    return -1 if agree < differ else 0

def firmness(ep, pg, var, r):
    s = 0
    for lab, val in named_facts(ep, pg, r):
        ents = entries_of(val)
        if len(ents) != 1:
            continue
        forms = forms_under(ep, r, lab)
        s = s + 1 if entry_is(ep, ents[0], lab, forms) else s + 0 if entry_says(ep, ents[0], forms) else s - 1
    if var['options'] and states_entry(ep, var['options'], r):
        s = s + 1
    return s

def other_filed_values(ep, r):
    key = ('ofv', rkey_of(ep, r), ep.desk.page_gen, shelf_key(ep))
    c = ep.proof._cache.get(key)
    if c is not None:
        return c
    own, held, _ = own_labels(ep, r)
    both = set(own) | set(held)
    under_own, under_other = (set(), set())
    for pg in shelf_pages(ep):
        for lab, val in pg['facts']:
            (under_other if lab not in both else under_own).update(entries_of(val))
    iw = {singular(w) for w in item_words(ep)}
    so, sa = spellings(ep, r)
    out = []
    for e in under_own:
        if e in under_other:
            continue
        ws = e.split()
        if not ws or any((3 > len(w) for w in ws)):
            continue
        if all((w in iw for w in ws)):
            continue
        if entry_says(ep, e, so) or entry_says(ep, e, sa):
            continue
        out.append(e)
    out.sort()
    ep.proof._cache[key] = out
    return out

def options_name_other(ep, pg, var, r):
    opts = var['options']
    if not opts:
        return False
    segs = [s for s in split_entries(lower(opts)) if re.search('[^\\W\\d_]{3,}', s)]
    if not segs:
        return False
    if any((says_either(ep, s, r) for s in segs)) or says_either(ep, pg['title'], r):
        return False
    aside = set()
    for o in ep.need.reqs:
        if o is r:
            continue
        for f in spellings(ep, o)[0]:
            aside.update(f.split())
    tw = text_words(ep, pg['title'])
    for s in segs:
        sw = text_words(ep, s)
        for fv in other_filed_values(ep, r):
            fw = fv.split()
            if not all((any((near_equal(w, x) for x in sw)) for w in fw)):
                continue
            rest = [w for w in fw if w not in aside]
            if not rest:
                continue
            if not all((w in tw for w in rest)):
                return True
    return False

def left_out(ep, pg, r):
    _, held, _ = own_labels(ep, r)
    if 2 > len(held):
        return False
    labs = {lab for lab, val in pg['facts'] if entries_of(val)}
    return any((h not in labs for h in held))

def gainsaid(ep, pg, r):
    for lab, val in named_facts(ep, pg, r):
        ents = entries_of(val)
        if len(ents) == 1 and (not entry_says(ep, ents[0], forms_under(ep, r, lab))):
            return True
    return False

def plainness(ep, pid, sku, r):
    pg = ep.desk.pages.get(pid)
    if not pg or sku not in pg['variants']:
        return 0
    var = pg['variants'][sku]
    mark = ep.proof.names_marks.get((pid, sku, r['prop'].lower(), r['value'].lower()))
    key = ('pl', pid, sku, rkey_of(ep, r), mark, ep.desk.page_gen, shelf_key(ep), taken_back_of(ep, r))
    c = ep.proof._cache.get(key)
    if c is not None:
        return c
    kind = req_kind(ep, r)
    try:
        lv = _plain_amount(ep, pg, var, r) if kind == 'amount' else _plain_colour(ep, pg, var, r, mark) if kind == 'colour' else _plain_fact(ep, pg, var, r) if kind != 'material' else _plain_material(ep, pg, var, r, mark)
    except Exception:
        lv = 0
    ep.proof._cache[key] = lv
    return lv

def _prep(ep, pg, var, r, only=None):
    facts = named_facts(ep, pg, r)
    if only:
        facts = [(lab, val) for lab, val in facts if lab in only]
    single = []
    listed = []
    for lab, val in facts:
        ents = entries_of(val)
        if len(ents) == 1:
            single.append((lab, val, ents[0]))
        elif 1 < len(ents):
            for e in ents:
                listed.append((lab, e))
    stated = any((entry_says(ep, e, forms_under(ep, r, lab)) for lab, _, e in single))
    lst = any((entry_says(ep, e, forms_under(ep, r, lab)) for lab, e in listed))
    return (facts, single, listed, stated, lst)

def _plain_amount(ep, pg, var, r):
    opts, title = (var['options'], pg['title'])
    facts, single, listed, stated, lst = _prep(ep, pg, var, r)
    if opts and (another_amount(ep, opts, r) or named_otherwise(ep, opts, r)):
        return -1
    if unit_labelled_other(ep, pg, r) and (not opts or not states_in_own_unit(ep, opts, r)):
        return -1
    if opts and has_amount(ep, opts, r):
        return 3 if not both_amounts(ep, opts, r) else 1
    vf = fwu(r['value'])
    first = None if not vf else vf[0][0]
    if first is None:
        fl = re.findall('\\d+(?:\\.\\d+)?', r['value'])
        first = None if not fl else float(fl[0])
    bare = [(lab, val, e) for lab, val, e in single if re.fullmatch('\\d+(?:\\.\\d+)?', e) and first is not None and (abs(float(e) - first) < 1e-09)]
    if bare and any((unit_in_label(ep, r, lab) for lab, _, _ in bare)):
        return 3
    title_other = another_amount(ep, title, r)
    for lab, val, e in single:
        if has_amount(ep, val, r) and (not amounts_in(ep, val, r)[1]):
            return 1 if title_other else 3
    for lab, val, e in single:
        if has_amount(ep, val, r) and amounts_in(ep, val, r)[1]:
            return 1
    if bare:
        return 1 if not has_amount(ep, title, r) else 2
    if any((has_digit(e) for _, _, e in single)):
        if unit_labelled(ep, pg, r, [(lab, val) for lab, val, _ in single]):
            return 3
        if any((larger_unit_entry(ep, r, lab, val) for lab, val, _ in single)):
            return 3
        return 3 if any((asked_same(ep, r, val) for lab, val, _ in single)) else -1
    if unit_labelled(ep, pg, r, pg['facts']):
        return 3
    if has_amount(ep, title, r) and (not both_amounts_alike(ep, title, r)):
        return 2 if not both_amounts(ep, title, r) else 1
    if another_amount(ep, title, r) and (not has_amount(ep, opts, r)):
        return -1
    if both_amounts_alike(ep, title, r) and (not has_amount(ep, opts, r)):
        return 1
    for lab, val in pg['facts']:
        if amounts_in(ep, val, r)[1]:
            continue
        for e in entries_of(val):
            if len(re.findall('\\d+(?:\\.\\d+)?', e)) == 1 and has_amount(ep, e, r):
                return 2 if amount_label(ep, lab, shelf_pages(ep)) else 1
    return 1 if lst or any((has_amount(ep, val, r) for _, val in pg['facts'])) or unit_labelled(ep, pg, r, pg['facts'], any_measure=True) else 0

def _plain_colour(ep, pg, var, r, mark):
    opts = var['options']
    if other_shade(ep, opts, r):
        return -1
    own, al = spellings(ep, r)
    facts, single, listed, stated, lst = _prep(ep, pg, var, r)
    _, _, shelfw = own_labels(ep, r)
    parts = [] if not opts else [part_wordset(p) for p in option_parts(opts)]
    vwords = set()
    for o in own:
        vwords.update(o.split())
    naming = [ps for ps in parts if any((o.split() and all((w in ps for w in o.split())) for o in own))]
    if naming and second_colour(ep, r, parts, own, al):
        return -1
    if naming:
        alone = False
        for ps in naming:
            rest = [w for w in ps if w not in vwords]
            bad = [w for w in rest if w in shelfw or (w.isalpha() and 3 <= len(w) and (not plain_size_code(w)))]
            if bad:
                continue
            alone = True
            break
        if not alone and mark == 'among':
            return -1
        return 3 if alone and mark not in ('among', 'other') else 1
    if opts:
        for p in option_parts(opts):
            for sub in re.split('[^\\w.\\-]+', p):
                sw = {singular(w) for w in words(sub)}
                if any((o.split() and all((w in sw for w in o.split())) for o in own)):
                    return 1
        squash = lower(opts).replace(' ', '')
        if any((o.replace(' ', '') and o.replace(' ', '') in squash for o in own)):
            return -1
    if stated:
        return 3 if not opts else 1
    tb = taken_back_of(ep, r)
    if tb and parts:
        tf = form_of(tb).split()
        if tf and any((all((w in ps for w in tf)) for ps in parts)):
            return -1
    kin = [ps for ps in parts if any((a.split() and all((w in ps for w in a.split())) for a in al))]
    if kin and second_colour(ep, r, parts, own, al):
        return -1
    fam = [form_of(s) for s in shade_names(r['value'])]
    if not kin and gainsaid(ep, pg, r) and (not any((entry_says(ep, e, fam) for lab, val in facts for e in entries_of(val)))):
        return -1
    if kin:
        fam = shade_kin(ep, r)
        kw = set(vwords)
        for a in fam:
            kw.update(a.split())
        for ps in kin:
            if not any((a.split() and all((w in ps for w in a.split())) for a in fam)):
                continue
            rest = [w for w in ps if w not in kw]
            if [w for w in rest if w in shelfw or (w.isalpha() and 3 <= len(w) and (not plain_size_code(w)))]:
                continue
            if mark not in ('among', 'other'):
                return 3
            break
        return 1
    if mark in ('only', 'among'):
        return 0
    if opts:
        return -1
    return 1 if lst else 0

def second_colour(ep, r, parts, own, al):
    """Whether the options name a colour other than the wanted one (its shades aside) anywhere."""
    mine = set()
    for f in list(own) + list(al):
        mine.update(f.split())
    fams = {SHADE_OF[w] for w in mine if w in SHADE_OF}
    known = colour_label_entries(ep, r)
    for ps in parts:
        for w in ps:
            if w in mine or not w.isalpha() or 3 > len(w) or is_colour_name(w):
                continue
            f = SHADE_OF.get(w)
            if f is not None:
                if f not in fams:
                    return True
                continue
            if w in known and w not in mine:
                return True
    return False

def _plain_material(ep, pg, var, r, mark):
    own, al = spellings(ep, r)
    own_labs = own_labels(ep, r)[0]
    facts, single, listed, stated, lst = _prep(ep, pg, var, r, own_labs or None)
    if not own_labs and var['options']:
        parts = [part_wordset(p) for p in option_parts(var['options'])]
        if parts and (not any((o.split() and all((w in ps for w in o.split())) for o in own for ps in parts))) and any((a.split() and all((w in ps for w in a.split())) for a in al for ps in parts)):
            return 1
    exactly = any((entry_is(ep, e, lab, forms_under(ep, r, lab)) and '+' not in val and ('&' not in val) for lab, val, e in single))
    if stated and exactly:
        return 3
    if stated:
        return 1
    if mark == 'among':
        return 1
    if mark == 'other':
        return -1
    contrary = any((set(name_words(lab)) <= {'material', 'type'} for lab, _, _ in single))
    if contrary:
        vw0 = set()
        for o in own:
            vw0.update(o.split())
        alike0 = [a for a in al if not set(a.split()) < vw0]
        for lab, val, e in single:
            lw = name_words(lab)
            e2 = ' '.join((w for w in e.split() if w not in lw))
            if e in alike0 or (e2 and e2 in alike0):
                return 1
        if not (var['options'] and text_says(ep, var['options'], own)):
            return -1
    title = pg['title']
    if mark == 'only':
        return 2 if (text_says(ep, title, own + al) or text_says(ep, var['options'], own + al)) else 0
    if text_says(ep, title, own):
        _, _, shelfw = own_labels(ep, r)
        vwords = set()
        for o in own:
            vwords.update(o.split())
        tw = {singular(w) for w in words(title)}
        return 1 if any((w in shelfw and w not in vwords for w in tw)) else 2
    if lst or text_says(ep, title, al):
        return 1
    vw = set()
    for o in own:
        vw.update(o.split())
    alike_set = [a for a in al if not set(a.split()) < vw]
    for lab, val, e in single:
        lw = name_words(lab)
        e2 = ' '.join((w for w in e.split() if w not in lw))
        if e in alike_set or (e2 and e2 in alike_set):
            return 1
    if contrary:
        return -1
    return 1 if any((text_says(ep, val, own) for _, val in pg['facts'])) else 0

def _plain_fact(ep, pg, var, r):
    own, al = spellings(ep, r)
    if options_name_other(ep, pg, var, r):
        return -1
    if lacks_own_name(ep, pg, var, r):
        return -1
    facts, single, listed, stated, lst = _prep(ep, pg, var, r, own_named_labels(ep, pg, r))
    if stated:
        return 3 if any((entry_is(ep, e, lab, forms_under(ep, r, lab)) for lab, _, e in single)) else 1
    if lst:
        return 1
    for lab, val in facts:
        for e in entries_of(val):
            if entry_says(ep, e, al):
                return 1
    if facts:
        return -1 if not filed_elsewhere(ep, pg, r, alike=True) else 1
    if filed_elsewhere(ep, pg, r):
        return 1
    ownl, held, _ = own_labels(ep, r)
    if ownl:
        return -1
    if held:
        return 0
    return 1 if any((text_says(ep, val, own) for _, val in pg['facts'])) or text_says(ep, pg['title'], own) else 0

def named_shelf(ep):
    key = ('ns', ep.desk.page_gen, ep.proof.limit_reply)
    c = ep.proof._cache.get(key)
    if c is not None:
        return c or None
    req_key = label_key(ep.need.request)
    reply_key = '' if not ep.proof.limit_reply else label_key(ep.proof.limit_reply)
    own_words = {label_key(ep.need.category), label_key(ep.need.item)} - {''}
    seen = {}
    told = {}
    order = []
    for pid in ep.desk.page_order:
        pg = ep.desk.pages.get(pid)
        if not pg or not pg['path']:
            continue
        lab = pg['path'][-1]
        k = label_key(lab)
        if not k:
            continue
        if key_inside(k, req_key):
            if lab not in seen:
                order.append(lab)
            seen[lab] = seen.get(lab, 0) + 1
        if reply_key and key_inside(k, reply_key):
            told[lab] = told.get(lab, 0) + 1
    res = ''
    if told:
        res = sorted(told, key=lambda l: (-len(label_key(l).split()), -told[l]))[0]
    elif seen:
        res = sorted(order, key=lambda l: (-len(label_key(l).split()), 1 if label_key(l) not in own_words else 0, -seen[l], order.index(l)))[0]
    ep.proof._cache[key] = res
    return res or None

def shelf_key(ep):
    return named_shelf(ep) or ''

def wanted_keys(ep):
    ns = named_shelf(ep)
    return {label_key(ns)} if ns else {label_key(ep.need.category), label_key(ep.need.item)} - {''}

def on_shelf(ep, pg):
    wk = wanted_keys(ep)
    return False if not wk else any((label_key(l) in wk for l in pg['path']))

def any_on_shelf(ep):
    key = ('aos', ep.desk.page_gen, shelf_key(ep))
    c = ep.proof._cache.get(key)
    if c is None:
        c = any((on_shelf(ep, pg) for pg in ep.desk.pages.values()))
        ep.proof._cache[key] = c
    return c

def shelf_pages(ep):
    key = ('sp', ep.desk.page_gen, shelf_key(ep))
    c = ep.proof._cache.get(key)
    if c is None:
        c = [ep.desk.pages[p] for p in ep.desk.page_order if p in ep.desk.pages and on_shelf(ep, ep.desk.pages[p])]
        if not c:
            c = [ep.desk.pages[p] for p in ep.desk.page_order if p in ep.desk.pages]
        ep.proof._cache[key] = c
    return c

def shelf_ok(ep, pg):
    return on_shelf(ep, pg) or not any_on_shelf(ep)

def affordable(ep, lk):
    if lk in ep.pick.lost:
        return False
    st = ep.desk.stock.get(lk)
    if st is False:
        return False
    if ep.need.budget is None:
        return True
    p = ep.desk.price.get(lk)
    return True if p is None else p <= ep.need.budget + TOL

def on_sale(ep, lk):
    if ep.desk.stock.get(lk) is False:
        return False
    if ep.need.budget is None:
        return True
    p = ep.desk.price.get(lk)
    return True if p is None else p <= ep.need.budget + TOL

def slightly_over(ep, lk, reach=NEAREST_REACH):
    if ep.need.budget is None or lk in ep.pick.lost or ep.desk.stock.get(lk) is False:
        return False
    p = ep.desk.price.get(lk)
    return False if p is None else ep.need.budget + TOL < p <= ep.need.budget * reach + TOL

def carries_brand(ep, pg):
    if not ep.need.brand:
        return True
    bw = set(words(pg.get('brand') or ''))
    return all((w in bw for w in words(ep.need.brand)))

def item_words(ep):
    phrase = ep.need.category or ep.need.item
    return [w for w in words(phrase) if 3 <= len(w) and w not in JOIN_WORDS]

def row_score(ep, lk, reqs=None):
    reqs = reqs if reqs is not None else ep.need.reqs
    row = ep.desk.rows.get(lk) or {}
    title = str(row.get('title') or '')
    ts = stems(title)
    s = 0
    if lk in ep.desk.shelf_mark:
        s = s + 4
    for r in reqs:
        vw = form_of(r['value']).split()
        alts = [form_of(x).split() for x in (r.get('spell') or []) + (r.get('alike') or [])]
        if vw and all((w in ts for w in vw)) or any((a and all((w in ts for w in a)) for a in alts)):
            s = s + 3
        elif any((w in ts for w in vw)):
            s = s + 1
    for w in item_words(ep):
        if singular(w) in ts:
            s = s + 1
    lt = lower(title)
    fit_titles = fit_word_titles(ep)
    if lt in fit_titles or lt in ep.hunt.kin_done or lt in ep.hunt.probed:
        s = s + 20
    else:
        sku = lk[1]
        if '-' in sku:
            base = sku.rsplit('-', 1)[0]
            if base in fit_sku_bases(ep):
                s = s + 20
    if lk in ep.need.named:
        s = s + 50
    return s

def fit_word_titles(ep):
    out = set()
    for lk in ep.proof.verdicts:
        if not fits_words(ep, lk):
            continue
        pg = ep.desk.pages.get(lk[0])
        if pg:
            out.add(lower(pg['title']))
    return out

def fit_sku_bases(ep):
    out = set()
    for lk in ep.proof.verdicts:
        if fits_words(ep, lk) and '-' in lk[1]:
            out.add(lk[1].rsplit('-', 1)[0])
    return out

def open_actions(ep, limit, allowance=None, reqs=None, only=None):
    if allowance is None:
        allowance = ep.hunt.open_room
    pool = []
    for lk in ep.desk.row_order:
        if lk[0] in ep.desk.pages:
            continue
        if only is not None and lk not in only:
            continue
        if affordable(ep, lk) or slightly_over(ep, lk, OPEN_REACH):
            pool.append(lk)
    if ep.need.named:
        npids = [p for p, _ in ep.need.named]
        first = []
        for p in npids:
            if p not in ep.desk.pages and p not in first:
                first.append(p)
        rest = [lk[0] for lk in pool if lk in ep.need.named]
        pids = first + rest
    else:
        ct = ep.need.change_turn

        def key(lk):
            sc = row_score(ep, lk, reqs)
            if ep.need.budget is not None and ep.desk.price.get(lk) is not None and (ep.desk.price[lk] > ep.need.budget + TOL):
                sc -= 2
            fresh = 1 if not (ct is not None and ep.desk.row_turn.get(lk, -1) >= ct) else 0
            return (fresh, -sc)
        pool = sorted(pool, key=key)
        pids = [lk[0] for lk in pool]
    out = []
    for p in pids:
        if p not in out and p not in ep.desk.pages:
            out.append(p)
    n = max(0, min(limit, allowance - len(ep.desk.pages)))
    out = out[:n]
    acts = []
    if not ep.desk.tool_ok('compare'):
        for p in out:
            acts.append(('view', {'product_id': p}))
    else:
        acts.extend((('compare', {'product_ids': out[i:i + COMPARE_BATCH]}) for i in range(0, len(out), COMPARE_BATCH)))
    return acts

def candidates(ep):
    any_shelf = any_on_shelf(ep)
    out = []
    for pid in ep.desk.page_order:
        pg = ep.desk.pages.get(pid)
        if not pg:
            continue
        if any_shelf and (not on_shelf(ep, pg)):
            continue
        for sku in pg['vorder']:
            lk = (pid, sku)
            if ep.need.named and lk not in ep.need.named:
                continue
            if affordable(ep, lk) or slightly_over(ep, lk, NEAREST_REACH):
                out.append(lk)
    return out

def card(ep, n, lk, reqs=None):
    reqs = reqs if reqs is not None else ep.need.reqs
    pg = ep.desk.pages[lk[0]]
    var = pg['variants'].get(lk[1]) or {'options': ''}
    p = ep.desk.price.get(lk)
    cat = '-' if not pg['path'] else ' > '.join(pg['path'][-2:])
    rprops = set()
    rvals = set()
    for r in reqs:
        rprops.update(name_words(r['prop']))
        rvals.update((singular(w) for w in words(r['value'])))
    close, other = ([], [])
    for lab, val in pg['facts']:
        if set(name_words(lab)) & rprops or {singular(w) for w in words(val)} & rvals:
            close.append('%s = %s' % (lab, val[:110]))
        elif 5 > len(other):
            other.append('%s = %s' % (lab, val[:36]))
    facts = '; '.join(close + other) or '-'
    line = '[%d] %s | options: %s | price: %s | category: %s | brand: %s | facts: %s' % (n, pg['title'][:150], var['options'] or '-', '?' if p is None else fmt_num(p), cat, pg['brand'] or '-', facts)
    for i, r in enumerate(reqs):
        nf = named_facts(ep, pg, r)
        if nf:
            line += ' || facts filed for requirement %d: %s' % (i + 1, '; '.join(('%s = %s' % (lab, val[:110]) for lab, val in nf)))
    return line

def req_list_text(ep, reqs=None):
    reqs = reqs if reqs is not None else ep.need.reqs
    return 'Requirements: nothing beyond the kind of item.' if not reqs else 'Requirements:\n' + '\n'.join(('%d. %s: %s' % (i + 1, r['prop'], r['value']) for i, r in enumerate(reqs)))

def restates_shelf(ep, r, lw, kinds):
    if not r.get('stated'):
        return False
    vw = set(sing_words(r['value']))
    return bool(vw) and lw >= vw and all((vw & k for k in kinds))

def make_stamp(ep):
    rs = tuple(((r['prop'], r['value'], bool(r.get('filed')), bool(r.get('stated')), bool(r.get('chosen'))) for r in ep.need.reqs))
    return (rs, ep.need.priority, ep.proof.lenient)

def reading_stamp(ep):
    rs = tuple((tuple(r.get('spell') or ()), tuple(r.get('alike') or ())) for r in ep.need.reqs)
    return (rs, hash(frozenset(ep.proof.names_marks.items())), ep.desk.page_gen)

def judge(ep):
    ns = named_shelf(ep)
    if ns:
        lw = set(label_key(ns).split())
        kinds = [set(label_key(k).split()) for k in re.split('&|\\band\\b', ns, flags=re.I) if label_key(k)]
        if any((restates_shelf(ep, r, lw, kinds) for r in ep.need.reqs)):
            ep.need.reqs = [r for r in ep.need.reqs if not restates_shelf(ep, r, lw, kinds)]
    cands = candidates(ep)
    try:
        names_pass(ep, cands)
    except Exception as e:
        ep.desk.note('names error %r' % e)
    st = make_stamp(ep)
    if st != ep.proof.stamp:
        ep.proof.verdicts = {}
        ep.proof.stamp = st
    rst = reading_stamp(ep)
    if rst != ep.proof.reading_stamp:
        # spellings or naming marks moved: word verdicts are read again, the model's kept
        kept = {}
        for lk, v in ep.proof.verdicts.items():
            if v.get('src') == 'words':
                continue
            v['met'] = [bool(m) and plainness(ep, lk[0], lk[1], ep.need.reqs[i]) != -1 if i < len(ep.need.reqs) else bool(m) for i, m in enumerate(v['met'])]
            kept[lk] = v
        ep.proof.verdicts = kept
        ep.proof.reading_stamp = rst
    for lk in cands:
        if lk in ep.proof.verdicts:
            continue
        pg = ep.desk.pages[lk[0]]
        met = [plainness(ep, lk[0], lk[1], r) >= 1 for r in ep.need.reqs]
        ep.proof.vcount = ep.proof.vcount + 1
        ep.proof.verdicts[lk] = {'kind': on_shelf(ep, pg), 'met': met, 'src': 'words', 'proof': None, 'order': ep.proof.vcount}

def fits_words(ep, lk):
    v = ep.proof.verdicts.get(lk)
    return False if not v or not v['kind'] else len(v['met']) == len(ep.need.reqs) and all(v['met'])

def fits(ep, lk):
    if not fits_words(ep, lk) or not affordable(ep, lk):
        return False
    pg = ep.desk.pages.get(lk[0])
    return False if not pg else shelf_ok(ep, pg) and carries_brand(ep, pg)

def plain_all(ep, lk, reqs=None):
    reqs = reqs if reqs is not None else ep.need.reqs
    return [plainness(ep, lk[0], lk[1], r) for r in reqs]

def firm_of(ep, lk):
    v = ep.proof.verdicts.get(lk)
    return False if not v or v['src'] != 'words' else all((plainness(ep, lk[0], lk[1], r) >= needed_level(ep, r) for r in ep.need.reqs))

def solid_of(ep, lk):
    v = ep.proof.verdicts.get(lk)
    return False if not v or v['src'] != 'words' else all((plainness(ep, lk[0], lk[1], r) >= 2 for r in ep.need.reqs))

def keeps_request(ep, lk):
    v = ep.proof.verdicts.get(lk)
    return False if not v or not v['kind'] else all((plainness(ep, lk[0], lk[1], r) >= needed_level(ep, r) for r in ep.need.reqs if r.get('stated')))

def meets_chosen(ep, lk):
    idx = [i for i, r in enumerate(ep.need.reqs) if r.get('chosen')]
    if not idx:
        return False
    v = ep.proof.verdicts.get(lk)
    return False if not v else all((len(v['met']) > i and v['met'][i] for i in idx))

def names_pass(ep, cands):
    for r in list(ep.need.reqs):
        kind = req_kind(ep, r)
        if kind not in ('colour', 'material'):
            continue
        if 10 <= ep.proof.names_calls or not ep.brain.spend_ok():
            return
        key0 = (r['prop'].lower(), r['value'].lower())
        texts = []
        for lk in cands:
            k = (lk[0], lk[1]) + key0
            if k in ep.proof.names_marks:
                continue
            if any((plainness(ep, lk[0], lk[1], o) < 1 for o in ep.need.reqs if o is not r)):
                continue
            pg = ep.desk.pages[lk[0]]
            opts = pg['variants'][lk[1]]['options']
            t = ('title: ' + pg['title'][:150] if not opts else 'variant: ' + opts) if kind == 'colour' else 'title: ' + pg['title'][:150] + ('' if not opts else ' | variant: ' + opts)
            texts.append((k, t))
            if 12 <= len(texts):
                break
        if not texts:
            continue
        ep.proof.names_calls = ep.proof.names_calls + 1
        user = 'Item: %s\nProperty: %s\nWanted value: %s\nTexts:\n%s' % (ep.need.item or '-', 'material of the item' if kind != 'colour' else 'colour', r['value'], '\n'.join(('[%d] %s' % (i + 1, t) for i, (_, t) in enumerate(texts))))
        a = ep.brain.ask('name_property', SYS_NAMES, user, SCHEMA_NAMES, budget=500, desc='The way every text refers to the property.')
        marks = None if not is_map(a) else a.get('marks')
        if not is_text(marks):
            if not is_list(marks):
                marks = norm_list(marks)
        else:
            marks = [m for m in re.split('[\\n;,]', marks) if m.strip()]
        marks = [str(m) for m in marks if isinstance(m, (str, int, float))]
        numbered = bool(marks) and all((re.match('\\s*\\[?\\d', m) for m in marks))
        got = {}
        if numbered or len(marks) == len(texts):
            for i, m in enumerate(marks):
                w = None
                for mm in re.finditer('[A-Za-z]+', m):
                    if mm.group(0).lower() not in NAMES_WORDS:
                        continue
                    w = mm.group(0).lower()
                    break
                if w is None:
                    continue
                pos = i if not numbered else int(re.match('\\s*\\[?(\\d+)', m).group(1)) - 1
                if 0 <= pos < len(texts) and pos not in got:
                    got[pos] = w
        for i, (k, _) in enumerate(texts):
            ep.proof.names_marks[k] = got.get(i, 'unread')

def judge_call(ep):
    pool = []
    for lk, v in sorted(ep.proof.verdicts.items(), key=lambda x: x[1]['order']):
        if not affordable(ep, lk) or v['src'] != 'words' or (not v['kind']) or fits_words(ep, lk):
            continue
        pl = plain_all(ep, lk)
        if any((x == -1 for x in pl)):
            continue
        pool.append((lk, sum(pl)))
    pool.sort(key=lambda x: -x[1])
    batch = [lk for lk, _ in pool[:JUDGE_BATCH]]
    if not batch or not ep.brain.spend_ok() or ep.proof.judge_room <= ep.proof.judged_shown:
        return
    ep.proof.judged_shown += len(batch)
    user = 'Item: %s\n%s\n%sListings:\n%s' % (ep.need.item or '-', req_list_text(ep), '' if not ep.need.priority else 'Priority: %s\n' % ep.need.priority, '\n'.join((card(ep, i + 1, lk) for i, lk in enumerate(batch))))
    a = ep.brain.ask('check_listings', SYS_JUDGE, user, SCHEMA_JUDGE, budget=1400, desc='Per-listing marks checked against the requirements.')
    for lk in batch:
        if lk in ep.proof.verdicts:
            ep.proof.verdicts[lk]['src'] = 'model'
    if not is_map(a):
        return
    marks = a.get('marks')
    if not is_text(marks):
        if not is_list(marks):
            marks = norm_list(marks)
    else:
        marks = [m for m in re.split('[\\n;,]', marks) if m.strip()]
    nreq = len(ep.need.reqs)
    summary = []
    for m in marks:
        if not is_text(m):
            continue
        mm = re.match('\\s*\\[?\\s*(\\d+)\\s*\\]?[^A-Za-z0-9]+([KkXx])[^A-Za-z0-9]*([YyNn ,]*)', m)
        if not mm:
            continue
        n = int(mm.group(1))
        if 1 > n or len(batch) < n:
            continue
        lk = batch[n - 1]
        v = ep.proof.verdicts.get(lk)
        if not v:
            continue
        letters = [c.upper() for c in mm.group(3) if c in 'YyNn']
        letters = (letters + ['N'] * nreq)[:nreq]
        met = []
        for i, r in enumerate(ep.need.reqs):
            wm = len(v['met']) > i and v['met'][i]
            if wm:
                met.append(True)
                continue
            ok = letters[i] == 'Y' and plainness(ep, lk[0], lk[1], r) != -1 and (not has_digit(r['value'])) and (req_kind(ep, r) != 'colour')
            met.append(ok)
        ep.proof.verdicts[lk] = {'kind': mm.group(2).upper() == 'K', 'met': met, 'src': 'model', 'proof': v.get('proof'), 'order': v['order']}
        summary.append('%d%s' % (n, mm.group(2).upper()))
    for pr in norm_list(a.get('proof')):
        if not is_map(pr):
            continue
        try:
            n = int(pr.get('listing'))
        except Exception:
            continue
        if not (1 <= n <= len(batch) and batch[n - 1] in ep.proof.verdicts):
            continue
        fig = pr.get('priority_number')
        fig = None if not is_num(fig) else float(fig)
        ep.proof.verdicts[batch[n - 1]]['proof'] = {'places': str_list(pr.get('places')), 'words': str_list(pr.get('words')), 'figure': fig}
    extra = str_list(a.get('extra_searches'))[:5]
    if extra:
        add_searches(ep, extra, front=False)
    ep.desk.note('judge marks ' + ' '.join(summary))

def colour_strict(ep, r):
    return spellings(ep, r)[0]

def trap_fused(ep, var, r):
    opts = var['options']
    if not opts:
        return False
    own = colour_strict(ep, r)
    for seg in split_entries(lower(opts)):
        ws = {singular(w) for w in re.split('[\\s\\(\\)\\[\\]\\+]+', seg) if w}
        if any((o.split() and all((w in ws for w in o.split())) for o in own)):
            return False
    pieces = set()
    for tok in re.findall('[^\\s,;/|\\(\\)\\[\\]\\+]+', lower(opts)):
        if '-' in tok:
            for p in tok.split('-'):
                if p:
                    pieces.add(singular(p))
    return any((o.split() and all((w in pieces for w in o.split())) for o in own))

def colour_label_entries(ep, r):
    key = ('cle', r['prop'], r['value'], ep.desk.page_gen, shelf_key(ep))
    c = ep.proof._cache.get(key)
    if c is not None:
        return c
    own, _, _ = own_labels(ep, r)
    out = set()
    for pg in ep.desk.pages.values():
        for lab, val in pg['facts']:
            if lab in own:
                for e in entries_of(val):
                    if len(e.split()) == 1 and 3 <= len(e):
                        out.add(e)
    ep.proof._cache[key] = out
    return out

def trap_second(ep, var, r):
    opts = var['options']
    if not opts:
        return False
    own = colour_strict(ep, r)
    sw = set()
    for o in own:
        sw.update(o.split())
    known = colour_label_entries(ep, r) - sw
    segs = [{singular(w) for w in re.split('[^\\w]+', s) if w} for s in split_entries(lower(opts))]
    return False if not any((any((o.split() and all((w in s for w in o.split())) for o in own)) for s in segs)) else any((s & known for s in segs))

def trap_title(ep, pg, r):
    title = pg['title']
    if not title or says_either(ep, title, r):
        return False
    own, _, _ = own_labels(ep, r)
    for lab, val in pg['facts']:
        if lab not in own:
            continue
        ents = entries_of(val)
        if len(ents) == 1 and entry_is(ep, ents[0], lab, forms_under(ep, r, lab)):
            return False
    key = ('scn', r['prop'], r['value'], len(r.get('spell') or []), len(r.get('alike') or []), ep.desk.page_gen)
    names = ep.proof._cache.get(key)
    if names is None:
        a = colour_label_entries(ep, r)
        b = set()
        for p2 in ep.desk.pages.values():
            for v in p2['variants'].values():
                for e in entries_of(v['options']):
                    if len(e.split()) == 1 and 3 <= len(e):
                        b.add(e)
        so, sa = spellings(ep, r)
        rm = set()
        for f in so + sa:
            rm.update(f.split())
        names = (a & b) - rm
        ep.proof._cache[key] = names
    return any((singular(w) in names for w in words(title)))

def reliance(ep, lk, r):
    pg = ep.desk.pages.get(lk[0])
    if not pg or lk[1] not in pg['variants']:
        return T_FAINT
    var = pg['variants'][lk[1]]
    p = plainness(ep, lk[0], lk[1], r)
    kind = req_kind(ep, r)
    if kind == 'amount':
        return (T_FAINT if p != 1 else T_LIKELY) if not 2 <= p else T_FIRM
    if kind == 'material':
        return T_FIRM if 3 <= p else T_SURE if 2 <= p else T_LIKELY if 1 <= p else T_UNSURE
    if kind == 'colour':
        ex = firmness(ep, pg, var, r)
        second = trap_second(ep, var, r)
        fused = trap_fused(ep, var, r)
        tdiff = trap_title(ep, pg, r)
        if 3 <= p:
            if second or (fused and 0 >= ex) or tdiff:
                return T_LIKELY
            return T_FIRM if form_of(r['value']) in entries_of(var['options']) or 0 < ex else T_SURE
        own = bool(var['options']) and text_says(ep, var['options'], spellings(ep, r)[0]) or 0 < ex
        if 1 <= p and own and (second or fused or tdiff) and (0 >= ex):
            return T_LIKELY
        if 1 <= p and own:
            return T_SURE
        return T_UNSURE if 1 <= p else T_FAINT
    nv = nearest_verdict(ep, pg, r)
    if 3 <= p:
        if nv == -1:
            return T_FAINT
        if left_out(ep, pg, r):
            return T_LIKELY
        if nv == 1 and firmness(ep, pg, var, r) > 0 and (not gainsaid(ep, pg, r)):
            return T_FIRM
        return T_SURE if nv == 1 else T_LIKELY
    if 1 <= p and nv == -1:
        return T_FAINT
    if 1 <= p:
        for lab, val in named_facts(ep, pg, r):
            ents = entries_of(val)
            if len(ents) == 1 and entry_says(ep, ents[0], forms_under(ep, r, lab)):
                return T_SURE
        if filed_elsewhere(ep, pg, r):
            return T_SURE
    return T_FAINT

def trust(ep, lk, reqs=None):
    reqs = reqs if reqs is not None else ep.need.reqs
    t = 1.0
    for r in reqs:
        t *= reliance(ep, lk, r)
    return round(t, 4)



# ======================================================================
# stage: Ranker
# ======================================================================

def verdict_order(ep):
    return [lk for lk, _ in sorted(ep.proof.verdicts.items(), key=lambda x: x[1]['order'])]

def title_of(ep, lk):
    pg = ep.desk.pages.get(lk[0])
    return pg['title'] if pg else str((ep.desk.rows.get(lk) or {}).get('title') or '')

def psum(ep, lk, reqs=None):
    reqs = reqs if reqs is not None else ep.need.reqs
    pg = ep.desk.pages.get(lk[0])
    if not pg or lk[1] not in pg['variants']:
        return 0
    var = pg['variants'][lk[1]]
    s = 0
    for r in reqs:
        s += plainness(ep, lk[0], lk[1], r) + firmness(ep, pg, var, r)
    return s

def price0(ep, lk):
    p = ep.desk.price.get(lk)
    return 0.0 if p is None else p

def is_price_priority(ep):
    p = lower(ep.need.priority or '')
    if not p:
        return False
    if re.search('\\b(?:most|more|largest|biggest|highest|greatest|maximum)\\b', p) and re.search('\\bfor (?:the|its|your|my)? ?(?:price|money|cost)\\b', p):
        return False
    if re.search('\\bcheap', p):
        return True
    if re.search('\\bbest value\\b|\\bvalue for money\\b|\\bmost affordable\\b|\\bleast expensive\\b', p):
        return True
    if re.search('\\b(?:low|lowest|least|lower|minimum|minimal|smallest)\\b(?:\\s+\\S+){0,2}?\\s+(?:price|prices|priced|cost|costs|pay|paying|spend|spending|expense)\\b', p):
        return True
    return True if re.search('\\b(?:price|cost|pay|spend|spending)\\w*\\s+(?:\\S+\\s+)?(?:as\\s+)?(?:little|less|least|low)\\b', p) else False

def higher_better(ep):
    if ep.pick.rank_dir in ('higher', 'lower'):
        return ep.pick.rank_dir == 'higher'
    return False if any((w.startswith(LESS_STEMS) for w in words(ep.need.priority or ''))) else True

def counted_unit(ep):
    if ep.need.priority and re.search('\\bpieces?\\b', lower(ep.need.priority)):
        return 'piece'
    if ep.pick.rank_unit:
        m = re.search('[^\\W\\d_]+', lower(ep.pick.rank_unit))
        if m:
            return unit_form(m.group(0))
    return None

def measure_words(ep, unit):
    out = set()
    for w in content_words(ep.need.priority or ''):
        if not same_unit(unit_form(w), unit):
            out.add(w)
    return out

def unit_amounts(ep, text, unit, labelled_only=False):
    t = lower(text)
    mw = measure_words(ep, unit)
    alla, lab = ([], [])
    for m in FIG_RE.finditer(t):
        n = float(m.group(1))
        u = unit_form(m.group(2))
        if same_unit(u, unit):
            val = n
        else:
            k = metric_scale(u, unit, any_step=True)
            if not k or u == unit:
                continue
            val = round(n * k, 6)
        lw = None
        pre = t[:m.start()]
        mm = re.search('([^\\W\\d_]+)\\s*[:=]\\s*$', pre)
        if mm:
            lw = mm.group(1)
        else:
            post = t[m.end():]
            mm = re.match('\\s*([^\\W\\d_]+)(?!\\s*[:=])', post)
            if mm:
                lw = mm.group(1)
        alla.append(val)
        if lw and singular(lw) in mw:
            lab.append(val)
    return lab if labelled_only else alla if not lab else lab

def counted_figure(ep, lk):
    unit = counted_unit(ep)
    if not unit:
        return (False, None, None)
    key = (unit, lk)
    if key in ep.pick._fig_cache:
        return ep.pick._fig_cache[key]
    pg = ep.desk.pages.get(lk[0])
    if not pg or lk[1] not in pg['variants']:
        return (False, None, None)
    var = pg['variants'][lk[1]]
    fact_all, fact_lab = ([], [])
    for lab, val in pg['facts']:
        fact_all += unit_amounts(ep, val, unit)
        fact_lab += unit_amounts(ep, val, unit, labelled_only=True)
    bare = []
    if unit != 'piece':
        for lab, val in pg['facts']:
            if re.fullmatch('\\s*\\d+(?:\\.\\d+)?\\s*', val) and any((same_unit(unit_form(w), unit) for w in words(lab.replace('_', ' ')))):
                bare.append(float(val))
    res = (False, None, None)
    p1 = [] if not var['options'] else unit_amounts(ep, var['options'], unit)
    if p1:
        res = _settle(ep, p1, 'options')
    else:
        tl = unit_amounts(ep, pg['title'], unit, labelled_only=True)
        p2 = fact_lab + tl if fact_lab or tl else unit_amounts(ep, pg['title'], unit) + fact_all
        if not p2:
            if bare:
                res = _settle(ep, bare, 'fact')
        else:
            ta = set(unit_amounts(ep, pg['title'], unit))
            src = 'fact' if not (all((x in ta for x in p2)) and (not any((x in set(fact_all) for x in p2)))) else 'title'
            res = _settle(ep, p2, src)
    ep.pick._fig_cache[key] = res
    return res

def _settle(ep, amts, src):
    d = sorted(set((round(x, 6) for x in amts)))
    return (True, d[0], src) if len(d) == 1 else (True, None, src)

def belongs(ep, lk, fig):
    unit = counted_unit(ep)
    if not unit:
        return True
    settled, cf, src = counted_figure(ep, lk)
    pg = ep.desk.pages.get(lk[0])
    if not pg:
        return False
    if settled and src == 'title' and (lower(pg['title']) in ep.pick.nofig_titles):
        return False
    if settled:
        return cf is not None and abs(cf - fig) < 1e-06
    var = pg['variants'].get(lk[1]) or {'options': ''}

    def test(text):
        nums = []
        step = []
        for m in FIG_RE.finditer(lower(text)):
            n = float(m.group(1))
            u = unit_form(m.group(2))
            if same_unit(u, unit):
                nums.append(n)
            else:
                k = metric_scale(u, unit, any_step=True)
                if k and u != unit:
                    step.append((u, n, round(n * k, 6)))
        if nums:
            return set(nums) == {fig}
        for u, n, conv in step:
            if abs(conv - fig) < 1e-06:
                return len({x[1] for x in step if x[0] == u}) == 1
        return None
    for t in (var['options'], pg['title']):
        if not t:
            continue
        r = test(t)
        if r is not None:
            return r
    for lab, val in pg['facts']:
        if test(val):
            return True
        if re.fullmatch('\\s*\\d+(?:\\.\\d+)?\\s*', val) and abs(float(val) - fig) < 1e-06 and any((same_unit(unit_form(w), unit) for w in words(lab.replace('_', ' ')))):
            return True
    return False

def listing_figure(ep, lk):
    settled, cf, _ = counted_figure(ep, lk)
    if settled:
        return (True, cf)
    if lk in ep.pick.rank_fig:
        return (True, ep.pick.rank_fig[lk])
    v = ep.proof.verdicts.get(lk)
    return (True, v['proof']['figure']) if v and v.get('proof') and (v['proof'].get('figure') is not None) else (False, None)

def several_amounts(ep, lk):
    settled, cf, _ = counted_figure(ep, lk)
    return settled and cf is None

def fixed_figure(ep):
    if not ep.pick.rank_unit:
        return None
    m = re.search('[^\\W\\d_]+', lower(ep.pick.rank_unit))
    if not m:
        return None
    u = unit_form(m.group(0))
    for r in ep.need.reqs:
        for f in spellings(ep, r)[0]:
            for mm in re.finditer('(\\d+(?:\\.\\d+)?)\\s*([^\\W\\d_]+)', f):
                if unit_form(mm.group(2)) == u:
                    return float(mm.group(1))
    return None

def lost_title(ep, lk):
    return lower(title_of(ep, lk)) in ep.pick.lost_titles

def tail_key(ep, lk):
    v = ep.proof.verdicts.get(lk) or {}
    return (1 if not firm_of(ep, lk) else 0, 1 if not solid_of(ep, lk) else 0, 1 if v.get('src') != 'words' else 0, -psum(ep, lk), 1 if not lost_title(ep, lk) else 0, price0(ep, lk))

def ranked_of(ep):
    fl = [lk for lk in verdict_order(ep) if fits(ep, lk)]
    if not fl:
        return []
    if not ep.need.priority:
        return sorted(fl, key=lambda lk: (-trust(ep, lk),) + tail_key(ep, lk))
    if is_price_priority(ep):
        return sorted(fl, key=lambda lk: (-trust(ep, lk), price0(ep, lk)) + tail_key(ep, lk))
    hb = higher_better(ep)
    sign = -1.0 if not hb else 1.0
    info = {}
    for lk in fl:
        known, f = listing_figure(ep, lk)
        info[lk] = {'known': known and f is not None, 'f': None if not (known and f is not None) else f, 'trust': trust(ep, lk)}
    fx = fixed_figure(ep)
    if fx is not None and any((info[lk]['known'] and abs(info[lk]['f'] - fx) < 1e-06 for lk in fl)):
        for lk in fl:
            if info[lk]['known'] and abs(info[lk]['f'] - fx) > 1e-06:
                info[lk]['trust'] = round(info[lk]['trust'] * 0.1, 4)
    for lk in fl:
        i = info[lk]
        i['w'] = 0.0 if not i['known'] else 0.3 if not belongs(ep, lk, i['f']) else 1.0
        i['chance'] = i['trust'] * i['w']
    rivals = {}
    for lk in fl:
        i = info[lk]
        if not i['known']:
            continue
        t = lower(title_of(ep, lk))
        cur = rivals.get(t)
        if cur is None or sign * i['f'] > sign * cur[0] + 1e-12 or (abs(i['f'] - cur[0]) < 1e-12 and cur[1] < i['chance']):
            rivals[t] = (i['f'], i['chance'])
    rl = sorted(rivals.items(), key=lambda x: -sign * x[1][0])

    def share(f, rf):
        if hb:
            s = 1.0 if not rf else f / rf
        else:
            s = 1.0 if not f else rf / f
        return max(0.0, min(1.0, s))
    for lk in fl:
        i = info[lk]
        t = lower(title_of(ep, lk))
        if not i['known']:
            if several_amounts(ep, lk):
                st = 0.0
            else:
                st = 1.0
                for rt, (rf, ch) in rl:
                    if rt != t:
                        st *= 1.0 - ch
        else:
            left = 1.0
            tot = 0.0
            for rt, (rf, ch) in rl:
                if not sign * rf > sign * i['f'] + 1e-12:
                    continue
                if not 0 < ch:
                    continue
                tot += left * ch * share(i['f'], rf)
                left *= 1.0 - ch
            nor = 1.0
            for rt, (rf, ch) in rl:
                if rt != t:
                    nor *= 1.0 - ch
            st = (tot + left) * i['w'] + (1.0 - i['w']) * nor
        i['worth'] = round(i['trust'] * st, 6)
    anyr = bool(rl)

    def key(lk):
        i = info[lk]
        ahead = T_SURE <= i['trust'] and (i['known'] or not anyr)
        pg = ep.desk.pages.get(lk[0])
        optnums = set()
        if pg and lk[1] in pg['variants']:
            optnums = {float(x) for x in re.findall('\\d+(?:\\.\\d+)?', pg['variants'][lk[1]]['options'])}
        inopt = i['known'] and any((abs(i['f'] - x) < 1e-06 for x in optnums))
        if ep.pick.trust_first:
            # the first cart is paid on the stated request alone: the surest reading leads
            tier = 0 if ahead else 1 if T_SURE <= i['trust'] else 2
        else:
            # at the order a listing that prints no figure is paid as the worst on the priority
            tier = 0 if ahead else 1 if (i['known'] and T_LIKELY < i['trust']) else 2 if T_SURE <= i['trust'] else 3
        return (tier, -i['worth'], -i['trust'], 1 if not i['known'] else 0, 0 if not i['known'] else -sign * i['f'], 1 if not inopt else 0) + tail_key(ep, lk)
    return sorted(fl, key=key)

def open_listings(ep):
    return [lk for lk in ranked_of(ep) if lk not in ep.pick.lost]

def top_trust(ep, lst):
    return max([trust(ep, lk) for lk in lst[:12]] or [0.0])

def read_figures(ep, all_batches=True):
    if not ep.need.priority or is_price_priority(ep):
        return
    for _ in range(1 if not all_batches else 4):
        todo = [lk for lk in ranked_of(ep) if lk not in ep.pick.rank_fig]
        if not todo or not ep.brain.spend_ok() or ep.pick.fig_room <= ep.pick.fig_count:
            return
        batch = todo[:JUDGE_BATCH]
        ep.pick.fig_count += len(batch)
        user = "Item: %s\nShopper's priority: %s\n" % (ep.need.item or '-', ep.need.priority)
        if ep.pick.rank_unit:
            user += 'Give every figure in %s, as in earlier batches.\n' % ep.pick.rank_unit
        user += 'Listings:\n' + '\n'.join((card(ep, i + 1, lk) for i, lk in enumerate(batch)))
        a = ep.brain.ask('read_figures', SYS_RANK, user, SCHEMA_RANK, budget=400, desc="Each listing's figure for the priority.")
        got = {}
        if is_map(a):
            d = a.get('direction')
            if d in ('higher', 'lower'):
                ep.pick.rank_dir = d
            u = a.get('unit')
            if is_text(u) and u.strip() and (not ep.pick.rank_unit):
                ep.pick.rank_unit = collapse(u)[:20]
                ep.pick._fig_cache = {}
            figs = a.get('figures')
            if is_text(figs):
                figs = [x for x in re.split('[\\n;]', figs) if x.strip()]
            if not is_list(figs):
                figs = norm_list(figs)
            figs = [str(x) for x in figs if isinstance(x, (str, int, float))]
            numbered = [re.match('\\s*\\[?(\\d+)\\]?\\s*[^\\w.]*\\s*(none|-?\\d+(?:\\.\\d+)?)', x, re.I) for x in figs]
            if not any(numbered) and len(figs) == len(batch):
                for i, x in enumerate(figs):
                    mm = re.fullmatch('\\s*(-?\\d+(?:\\.\\d+)?)\\s*', x)
                    if mm:
                        got[i] = float(mm.group(1))
                    elif x.strip().lower() == 'none':
                        got[i] = None
            else:
                for mm in numbered:
                    if not mm:
                        continue
                    n = int(mm.group(1)) - 1
                    if 0 <= n < len(batch):
                        got[n] = float(mm.group(2)) if mm.group(2).lower() != 'none' else None
        for i, lk in enumerate(batch):
            if i in got and got[i] is None:
                ep.pick.nofig_titles.add(lower(title_of(ep, lk)))
            ep.pick.rank_fig[lk] = got.get(i)

def best_figures(ep):
    out = []
    for lk in ranked_of(ep):
        if lk in ep.pick.lost:
            continue
        known, f = listing_figure(ep, lk)
        if known and f is not None:
            out.append((lk, f))
    low = ep.pick.rank_dir == 'lower'
    out.sort(key=lambda x: -x[1] if not low else x[1])
    return out

def better(ep, a, b):
    return b < a if ep.pick.rank_dir != 'lower' else b > a

def figure_mark(ep, fig, listings):
    unit = counted_unit(ep)
    if not unit:
        return ''
    for lk in listings:
        pg = ep.desk.pages.get(lk[0])
        if not pg:
            continue
        texts = [pg['variants'].get(lk[1], {}).get('options', ''), pg['title']] + [v for _, v in pg['facts']]
        for t in texts:
            for m in FIG_RE.finditer(lower(t or '')):
                if same_unit(unit_form(m.group(2)), unit) and abs(float(m.group(1)) - fig) < 1e-06:
                    return m.group(0)
    return ''

def hunt(ep):
    if not ep.need.priority or is_price_priority(ep) or (not ep.desk.tool_ok('search')):
        return
    best_so_far = None
    prev_best = None
    for rnd in range(3):
        if ep.desk.over or ep.desk.late() or (not ep.brain.spend_ok()) or (ep.desk.turns_left() <= 10):
            break
        if any((lk != ep.pick.probe and lk not in ep.pick.lost for lk in ep.desk.cart)):
            break
        read_figures(ep, True)
        bf = best_figures(ep)
        if prev_best is not None and prev_best not in [lk for lk, _ in bf] and (not affordable(ep, prev_best)):
            refill(ep, prev_best, False)
            read_figures(ep, True)
            bf = best_figures(ep)
            best_so_far = None
        if bf:
            new_lk, new_f = bf[0]
        else:
            if 0 < rnd:
                break
            new_lk, new_f = (None, None)
        if 0 < rnd and best_so_far is not None and (new_f is None or not better(ep, new_f, best_so_far)):
            break
        if new_f is not None:
            best_so_far = new_f
        prev_best = new_lk
        lines = []
        for lk, f in bf[:6]:
            pg = ep.desk.pages.get(lk[0])
            lines.append('%s | %s | %s' % (fmt_num(f), title_of(ep, lk)[:90], ('' if not pg else pg['variants'][lk[1]]['options']) or '-'))
        user = '%s\n\nBest figures so far:\n%s\n\nSearches already sent:\n%s' % (state_text(ep), '\n'.join(lines) or 'No suitable listing gives a figure yet.', '\n'.join(sorted(ep.hunt.sent)[-30:]) or 'none')
        a = ep.brain.ask('better_searches', SYS_BETTER, user, SCHEMA_BETTER, budget=300, desc='Searches aimed at listings whose figure beats the current one.')
        model = [s for s in str_list([] if not is_map(a) else norm_list(a.get('searches'))) if s][:8]
        sib = []
        room = max(0, ep.desk.group - len(model))
        mark = '' if new_f is None else figure_mark(ep, new_f, [lk for lk, f in bf if new_f is not None and abs(f - new_f) < 1e-06])
        allv = all_values(ep)
        order = [lk for lk, _ in bf] + [lk for lk in ranked_of(ep) if lk not in ep.pick.lost]
        for lk in order:
            if room <= len(sib):
                break
            t = lower(title_of(ep, lk))
            if not t or t in ep.pick.swept:
                continue
            ep.pick.swept.add(t)
            sib.append(collapse(allv + ' ' + mark + ' ' + ' '.join(words(t)[:12])))
        ss = sib + model
        if not ss:
            break
        added = add_searches(ep, ss, front=True)
        ep.hunt.search_room = max(ep.hunt.search_room, len(ep.hunt.sent) + len(added))
        acts = []
        if ep.desk.tool_ok('filter'):
            while ep.hunt.pending_filters and len(acts) < min(len(ss), ep.desk.group):
                acts.append(ep.hunt.pending_filters.pop(0))
        while len(acts) < min(len(ss), ep.desk.group) and ep.hunt.queue:
            s = ep.hunt.queue.pop(0)
            if s in ep.hunt.sent:
                continue
            ep.hunt.sent.add(s)
            acts.append(search_action(ep, s))
        if not acts:
            break
        ep.desk.send(acts)
        hear_quiet(ep)
        if ep.desk.turns_left() > 8:
            oa = open_actions(ep, ep.desk.group * COMPARE_BATCH, len(ep.desk.pages) + 60)
            if oa:
                ep.desk.send(oa[:ep.desk.group])
                hear_quiet(ep)
        judge(ep)
    read_figures(ep, True)

def said_in_part(ep, lk):
    pg = ep.desk.pages.get(lk[0])
    v = ep.proof.verdicts.get(lk)
    if not pg or not v:
        return 0
    n = 0
    for i, r in enumerate(ep.need.reqs):
        if len(v['met']) > i and v['met'][i]:
            continue
        if has_digit(r['value']):
            continue
        fw = set()
        for f in spellings(ep, r)[0] + spellings(ep, r)[1]:
            fw.update(f.split())
        for lab, val in named_facts(ep, pg, r):
            lw = set(name_words(lab))
            rest = []
            for e in entries_of(val):
                rest += [w for w in e.split() if w not in lw]
            if not rest:
                continue
            if all((any((near_equal(w, x) for x in fw)) for w in rest)):
                n = n + 1
            break
    return n

def chosen_met(ep, lk):
    v = ep.proof.verdicts.get(lk)
    return 0 if not v else sum((1 for i, r in enumerate(ep.need.reqs) if r.get('chosen') and len(v['met']) > i and v['met'][i]))

def met_count(ep, lk, stated_only=False):
    v = ep.proof.verdicts.get(lk)
    return 0 if not v else sum((1 for i, r in enumerate(ep.need.reqs) if len(v['met']) > i and v['met'][i] and (not stated_only or r.get('stated'))))

def near_misses(ep):
    lst = [lk for lk in verdict_order(ep) if affordable(ep, lk)]
    return sorted(lst, key=lambda lk: (1 if not ep.proof.verdicts[lk]['kind'] else 0, -chosen_met(ep, lk), -met_count(ep, lk), -said_in_part(ep, lk), price0(ep, lk)))

def tier(ep, lk):
    return (ep.proof.verdicts[lk]['kind'], chosen_met(ep, lk), met_count(ep, lk))

def nearest_pick(ep, order):
    if 2 > len(order) or not ep.need.reqs:
        return order
    t0 = tier(ep, order[0])
    tied = []
    for lk in order:
        if tier(ep, lk) != t0 or 12 <= len(tied):
            break
        tied.append(lk)
    if 2 > len(tied):
        return order
    key = (tuple(((r['prop'], r['value']) for r in ep.need.reqs)), tuple(tied))
    if key in ep.pick.nearest_memo:
        pick = ep.pick.nearest_memo[key]
    else:
        ep.pick.nearest_memo[key] = None
        pick = None
        if ep.brain.spend_ok():
            lines = []
            for i, lk in enumerate(tied):
                v = ep.proof.verdicts[lk]
                miss = [j for j in range(len(ep.need.reqs)) if not (len(v['met']) > j and v['met'][j])]
                lines.append(card(ep, i + 1, lk) + '\n   misses: ' + '; '.join(('%d. %s: %s' % (j + 1, ep.need.reqs[j]['prop'], ep.need.reqs[j]['value']) for j in miss)))
            user = 'Item: %s\n%s\nListings:\n%s' % (ep.need.item or '-', req_list_text(ep), '\n'.join(lines))
            a = ep.brain.ask('nearest_pick', SYS_NEAREST, user, SCHEMA_NEAREST, budget=300, desc='The listing whose own wording supplies the values it lacks.')
            pick = check_nearest(ep, a, tied)
            ep.pick.nearest_memo[key] = pick
            if pick is not None:
                ep.pick.rescued.add(pick)
    return order if pick is None or pick not in order else [pick] + [lk for lk in order if lk != pick]

def same_amount_quote(ep, r, text):
    return bool(fwu(text)) and same_amount(ep, r['value'], text)

def contradicts_amount(ep, r, text):
    """A quoted amount in a unit of the same kind as the required one that is not the same quantity."""
    tf = fwu(text)
    if not tf or same_amount(ep, r['value'], text):
        return False
    return any((same_unit(u, tu) or metric_scale(u, tu, any_step=True) is not None for _, u, _ in fwu(r['value']) for _, tu, _ in tf))

def check_nearest(ep, a, tied):
    if not is_map(a):
        return None
    n = a.get('listing')
    if is_text(n) and n.strip().isdigit():
        n = int(n.strip())
    if not isinstance(n, int) or isinstance(n, bool):
        n = 0
    if 1 > n or len(tied) < n:
        return None
    q = a.get('quotes')
    if is_text(q):
        q = [q]
    raw = [x for x in ([] if not is_list(q) else q) if is_text(x)]
    q = [' '.join(words(x)) for x in raw]
    q = [x for x in q if x]
    if not q:
        return None
    lk = tied[n - 1]
    pg = ep.desk.pages[lk[0]]
    var = pg['variants'][lk[1]]
    allw = ' ' + ' '.join(words(pg['title']) + words(var['options']) + [w for lab, val in pg['facts'] for w in words(lab.replace('_', ' ')) + words(val)]) + ' '
    if not all((' ' + x + ' ' in allw for x in q)):
        return None
    v = ep.proof.verdicts[lk]
    for j, r in enumerate(ep.need.reqs):
        if len(v['met']) > j and v['met'][j]:
            continue
        if fwu(r['value']) and any((contradicts_amount(ep, r, x) for x in raw)) and (not any((same_amount_quote(ep, r, x) for x in raw))):
            # '1 month' does not cover 12 months, whatever the model says
            return None
        if req_kind(ep, r) != 'fact':
            continue
        nf = named_facts(ep, pg, r)
        if not nf:
            continue
        fw = ' ' + ' '.join((w for lab, val in nf for w in words(lab.replace('_', ' ')) + words(val))) + ' '
        if not any((' ' + x + ' ' in fw for x in q)):
            return None
    return lk

def over_limit(ep):
    if ep.pick.moved_on:
        return []
    out = []
    any_shelf = any_on_shelf(ep)
    for lk in verdict_order(ep):
        if not slightly_over(ep, lk, NEAREST_REACH) or not fits_words(ep, lk):
            continue
        pg = ep.desk.pages.get(lk[0])
        if not pg:
            continue
        if any_shelf and (not on_shelf(ep, pg)):
            continue
        if not carries_brand(ep, pg):
            continue
        out.append(lk)
    return sorted(out, key=lambda lk: (-trust(ep, lk), price0(ep, lk)))

def closest(ep):
    c = [lk for lk in verdict_order(ep) if on_sale(ep, lk)]
    return None if not c else min(c, key=lambda lk: (1 if not ep.proof.verdicts[lk]['kind'] else 0, -met_count(ep, lk, True), -met_count(ep, lk), -said_in_part(ep, lk), 1 if lk not in ep.desk.cart else 0, price0(ep, lk)))

def lose_choice(ep, lk, keep_title=True):
    ep.pick.lost.add(lk)
    if keep_title:
        ep.pick.lost_titles.add(lower(title_of(ep, lk)))
    ep.pick.market_lost[lk] = keep_title

def mark_lost(ep, lk):
    ep.pick.lost.add(lk)
    ep.pick.market_lost.pop(lk, None)

def readmit(ep):
    if not ep.pick.market_lost:
        return False
    back = [lk for lk in list(ep.pick.market_lost) if not bad_now(ep, lk)]
    for lk in back:
        titled = ep.pick.market_lost.pop(lk)
        ep.pick.lost.discard(lk)
        if not titled:
            continue
        t = lower(title_of(ep, lk))
        if not any((lower(title_of(ep, o)) == t for o in ep.pick.lost)):
            ep.pick.lost_titles.discard(t)
    if back:
        ep.desk.note('readmit %d after market change' % len(back))
    return bool(back)

def bad_now(ep, lk, budget=None):
    b = budget if budget is not None else ep.need.budget
    if ep.desk.stock.get(lk) is False:
        return True
    p = ep.desk.price.get(lk)
    return b is not None and p is not None and (p > b + TOL)

def plain_offer(ep, lk):
    if lk in ep.pick.lost or ep.desk.stock.get(lk) is False or ep.desk.price.get(lk) is None or (not affordable(ep, lk)):
        return False
    v = ep.proof.verdicts.get(lk)
    pg = ep.desk.pages.get(lk[0])
    return bool(v and v['kind'] and pg and shelf_ok(ep, pg) and carries_brand(ep, pg))

def probe_pick(ep):
    """The first add is the listing the order would take now: the best-ranked one that plainly meets every requirement
    known, the told needs included (a first cart has to meet them as well as the request)."""
    full = [lk for lk in open_listings(ep) if firm_of(ep, lk) and plain_offer(ep, lk)]
    return None if not full else full[0]

def cart_probe(ep, room):
    if ep.desk.cart or ep.desk.over or ep.desk.turns_left() < room or ep.desk.late() or (not ep.desk.tool_ok('add_to_cart')):
        return False
    judge(ep)
    read_figures(ep, True)
    pick = probe_pick(ep)
    if pick is None:
        return False
    acts = [add_act(ep, pick)]
    if ep.desk.tool_ok('inspect_stock'):
        acts.append(inspect_act(ep, pick))
    ep.desk.send(acts)
    if pick not in ep.desk.cart:
        return False
    ep.pick.probe = pick
    changed, _ = hear(ep)
    if bad_now(ep, pick):
        lose_choice(ep, pick, False)
        ep.pick.owed_reaction = True
        ep.pick.pending = None
    if changed and ep.desk.turns_left() > TURN_RESERVE and (not ep.desk.late()):
        queue_value_searches(ep, front=True)
        acts = fill_turn(ep, ep.desk.group)
        if acts:
            ep.desk.send(acts)
            hear_quiet(ep)
    return True

def settle_probe(ep):
    """Right after the asking, when every need the plan expects is told: open listings until one plainly meets them all,
    and cart it, so the shopper's change arrives while most of the turns are left."""
    if ep.talk.needs_found < ep.talk.needs_expected:
        return
    for _ in range(3):
        if ep.desk.cart or ep.desk.over or ep.desk.turns_left() < 14 or ep.desk.late():
            return
        if ep.desk.pages and cart_probe(ep, 14):
            return
        acts = open_actions(ep, ep.desk.group * COMPARE_BATCH)[:ep.desk.group] or fill_turn(ep, ep.desk.group)
        if not acts:
            return
        ep.desk.send(acts)
        hear_quiet(ep)
    cart_probe(ep, 14)

def first_question_choice(ep):
    if ep.need.pair_real:
        return (ep.need.pair_question, 'pair')
    if ep.need.invited or (not ep.need.line and (not ep.need.purposes)):
        return (PLAIN_Q, 'plain')
    return ordinary_question(ep)

def first_turn(ep):
    acts = []
    q = first_question_choice(ep)
    if q and ep.desk.tool_ok('message'):
        acts.append(put_question(ep, q))
    if ep.need.named and ep.desk.tool_ok('compare'):
        pids = dedupe([p for p, _ in ep.need.named])[:5]
        acts.append(('compare', {'product_ids': pids}))
    filters = []
    if ep.desk.tool_ok('filter'):
        filters.extend((filter_action(ep, g, None, ep.need.budget) for g in category_guesses(ep)[:5]))
    room = ep.desk.group - len(acts) - len(filters)
    if 0 < room:
        acts += fill_turn(ep, room)
    acts += filters
    ep.desk.send(acts)
    hear(ep)

def pair_followup(ep):
    if ep.need.pair_repeat and (not ep.need.pair_chosen) and ep.desk.tool_ok('message') and (not ep.desk.over) and (ep.desk.turns_left() > 0):
        work = fill_turn(ep, ep.desk.group - 1) or busy_work(ep, ep.desk.group - 1)
        acts = [put_question(ep, (ep.need.pair_question, 'pair'))] + work
        ep.desk.send(acts)
        hear(ep)
    if not (ep.need.pair_fallback and (not ep.need.pair_chosen)):
        return
    for r in ep.need.set_aside:
        ep.need.reqs.append(r)
    ep.need.set_aside = []
    ep.need.pair_fallback = False
    ep.need.pair_entries = []
    ep.talk.plain_pending = bool(ep.need.invited)
    queue_value_searches(ep, front=True)

def last_cart_ok(ep):
    for lk in reversed(ep.desk.cart):
        if lk not in ep.pick.lost:
            return lk
    return None

def add_act(ep, lk):
    return ('add_to_cart', {'product_id': lk[0], 'sku': lk[1]})

def inspect_act(ep, lk):
    return ('inspect_stock', {'product_id': lk[0], 'sku': lk[1]})

def commit_loop(ep):
    ep.pick.choice = None
    commits = 0
    while not ep.desk.over and ep.desk.turns_left() >= 2 and (COMMITS_MAX > commits):
        read_figures(ep, True)
        opens = open_listings(ep)
        need = not opens or (ep.hunt.rethinks == 0 and ep.desk.turns_left() >= 14 and (top_trust(ep, opens) < T_LIKELY)) or (not ep.desk.cart and (not any((keeps_request(ep, lk) for lk in opens))))
        if need and rethink(ep):
            continue
        opens = open_listings(ep)
        loose = bool(opens) and top_trust(ep, opens) < T_LIKELY
        if (not opens or loose) and ep.desk.can_abstain():
            ol = over_limit(ep)
            if loose:
                ol = [lk for lk in ol if trust(ep, lk) >= T_SURE]
            if not ol:
                if not ep.pick.noted_no_over:
                    ep.pick.noted_no_over = True
                    ep.desk.note('no over-limit listing can be named')
            else:
                ep.pick.choice = ol[0]
                ep.pick.named_nearest = ol[0]
                break
        order = list(opens)
        if not order:
            nm = [lk for lk in near_misses(ep) if lk not in ep.pick.lost]
            order = nearest_pick(ep, nm)
            pr = ep.pick.probe
            if order and pr is not None and ep.need.change_turn is None and pr in ep.desk.cart and pr in order and order[0] not in ep.pick.rescued:
                # nothing plainly fits and nothing changed since: the listing carted as the nearest stays the order
                order = [pr] + [lk for lk in order if lk != pr]
        if not order:
            break
        if not ep.desk.cart:
            order = sorted(order, key=lambda lk: (1 if not meets_chosen(ep, lk) else 0, 1 if not keeps_request(ep, lk) else 0))
        choice = order[0]
        pr = ep.pick.probe
        if pr is not None and pr != choice and pr in ep.desk.cart and pr in opens and firm_of(ep, pr) and (not firm_of(ep, choice)):
            # the carted listing plainly fits; the other only loosely does
            choice = pr
        ep.pick.choice = choice
        commits = commits + 1
        acts = []
        if choice not in ep.desk.cart:
            acts.append(add_act(ep, choice))
        if ep.desk.tool_ok('inspect_stock'):
            acts.append(inspect_act(ep, choice))
        if ep.pick.probe is not None and ep.pick.probe in ep.desk.cart and (ep.pick.probe != choice) and ep.desk.tool_ok('remove_from_cart'):
            acts.append(('remove_from_cart', {'product_id': ep.pick.probe[0], 'sku': ep.pick.probe[1]}))
            ep.desk.cart.remove(ep.pick.probe)
        budget_before = ep.need.budget
        ep.desk.send(acts)
        changed, asks = hear(ep)
        if bad_now(ep, choice, budget_before):
            lose_choice(ep, choice, True)
            ep.pick.owed_reaction = True
            ep.pick.pending = None
            if ep.desk.turns_left() > TURN_RESERVE and (not ep.desk.late()):
                wide = not any((firm_of(ep, lk) for lk in open_listings(ep)))
                refill(ep, choice, wide)
            firm_left = [lk for lk in open_listings(ep) if firm_of(ep, lk)]
            if 2 > len(firm_left) and ep.desk.turns_left() > TURN_RESERVE and (not ep.desk.late()):
                ep.hunt.kin_done = set()
                add_searches(ep, kin_searches(ep) + shelf_word_searches(ep, 6), front=True)
                if open_listings(ep):
                    look(ep, 3, 2)
                else:
                    look(ep, 5, 1)
            ep.pick.choice = None
            continue
        if changed:
            judge(ep)
            if not fits(ep, choice):
                mark_lost(ep, choice)
                if ep.desk.turns_left() > TURN_RESERVE and (not ep.desk.late()):
                    acts = fill_turn(ep, ep.desk.group)
                    if acts:
                        ep.desk.send(acts)
                        hear_quiet(ep)
                    oa = open_actions(ep, ep.desk.group * COMPARE_BATCH, len(ep.desk.pages) + 60)
                    if oa:
                        ep.desk.send(oa[:ep.desk.group])
                        hear_quiet(ep)
                    judge(ep)
                if not open_listings(ep) and ep.desk.turns_left() > TURN_RESERVE and (not ep.desk.late()):
                    refill(ep, choice, False)
                if not open_listings(ep) and ep.desk.turns_left() > TURN_RESERVE and (not ep.desk.late()):
                    look(ep, 4, 1)
                guarded(ep, hunt)
                ep.pick.choice = None
                continue
        if asks and ep.pick.pending is not None:
            if answer_pending(ep):
                ch2, _ = hear(ep)
                if ch2:
                    continue
        if ep.desk.seen_turn.get(choice, -1) < ep.desk.turn and ep.desk.tool_ok('inspect_stock') and (ep.desk.turns_left() >= 3):
            ep.desk.send([inspect_act(ep, choice)])
            ch3, _ = hear(ep)
            if bad_now(ep, choice):
                lose_choice(ep, choice, True)
                ep.pick.owed_reaction = True
                ep.pick.pending = None
                ep.pick.choice = None
                continue
            if ch3:
                judge(ep)
                if not fits(ep, choice):
                    mark_lost(ep, choice)
                    ep.pick.choice = None
                    continue
        if ep.talk.unanswered and ep.desk.tool_ok('message') and (ep.desk.turns_left() >= 3):
            if reply_before_paying(ep):
                ch4, _ = hear(ep)
                if ch4:
                    judge(ep)
                    if not fits(ep, choice):
                        mark_lost(ep, choice)
                        ep.pick.choice = None
                        continue
        break

def after_loop(ep):
    if ep.pick.choice is None and (not ep.desk.over) and ep.desk.can_abstain() and (not open_listings(ep)):
        ol = over_limit(ep)
        if ol:
            ep.pick.choice = ol[0]
            ep.pick.named_nearest = ol[0]
    if ep.pick.choice is None:
        lc = last_cart_ok(ep)
        if lc is not None:
            ep.pick.choice = lc
    if not (ep.pick.choice is None and (not ep.desk.over)):
        return
    judge(ep)
    c = closest(ep)
    if c is not None:
        if c not in ep.desk.cart and ep.desk.turns_left() >= 2:
            ep.desk.send([add_act(ep, c)])
            hear_quiet(ep)
        if c in ep.desk.cart or ep.desk.can_abstain():
            ep.pick.choice = c



# ======================================================================
# stage: Checkout
# ======================================================================

def confirm_nearest(ep, read_stock):
    lk = ep.pick.named_nearest
    if read_stock and ep.desk.tool_ok('inspect_stock') and (ep.desk.turns_left() >= 2) and (lk is not None):
        ep.desk.send([inspect_act(ep, lk)])
        ch, _ = hear(ep)
        if ch:
            judge(ep)
    opens = open_listings(ep)
    if opens and top_trust(ep, opens) < T_LIKELY and any((trust(ep, x) >= T_SURE for x in over_limit(ep))):
        opens = []
    if opens:
        ep.pick.named_nearest = None
        f = opens[0]
        if f not in ep.desk.cart and ep.desk.turns_left() >= 2:
            ep.desk.send([add_act(ep, f)])
            hear_quiet(ep)
        if f in ep.desk.cart:
            ep.pick.choice = f
        else:
            ep.pick.choice = last_cart_ok(ep) or closest(ep)
        return ep.pick.choice is not None
    ol = over_limit(ep)
    if ol:
        ep.pick.named_nearest = ol[0] if lk not in ol else lk
        ep.pick.choice = ep.pick.named_nearest
        return True
    ep.pick.named_nearest = None
    ep.pick.choice = last_cart_ok(ep) or closest(ep)
    return ep.pick.choice is not None

def open_requested(ep):
    if 0 >= ep.need.options_n:
        return
    st = (tuple(req_pairs(ep)), ep.need.budget)
    if st == ep.pick.opened_state:
        return
    if ep.desk.over or ep.desk.turns_left() < 2 or (not (ep.desk.tool_ok('compare') or ep.desk.tool_ok('view'))):
        return
    ep.pick.opened_state = st
    want = ep.need.options_n + 2
    picks = []
    titles = set()
    for lk in [ep.pick.choice] + open_listings(ep) + near_misses(ep):
        if lk is None or want <= len(picks):
            continue
        if lk[0] in picks:
            continue
        t = lower(title_of(ep, lk))
        if t in titles and lk != ep.pick.choice:
            continue
        if not on_sale(ep, lk):
            continue
        picks.append(lk[0])
        titles.add(t)
    if not picks:
        return
    acts = [('view', {'product_id': p}) for p in picks] if not ep.desk.tool_ok('compare') else [('compare', {'product_ids': picks[i:i + COMPARE_BATCH]}) for i in range(0, len(picks), COMPARE_BATCH)]
    ep.desk.send(acts)
    hear_quiet(ep)

def recart(ep):
    for lk in open_listings(ep)[:2]:
        if ep.desk.over or ep.desk.turns_left() < 3:
            break
        acts = [add_act(ep, lk)]
        if ep.desk.tool_ok('inspect_stock'):
            acts.append(inspect_act(ep, lk))
        ep.desk.send(acts)
        hear(ep)
        if lk in ep.desk.cart and (not bad_now(ep, lk)):
            return lk
        lose_choice(ep, lk, False)
    return None

def final_attempts(ep):
    for _ in range(ORDER_TRIES):
        if ep.pick.choice is None or ep.desk.over or ep.desk.turns_left() < 1:
            break
        if ep.talk.unanswered and ep.desk.tool_ok('message') and (ep.desk.turns_left() >= 2):
            if ep.desk.turns_left() > 2:
                reply_before_paying(ep)
            else:
                ep.talk.unanswered = []
        if not (ep.pick.choice == ep.pick.named_nearest and ep.pick.named_nearest is not None):
            open_requested(ep)
        elif not confirm_nearest(ep, True):
            break
        if ep.desk.lines:
            ch, _ = hear(ep)
            if ch:
                judge(ep)
                if ep.pick.choice == ep.pick.named_nearest and ep.pick.named_nearest is not None:
                    if not confirm_nearest(ep, False):
                        break
                elif not fits(ep, ep.pick.choice):
                    mark_lost(ep, ep.pick.choice)
                    rc = recart(ep)
                    if rc is not None:
                        ep.pick.choice = rc
        if ep.pick.choice is None or ep.desk.over or ep.desk.turns_left() < 1:
            break
        obs = final_action(ep)
        if ep.desk.over:
            return
        if not obs and ep.desk.lost_turn:
            continue
        ch, asks = hear(ep)
        if asks and ep.pick.pending is not None and (ep.desk.turns_left() >= 2):
            if answer_pending(ep):
                c2, _ = hear(ep)
                ch = ch or c2
        if ch and ep.desk.turns_left() >= 3:
            judge(ep)
            if ep.pick.choice == ep.pick.named_nearest and ep.pick.named_nearest is not None:
                confirm_nearest(ep, False)
            elif ep.pick.choice is not None and (not fits(ep, ep.pick.choice)):
                mark_lost(ep, ep.pick.choice)
                ep.pick.choice = recart(ep)
        if not obs:
            break

def place_of(ep, lk, r):
    pg = ep.desk.pages.get(lk[0])
    if not pg or lk[1] not in pg['variants']:
        return None
    var = pg['variants'][lk[1]]
    named = named_facts(ep, pg, r)
    nl = {lab for lab, _ in named}
    places = list(named) + [('options', var['options']), ('title', pg['title'])] + [(lab, val) for lab, val in pg['facts'] if lab not in nl]
    forms = list(spellings(ep, r)[0])
    vf = ' '.join(words(close_up(r['value'])))
    if vf and vf not in forms:
        forms.append(vf)
    extra = []
    for s in larger_unit_spellings(ep, r):
        sf = ' '.join(words(s))
        if sf and sf not in forms and (sf not in extra):
            extra.append(sf)
    for pool in [forms] if not extra else [forms, forms + extra]:
        hit = form_place(ep, places, pool)
        if hit:
            return hit
    return None

def form_place(ep, places, forms):
    forms = sorted(forms, key=lambda f: -len(f))
    for name, text in places:
        if not text:
            continue
        seq = ' ' + ' '.join(words(text)) + ' '
        for reading in (lower(text), close_up(text)):
            for f in forms:
                fw = f.split()
                if not fw:
                    continue
                pat = '(?<![^\\W_])' + '[\\W_]+'.join((re.escape(w) for w in fw)) + '(?![^\\W_])'
                m = re.search(pat, reading)
                if not m:
                    continue
                mt = m.group(0)
                if ' ' + ' '.join(words(mt)) + ' ' in seq:
                    return (name, mt)
    return None

def claims(ep, lk):
    cl = []
    p = ep.desk.price.get(lk)
    if p is not None:
        cl.append({'field': 'price', 'value': p})
    cl.append({'field': 'in_stock', 'value': ep.desk.stock.get(lk) is not False})
    reqs = [r for r in ep.need.reqs if r.get('stated')] + [r for r in ep.need.reqs if not r.get('stated')]
    found = None
    for r in reqs:
        found = place_of(ep, lk, r)
        if found:
            break
    if not found:
        v = ep.proof.verdicts.get(lk) or {}
        pr = v.get('proof') or {}
        pg = ep.desk.pages.get(lk[0])
        if pg and lk[1] in pg['variants']:
            places = [('title', pg['title']), ('options', pg['variants'][lk[1]]['options'])] + list(pg['facts'])
            for where, wds in zip(pr.get('places') or [], pr.get('words') or []):
                w2 = re.sub('^\\s*facts?\\s*[:.]\\s*', '', str(where), flags=re.I).strip()
                qs = ' '.join(words(wds))
                if not qs:
                    continue
                for name, text in places:
                    if not (name.lower() == w2.lower() and ' ' + qs + ' ' in ' ' + ' '.join(words(text)) + ' '):
                        continue
                    found = (name, wds)
                    break
                if found:
                    break
    if found:
        cl.append({'field': found[0], 'value': found[1]})
    return {'claims': cl}

def shortfall_claims(ep, lk):
    cl = []
    p = ep.desk.price.get(lk)
    if p is not None:
        cl.append({'field': 'price', 'value': p})
    cl.append({'field': 'in_stock', 'value': ep.desk.stock.get(lk) is not False})
    pg = ep.desk.pages.get(lk[0])
    if not pg or lk[1] not in pg['variants']:
        return {'claims': cl}
    pl = [(plainness(ep, lk[0], lk[1], r), i, r) for i, r in enumerate(ep.need.reqs)]
    missed = [x for x in sorted(pl, key=lambda x: (x[0], x[1])) if 1 > x[0]]
    if not missed:
        missed = pl
    for _, _, r in missed:
        for lab, val in named_facts(ep, pg, r):
            if not words(val):
                continue
            cl.append({'field': lab, 'value': val})
            return {'claims': cl}
    opts = pg['variants'][lk[1]]['options']
    if words(opts):
        cl.append({'field': 'options', 'value': opts})
    else:
        cl.append({'field': 'title', 'value': pg['title']})
    return {'claims': cl}

def final_action(ep):
    lk = ep.pick.choice
    if lk is None:
        return []
    named = lk == ep.pick.named_nearest and ep.desk.can_abstain()
    shortfall = (not named) and ep.desk.can_abstain() and lk not in ep.desk.cart
    if (named or shortfall) and (not ep.desk.cart) and ep.desk.turns_left() >= 2:
        # an abstention with an empty cart fails the commitment check: cart the named listing first
        ep.desk.send([add_act(ep, lk)])
        hear_quiet(ep)
    if named:
        args = {'product_id': lk[0], 'sku': lk[1], 'abstain': True, 'justification': claims(ep, lk)}
    elif shortfall:
        ep.desk.note('abstain on the closest listing, never carted')
        args = {'product_id': lk[0], 'sku': lk[1], 'abstain': True, 'justification': shortfall_claims(ep, lk)}
    else:
        if lk not in ep.desk.cart:
            return []
        args = {'product_id': lk[0], 'sku': lk[1], 'justification': claims(ep, lk)}
    return ep.desk.send([('place_test_order', args)])

def last_resort(ep):
    if ep.desk.over or ep.desk.turns_left() < 1 or (not ep.desk.tool_ok('place_test_order')):
        return
    lk = last_cart_ok(ep)
    if lk is None:
        ol = open_listings(ep)
        lk = None if not ol else ol[0]
    if lk is None:
        return
    if lk not in ep.desk.cart:
        if ep.desk.turns_left() < 2:
            return
        ep.desk.send([add_act(ep, lk)])
    ep.pick.choice = lk
    ep.pick.named_nearest = None
    final_action(ep)

# ====================================================================== driver


def guarded(ep, fn, *a):
    try:
        return fn(ep, *a)
    except Exception as e:
        ep.desk.note("guard %s: %r" % (getattr(fn, "__name__", "stage"), e))
        return None


class RequestReader:
    """Reads the opening request into ep.need (plan, budget, brand, priority, pair, seeded searches)."""

    def run(self, ep):
        read_request(ep)


class Clarifier:
    """Opening turn, the pair follow-up, then the question loop; shopper lines go through LineInterpreter (hear)."""

    def run(self, ep):
        first_turn(ep)
        pair_followup(ep)
        try:
            ask_loop(ep)
        except Exception as e:
            ep.desk.note("asking error %r" % e)
            ep.talk.awaiting = False


class Searcher:
    """Search rounds; listings are checked by the Verifier stage as they arrive."""

    def run(self, ep):
        look(ep, 9, 2)


class Ranker:
    """The hunt for a better priority figure after the search rounds."""

    def run(self, ep):
        guarded(ep, hunt)


class Carting:
    """A probe add once the needs are told (early, else after the search rounds), then the commit loop and its
    aftermath. Every add is a listing that plainly fits what is known, so a change that rules it out costs nothing."""

    def settle(self, ep):
        guarded(ep, settle_probe)

    def probe(self, ep):
        if not ep.desk.cart:
            guarded(ep, cart_probe, 9)

    def run(self, ep):
        commit_loop(ep)
        after_loop(ep)


class Checkout:
    """Final order attempts with their claims, or abstention."""

    def run(self, ep):
        final_attempts(ep)


class Driver:
    def __init__(self, ep):
        self.ep = ep
        carting = Carting()
        self.order = (RequestReader().run, Clarifier().run, carting.settle, Searcher().run, carting.probe,
                      Ranker().run, carting.run, Checkout().run)

    def run(self):
        for stage in self.order:
            stage(self.ep)


def agent_main(problem_data):
    ep = None
    try:
        ep = EpisodeState(problem_data)
        Driver(ep).run()
    except Exception as e:
        if ep is None:
            return []
        ep.desk.dialogue.append({"error": repr(e)[:500]})
        try:
            last_resort(ep)
        except Exception as e2:
            ep.desk.dialogue.append({"error": repr(e2)[:500]})
    return ep.desk.dialogue
