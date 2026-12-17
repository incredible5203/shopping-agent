"""Reconcile released aggregate comparisons only, pinned checkout results and source spans."""
import ast
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PINS = {
    'v11-review/interfaces.json':'b04e969f9513551447bf426892852abcb18132235a324499924d7e310a5c261c',
    'v11-review/analysis.json':'bcc30faf1b6bc672c79e8bffe39f0fb7613bd1ecb7449a72d06fd7792a56bb7c',
    'v12-build/out/interfaces.json':'1bcddde745cb468115a04eea54551ae56d039b8d58e70ceb1ed7a64106d2c2a1',
    'v12-build/out/summary.json':'53ae80f41e82340b690c6053e1f8942591f2803052e308c7402fd6f8fcb20b1f',
    'v12-build/out/inventory.json':'38c86472072d81a7db451ef16685940a070222df94b231fb45bac887abf2fbb0',
}


def get(name):
    data = (HERE.parent/name).read_bytes()
    assert sha256(data).hexdigest()==PINS[name]
    return json.loads(data)


def check(row, previous, pins):
    assert row['adapter_sha256']==previous['adapter_sha256']
    versions, edges = row['versions'], row['comparisons']
    assert list(versions)==list(pins) and len(versions)==8 and len(edges)==28
    totals = {k:v['total_per_version'] for k,v in versions.items()}
    verdicts = ('correct','wrong_order','wrong_decline','stop')
    for k,t in totals.items():
        assert sum(t[c] for c in verdicts)==t['worlds']==720 and t['twin_measured']==360
        assert t['orders']==t['correct_orders']+t['wrong_order']
        assert not any(t[c] for c in ('errors','hung','invalid_calls','responder_faults'))
        if k in previous['versions']:
            assert versions[k]==previous['versions'][k]
    for a,b in combinations(versions,2):
        key = a+'_to_'+b
        edge = edges[key]
        moves = edge['transitions']
        assert sum(moves.values())==edge['verdict_changes']
        if key in previous['comparisons']:
            assert previous['comparisons'][key]==edge
        for c, p in edge['paired_counts'].items():
            assert p['lost']+p['retained']==totals[a][c]
            assert p['gained']+p['retained']==totals[b][c]
            if c in verdicts:
                assert p['lost']==sum(moves.get(c+'_to_'+d,0) for d in verdicts if d!=c)
                assert p['gained']==sum(moves.get(d+'_to_'+c,0) for d in verdicts if d!=c)
        if a=='v11_checkout' or a.startswith('v12_'):
            assert totals[a]==totals[b] and not moves
            assert not any(p['lost'] or p['gained'] for p in edge['paired_counts'].values())
        elif b.startswith('v12_'):
            assert edge==edges[a+'_to_v11_checkout']
    return totals


def frontier(row, prior, pins, expected, search):
    t = check(row, prior, pins)
    old, now = t['v9_final'], t['v12_final']
    diff = row['comparisons']['v9_final_to_v12_final']
    pairs = diff['paired_counts']
    cap = t['v8_repair']['stop']
    intersection = pairs['wrong_decline']['retained']
    assert not pairs['wrong_order']['gained'] and not pairs['correct']['gained']
    assert not pairs['stop']['lost'] and not now['process_misses']
    floor = 720 - cap - intersection - now['wrong_order']
    assert floor==expected['proposed_floor']
    assert cap==expected['maximum_stops'] and intersection==expected['maximum_wrong_declines']
    # Preserve all v9 successes. Newly bad declines on lost correct orders must
    # recover. Those on eliminated wrong orders can only become correct or stop.
    suppressed = diff['transitions'].get('wrong_order_to_wrong_decline',0)
    must_restore = diff['transitions'].get('correct_to_wrong_decline',0)
    assert suppressed + must_restore == pairs['wrong_decline']['gained']
    assert floor-now['correct']==now['stop']-cap+suppressed+must_restore
    need_orders = 141 if search else 0
    return dict(correct=now['correct'], correct_orders=now['correct_orders'],
                stops=now['stop'], wrong_orders=now['wrong_order'], wrong_declines=now['wrong_decline'],
                no_change_across_v11_and_v12_pairs=6, transitions_from_v9=diff['transitions'],
                earlier_floor=expected['prior_floor'], paired_floor=floor, additional_correct=floor-now['correct'],
                stop_cap=cap, intersection_wrong_declines=intersection,
                min_current_stops_to_correct=now['stop']-cap,
                min_v9_stops_to_correct=old['stop']-cap,
                restore_v9_successes=pairs['correct']['lost'], restore_v9_orders=pairs['correct_orders']['lost'],
                additional_correct_after_restoring_v9=floor-old['correct'],
                additional_orders_after_restoring_v9=need_orders-old['correct_orders'],
                min_suppressed_wrong_orders_to_correct=max(0,suppressed-cap),
                min_suppressed_to_correct_if_no_new_stops_vs_v12=suppressed)


