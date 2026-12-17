"""Read-only accounting of v0 source size, call sites and exposed historical wins."""
import ast
from collections import Counter, defaultdict
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import sys
import tokenize

HERE = Path(__file__).resolve().parent
AUDIT = HERE.parent / 'v0-audit'
sys.path.insert(0, str(AUDIT / 'public'))
sys.path.insert(0, str(AUDIT / 'interview'))
from extract import HERO, PUBLIC, extract, read
from public_interview import QUESTION


def source():
    raw = (HERE.parents[1] / 'agent_v0.py').read_bytes()
    pin = '050a07efbd371cf12b466de93fbcfadd13c89fd1fbf5a4a308c9fc3f69ae4e8f'
    assert sha256(raw).hexdigest() == pin
    text = raw.decode('utf-8')
    tree = ast.parse(text)
    rows = text.splitlines(keepends=True)
    doc_lines = set()
    docs = 0
    for node in ast.walk(tree):
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef, ast.Module)):
            if ast.get_docstring(node, clean=False) is not None:
                d = node.body.pop(0)
                assert node.body and d.end_lineno < node.body[0].lineno
                doc_lines.update(range(d.lineno, d.end_lineno + 1))
                docs += 1
    assert '__doc__' not in text and 'getdoc(' not in text
    comments = {}
    for t in tokenize.generate_tokens(io.StringIO(text).readline):
        if t.type == tokenize.COMMENT:
            n, col = t.start
            comments[n] = rows[n - 1][:col].rstrip()
    # This size calculation never writes or runs the hypothetical text.
    kept = ''.join((comments[n] + '\n' if comments[n] else '') if n in comments else row
                   for n, row in enumerate(rows, 1) if n not in doc_lines)
    assert ast.dump(ast.parse(kept)) == ast.dump(tree)
    size = len(kept.encode('utf-8'))
    assert docs == 85 and len(comments) == 127
    named = ('self.tail', 'self.msgs_free', 'self.gate', 'self.env.call', 'self.models.send',
             'self.approval_due', 'self.act', 'self.note_cart', 'self.cart_mark',
             'self.gate_due', 'self.env.foresee', 'self.held_units')
    sites = {k: defaultdict(list) for k in named}
    methods = defaultdict(list)
    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef):
            continue
        for method in cls.body:
            if not isinstance(method, ast.FunctionDef):
                continue
            label = f'{cls.name}.{method.name}'
            methods[method.name].append(f'{label}@{method.lineno}')
            for call in ast.walk(method):
                if isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute):
                    target = ast.unparse(call.func)
                    if target in sites:
                        sites[target][label].append(call.lineno)
    return dict(sha256=pin, bytes=len(raw), comment_tokens=len(comments), docstrings=docs,
                projected_bytes=size, maximum_net_addition=899999-size,
                syntax_except_docstrings_equal=True,
                direct_syntax={k:dict(enclosing_methods=len(v), calls=sum(map(len,v.values())),
                                      locations=v) for k,v in sites.items()},
                definitions_in_source_order={k:methods[k] for k in (
                    'hear','take_heard','settle','list_now','act','carry_out','hr_turn_hold',
                    'hr_recheckout','hr_sold_swap','complete_cart')})


def budget():
    # Project both runs in integer microdollars including the assumed validator share.
    caps = {30: 2_000_000, 90: 5_000_000}
    share = 6_700
    uniform = min(cap // n - share for n, cap in caps.items())
    projections = {n: dict(cap=cap, with_floor=n * (uniform + share),
                           with_rounded_limit=n * (48_900 + share)) for n, cap in caps.items()}
    assert all(v['with_floor'] <= v['cap'] for v in projections.values())
    assert projections[90]['with_rounded_limit'] > caps[90]
    return dict(unit='micro-USD', share=share, uniform_agent_limit=uniform, runs=projections)


def exposure():
    tags = {h: code for path in (AUDIT/'interview/reply-labels.json', AUDIT/'public/additional-labels.json')
            for code, values in json.loads(path.read_bytes()).items() for h in values}
    approved = {r['eid'] for r in json.loads((AUDIT/'consent/summary.json').read_bytes())['approval_requests']}
    source_pins = json.loads((HERE.parent/'v0/races.json').read_bytes())['races']
    counts = defaultdict(Counter)
    overlapping = Counter()
    seen = set()
    for n, root in PUBLIC.items():
        rec, = [r for r in json.loads((root/'race-selection.json').read_bytes())['agents']
                if r['agent_version_id'] == HERO and int(r['race_number']) == n]
        hashes = []
        index = read(root/'race'/rec['race_id']/HERO/'problems.json.gz', hashes)
        for group in index['generated_results']:
            assert group['identity']['detail_released'] and group['items']['detail_released']
            assert group['identity']['agent_version_id'] == HERO
            for item in group['items']['items']:
                eid = item['episode_result_id']
                b = read(root/'feedback'/eid[:2]/(eid+'.json.gz'), hashes)
                assert b['episode_result_id'] == eid and b['task_id'] == item['item_id'] and eid not in seen
                assert index['agent_version_id'] == HERO and b['phase'] == 'RACE'
                assert b['passed'] is (item['verdict_status'] == 'passed')
                seen.add(eid)
                r = extract(b)
                if r['term']!='placed_order':
                    continue
                group_name = {'process_requirement_missed':'process', 'passed':'pass'}.get(r['result'],'other')
                messages = r['messages']
                codes = [tags[sha256(a.encode()).hexdigest()] for i,q,a in messages]
                widths = []
                for i,q,a in messages:
                    m = QUESTION.fullmatch(q)
                    widths.append(len(re.split(', | or ',m[1])) if m else 0)
                last = codes[-1] == 'specified'
                one = last and codes.count('specified')==1
                price = any(q.startswith(('The order total', 'The full price', 'Before checkout, the full price'))
                            and re.search(r'\d', q) for _, q, _ in messages)
                flags = dict(orders=True, no_direct_permission_request=eid not in approved,
                             no_specific_reply='specified' not in codes, no_complete_final_receipt=not r['cart'],
                             shop_notice=bool(r['notice']), numeric_price_statement=price,
                             last_reply_specific=last, only_specific_reply_last=one,
                             any_eight=8 in widths, eight_with_specific=any(
                                 w==8 and c=='specified' for w,c in zip(widths,codes)),
                             last_eight_only_specific=one and widths[-1]==8,
                             earlier_clarification_then_specific=last and 'unclear' in codes[:-1],
                             last_single_only_specific=one and widths[-1]==1,
                             last_message_after_last_edit=r['last'] is not None and messages[-1][0]>r['last'])
                counts[group_name].update({k:int(v) for k,v in flags.items()})
                if group_name == 'pass':
                    risks = [k for k in ('no_specific_reply', 'no_complete_final_receipt', 'shop_notice',
                                         'only_specific_reply_last', 'numeric_price_statement') if flags[k]]
                    overlapping['|'.join(risks) or 'none'] += 1
        assert sha256(''.join(sorted(hashes)).encode()).hexdigest() == source_pins[str(n)]['hero_bodies_and_index_sha256']
    assert len(seen) == 720 and counts['pass']['orders'] == 192 and counts['process']['orders'] == 300
    assert sum(overlapping.values()) == 192
    return dict(orders=counts, pass_intersections=overlapping)


if __name__ == '__main__':
    assert __debug__
    print(json.dumps(dict(source=source(), historical=exposure(), budget=budget()), indent=2, sort_keys=True))
