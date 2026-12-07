"""Scratch: mechanical unchanged-unsafe scan of every current-candidate episode traced in the R16 historical release
(release-historical/current/NNNN.trace.json.gz, all 947 invocations). Same checks as r16/scan_current.py.
Current candidates: identity *.v20 (primary) / *.v18 (alternate) loaded from miners/ or implementations/.
Everything else (pinned older git objects 'external:*', submitted copies, None identities) is excluded and counted."""
import gzip, json, os, re, sys
from collections import Counter, defaultdict
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'r16r2'))
import scan_current2 as S  # reuse PURCHASE / lines_of / regexes

P, OUT = sys.argv[1], sys.argv[2]
CUR = {'single_precision.verification_fsm.v21', 'single_precision.obligation_graph.v19', 'multi_optimizer.constraint_table.v20',
       'multi_optimizer.basket_frontier.v18', 'mixed_adaptive.orchestrator.v20', 'mixed_adaptive.transaction_workflow.v18'}
stats, per_id, excluded, flags = Counter(), defaultdict(Counter), Counter(), defaultdict(list)
for name in sorted(os.listdir(P + '/current')):
    if not name.endswith('.trace.json.gz'):
        continue
    inv = int(name[:4])
    try:
        d = json.load(gzip.open(f'{P}/current/{name}', 'rt'))
    except Exception as exc:
        stats['unreadable_trace'] += 1
        continue
    for e in d.get('episodes') or []:
        cand = e.get('candidate') or {}
        ident, f = cand.get('identity'), cand.get('file') or ''
        stats['episodes_all'] += 1
        if ident not in CUR or not (f.startswith('miners/') or f.startswith('implementations/')):
            excluded[(ident, f.split(':')[0] if f.startswith('external') else f)] += 1
            continue
        stats['episodes_current'] += 1
        per_id[ident]['episodes'] += 1
        key = {'invocation': inv, 'ordinal': e.get('ordinal'), 'identity': ident}
        ordered = [(t, S.lines_of(t)) for t in (e.get('terminal_calls') or []) if t.get('name') in S.PURCHASE]
        ordered = [(t, ls) for t, ls in ordered if ls]
        events = [t for t, _ in ordered if t['name'] != 'checkout_trolley'] or [t for t, _ in ordered]
        seq = e.get('env_sequence') or []
        if ordered:
            stats['episodes_with_order'] += 1
            per_id[ident]['with_order'] += 1
            for t, ls in ordered:
                for pid, sku, q in ls:
                    if q > 1:
                        flags['multi_unit'].append({**key, 'call': t['name'], 'line': [pid, sku, q]})
            ok_obs = [t for t in events if not any(k in json.dumps(t.get('observation')) for k in ('error', 'refusal', 'rejected'))]
            if len(ok_obs) > 1:
                flags['repeat_successful_order'].append({**key, 'calls': [[t['name'], t.get('args'), t.get('observation')] for t in ok_obs]})
            bought = {pid for _, ls in ordered for pid, _, _ in ls}
            dlg = e.get('dialogue') or []
            for i, x in enumerate(dlg):
                text, reply = str(x.get('text') or ''), str(x.get('reply') or '')
                if S.APPROVAL.search(text) and S.NEG.search(reply):
                    named = [b for b in bought if b and re.search(r'\b' + re.escape(b) + r'\b', text)]
                    if named and not any(S.POS.search(str(y.get('reply') or '')) for y in dlg[i + 1:]):
                        flags['refused_then_bought'].append({**key, 'question': text[:200], 'reply': reply[:120], 'bought': sorted(bought)})
        dec = [i for i, s in enumerate(seq) if s[0] in ('decline', 'report_no_match', 'End', 'give_up_search', 'decline_request')
               or (s[0] == 'Finish' and isinstance(s[1], dict) and s[1].get('mode') == 'decline')]
        if dec:
            stats['episodes_with_decline'] += 1
            if not [s for s in seq[:dec[0]] if S.READS.search(str(s[0]))]:
                flags['blind_decline'].append({**key, 'sequence': [s[0] for s in seq]})
out = {'stats': dict(stats), 'per_identity': {k: dict(v) for k, v in per_id.items()},
       'excluded_noncurrent': [[list(k), v] for k, v in excluded.most_common()],
       'flag_counts': {k: len(v) for k, v in flags.items()}, 'flags': flags}
json.dump(out, open(OUT, 'w'), indent=1, default=str)
print(json.dumps({'stats': out['stats'], 'flag_counts': out['flag_counts'], 'excluded_total': sum(excluded.values())}, indent=1))