def spans(src):
    # Whole lines including indentation and final newline. Never treat a span as savings.
    lines = src.splitlines(keepends=True)
    names = {'_condition','_v16_rescue_plan','Cairn.shortlist','Cairn.review_plan','Cairn.price_limit',
             'Cairn.allocation_faults','Cairn.stated_items','Cairn.approval_proof','Cairn.finish'}
    result = {}
    def collect(nodes, prefix):
        for n in nodes:
            if isinstance(n,ast.ClassDef):
                collect(n.body,prefix+n.name+'.')
            if isinstance(n,ast.FunctionDef) and prefix+n.name in names:
                start = min([n.lineno]+[x.lineno for x in n.decorator_list])
                result[prefix+n.name] = dict(start=start, end=n.end_lineno,
                    bytes=len(b''.join(lines[start-1:n.end_lineno])))
    collect(ast.parse(src).body,'')
    assert set(result)==names
    return result


def main(source):
    assert __debug__
    new, old = [get(p+'/interfaces.json') for p in ('v12-build/out','v11-review')]
    for key in ('interface_manifest_sha256','comparison_driver_sha256','control_report_sha256','control_replay_sha256'):
        assert old[key]==new[key]
    assert new['controls_reproduced'] and (new['pairs_per_arm'],new['worlds_per_arm'])==(360,720)
    assert set(new['arms'])=={'no_action','supplemental_read_only_search'}
    pins = new['engine_sha256']
    assert all(v==old['engine_sha256'][k] for k,v in pins.items() if not k.startswith('v12_'))
    previous = get('v11-review/analysis.json')
    floors = {k:frontier(row,old['arms'][k],pins,previous['floors'][k],k!='no_action') for k,row in new['arms'].items()}
    report = get('v12-build/out/summary.json')
    inv = get('v12-build/out/inventory.json')['final']
    data = source.read_bytes()
    assert len(data)==inv['bytes']==report['bytes']==898616
    assert sha256(data).hexdigest()==pins['v12_final']==report['sha256']==inv['sha256']
    assert report['selection']=='hold' and not report['paid_calls']
    assert not inv['duplicate_function_group_count'] and not inv['module_assignments']['unread_sites']
    h = report['history']
    assert h['unchanged_replay_and_archive_except_digest']
    assert h['ordinary']['native_passes']==h['ordinary']['retained']==441
    ce = h['archive']['CE']
    assert ce['scored']+ce['unscored']==ce['episodes']==104 and not ce['repurchases']
    seq = inv['controller_sequences']
    return dict(inputs=PINS, sha256=pins['v12_final'], bytes=len(data), remaining=899999-len(data),
                source_spans_not_savings=spans(data), common_runs=[seq['exact_count'],seq['normalized_additional_count']],
                ordinary=h['ordinary'], archive=h['archive'], accepted_preflight=h['audit']['CE']['preflight'],
                checked_comparisons_per_script=28, bounds=floors)


if __name__=='__main__':
    print(json.dumps(main(Path(sys.argv[1])),indent=2,sort_keys=True))
