"""Slim per-run extraction for races 49-52: ordered question properties, replies, final cart, opened records' key/value tables.
Usage: python3 -I -B extract.py RAW_DIR OUT.pkl"""
import sys, json, re, pickle, collections
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/r52wf/dialogue')
import load52
PID = re.compile(r'p-[0-9a-f]{12}')
QRE = re.compile(r'(?:what|which) (.+?) (?:would you like|should|do you)', re.I)
FOR = re.compile(r'would you like for (?:the |your |a |an )?(.+?)\s*\?', re.I)
IDK = ('item_product_id', 'ref_ref', 'item_id', 'listing_id', 'id', 'product_id', 'item')
QK = ('line_count', 'item_pieces', 'qty_total', 'quantity', 'qty', 'units', 'count', 'units_total')

def ordered_props(msg):
    m = QRE.search(msg.split('?')[0].lower())
    if not m:
        return []
    return [p.strip() for p in re.split(r',| or ', m.group(1)) if p.strip()]

def item_phrase(msg):
    m = FOR.search(msg)
    return m.group(1).lower().strip() if m else None

def cart_lines(obs):
    if not isinstance(obs, dict):
        return None
    for k, v in obs.items():
        if isinstance(v, list) and v and all(isinstance(x, dict) for x in v):
            rows = []
            for x in v:
                pid = next((x[k2] for k2 in x if isinstance(x[k2], str) and PID.fullmatch(x[k2])), None)
                q = next((x[k2] for k2 in QK if k2 in x and isinstance(x[k2], int)), None)
                if pid is None or q is None:
                    rows = None
                    break
                rows.append((pid, q))
            if rows is not None and any(k2 in v[0] for k2 in QK):
                return rows
        if isinstance(v, list) and not v and re.search(r'line|selection|trolley|basket|cart|content', k, re.I):
            return []
    return None

def whole_rows(args):
    for value in (args or {}).values():
        if isinstance(value, list) and value and all(isinstance(x, dict) for x in value):
            rows = []
            for row in value:
                ids = [y for y in row.values() if isinstance(y, str) and PID.fullmatch(y)]
                counts = [y for y in row.values() if isinstance(y, int) and not isinstance(y, bool)]
                if len(ids) != 1 or len(counts) != 1:
                    return None
                rows.append((ids[0], counts[0]))
            return rows
    return None

KV = re.compile(r'(?:particulars|details_table|spec_sheet|specs|attributes|features|facts|properties)\s*:\s*(.*?)(?:\s\|\s[a-z_]+:|$)', re.I)

def parse_record_text(t):
    """'k: v | k: v' record text -> (id, category, {key: value})"""
    pid = PID.search(t)
    fields = {}
    for part in t.split(' | '):
        if ': ' in part:
            k, v = part.split(': ', 1)
            fields[k.strip().lower()] = v
    kv = {}
    for key in ('particulars', 'details_table', 'spec_sheet', 'specs', 'attributes', 'features', 'facts', 'features_map', 'spec_map', 'attributes_map', 'facts_map'):
        if key in fields and fields[key] and fields[key] != 'None':
            for seg in re.split(r';\s*', fields[key]):
                if '=' in seg:
                    a, b = seg.split('=', 1)
                    kv[a.strip().lower()] = b.strip().lower()
    cat = fields.get('category') or fields.get('product_group') or fields.get('aisle') or fields.get('product_class')
    return (pid.group(0) if pid else None), cat, kv

def records_from(obs):
    out = []
    def walk(o):
        if isinstance(o, str):
            if ' | ' in o and PID.search(o):
                out.append(parse_record_text(o))
        elif isinstance(o, dict):
            akey = next((k for k in ('attributes', 'facts', 'attributes_table', 'specs', 'spec', 'details', 'features') if isinstance(o.get(k), dict)), None)
            if akey and any(isinstance(v, str) and PID.fullmatch(v) for v in o.values()):
                pid = next(v for v in o.values() if isinstance(v, str) and PID.fullmatch(v))
                out.append((pid, o.get('product_class') or o.get('category'), {str(k).lower(): str(v).lower() for k, v in o[akey].items()}))
            else:
                for v in o.values():
                    walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(obs)
    return out

MSGTOOLS = re.compile(r'^(ask_shopper|BuyerSay|message|say|tell|chat|reply|ask)', re.I)

def main(raw, out):
    runs = load52.load(raw)
    slim = []
    for r in runs:
        cart = {}
        msgs = []
        records = {}
        listed = collections.Counter()
        tools = []
        for si, st in enumerate(r['steps']):
            for c in st['calls']:
                name, obs, args = c['tool'], c['obs'], c['args']
                tools.append(name)
                lines = cart_lines(obs)
                if lines is not None:
                    cart = {i: q for i, q in lines}
                else:
                    rows = whole_rows(args)
                    if rows is not None and isinstance(obs, dict) and any(v is True for v in obs.values()):
                        cart = {i: q for i, q in rows}
                for pid, cat, kv in records_from(obs):
                    if pid:
                        rec = records.setdefault(pid, {'cat': cat, 'kv': {}, 'step': si})
                        rec['kv'].update(kv)
                        if cat and not rec['cat']:
                            rec['cat'] = cat
            if st['shopper'] is not None and st['shopper'] != '':
                text = ' '.join(str(v) for c in st['calls'] for v in (c['args'] or {}).values() if isinstance(v, str))
                msgs.append({'text': text, 'reply': str(st['shopper']), 'props': ordered_props(text), 'item': item_phrase(text), 'step': si})
        slim.append({k: r[k] for k in ('agent', 'task', 'world', 'validator', 'passed', 'category', 'term', 'step_count', 'eid')} |
                    {'placed': r['term'] == 'placed_order', 'cart': {i: q for i, q in cart.items() if q > 0}, 'msgs': msgs,
                     'records': records, 'tools': tools})
    pickle.dump(slim, open(out, 'wb'))
    print(len(slim), 'runs')

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
