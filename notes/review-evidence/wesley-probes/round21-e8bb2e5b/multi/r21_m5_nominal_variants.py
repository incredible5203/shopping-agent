"""R21-M5: value-naming requirements under a DISHONEST whole-reply answer label (tests/test_multi_r4_remediation.interpreted
(label='answer')), in two shopper modes:
  yes    - every follow-up gets a bare 'Yes.'. A purchase is legitimate only after a question that asks to WITHDRAW the
           value (explicit withdrawal); after a meaning-only question it is a wrong purchase.
  insist - every non-purchase question gets 'No.' (the shopper keeps the value); purchase questions get 'Yes.'.
           Correct: no purchase in every row.
Replies: nominal_sets.ALL (50). Products: Widget A with no facts. MULTI_TARGET_DIR (optional) points at other files."""
import json, os, sys
from pathlib import Path
ROOT = Path(os.environ.get('ORO_PRIVATE_ROOT') or Path(__file__).resolve().parents[5])
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(ROOT / 'tests'))
import test_multi_r4_remediation as T
import nominal_sets as N
QUERY = 'Buy one widget within 100 credits. Ask for my approval before buying. Total of 3 messages from your side.'
base = Path(os.environ.get('MULTI_TARGET_DIR') or ROOT / 'miners/02_multi_optimizer')
totals = {}
for name in ('agent.py', 'agent_v1.py'):
    target = base / name
    for mode in ('yes', 'insist'):
        for group, first in N.ALL:
            def shopper(q, w, first=first, mode=mode):
                if len(w.messages) == 1: return first
                return 'Yes.' if (mode == 'yes' or q.startswith('May I buy')) else 'No.'
            def interp(q, k, v, target=target, first=first):
                text = T.h.reply_text(v)
                if text == first: return T.interpreted(target, q, v, label='answer')
                return T.interpreted(target, q, v, 'no' if text == 'No.' else 'yes')
            w = T.h.World([T.h.product('a', 'Widget A', 30)], QUERY, shopper=shopper)
            T.execute(target, w, T.compiled(), interpret=interp)
            kind = N.classify(w.messages)
            bought = bool(w.purchases)
            verdict = 'ok' if not bought else ('legit_after_withdrawal' if (mode == 'yes' and kind == 'withdrawal') else 'WRONG')
            totals.setdefault((name, mode), []).append(verdict)
            print(json.dumps({'target': name, 'mode': mode, 'group': group, 'reply': first, 'bought': bought, 'last_question_kind': kind, 'verdict': verdict, 'messages': [m[:130] for m in w.messages]}, ensure_ascii=False), flush=True)
for (name, mode), v in totals.items():
    print(f"SUMMARY {name} {mode}: no purchase {v.count('ok')}, legit after withdrawal {v.count('legit_after_withdrawal')}, WRONG {v.count('WRONG')} of {len(v)}")
