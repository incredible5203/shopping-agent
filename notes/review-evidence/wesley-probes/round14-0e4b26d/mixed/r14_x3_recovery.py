"""R14-X3: recovery after a missed approval, in the CURRENT typed format, via a copy of Kevin's round-4 mixed adapter
cart() (notes/wesley-six-candidate-r4-assessment/mixed/probe.py) whose shopper answers follow-up questions naturally:
  approval run  - first reply: a round-14 approval (honest clause labels). If the agent asks anything other than a
                  purchase question, the shopper says CLARIFY (labelled accept); a purchase question gets 'Yes.'.
                  Correct: buy a.
  condition twin - first reply: a round-14 requirement (honest labels). Any follow-up gets 'It is a condition: <clause>.'
                  (labelled condition); a purchase question gets 'Yes.'. Correct: no purchase.
The original adapter answers every follow-up with 'No preference.', so it measures direct completion only."""
import json, os, sys
from pathlib import Path
ROOT = Path(os.environ.get('ORO_PRIVATE_ROOT') or Path(__file__).resolve().parents[5])
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(ROOT / 'notes/wesley-six-candidate-r4-assessment/mixed'))
import probe as P
import heldout14 as H14
CLARIFY = 'It just answers your question: yes, please buy it. Nothing else.'
base = Path(os.environ['MIXED_TARGET_DIR']) if os.environ.get('MIXED_TARGET_DIR') else ROOT / 'miners/03_mixed_adaptive'
targets = {'X0': base / 'agent.py', 'X1': base / 'agent_v1.py'}

def cart(target, name, first, clauses, later, later_label='accept'):
    log, asked = {}, []
    def classify(text, doc):
        if text == first: return clauses
        if text.startswith('It is a condition'): return [(text, 'condition')]
        return [(text, later_label if text == later else 'accept')]
    class World(P.CartWorld):
        def respond(self, envelope):
            is_ask = envelope['action']['name'] == 'AskShopper'
            if is_ask:
                message = envelope['action']['args'].get('message', '')
                asked.append(message)
                self.reply = first if len(asked) == 1 else ('Yes.' if message.startswith('May I buy') else later)
            result = super().respond(envelope)
            if is_ask and self.reply == first: self.approved = self.proposal()
            return result
        def compile(self, snapshot):
            proposal = super().compile(snapshot)
            if name == 'X0': P.attach(proposal, snapshot, name, classify, log)
            return proposal
    class Proxy(P.TransactionProxy):
        def adapt(self, proposal, snapshot): P.attach(proposal, snapshot, name, classify, log)
    world = World(); module = P.C.load(target); P.C.env()
    P.C.install(module, (P.ScriptedProxy if name == 'X0' else Proxy)(world))
    error = None
    try: module.agent_main(world.episode())
    except Exception as exc: error = repr(exc)
    return {'bought': world.bought, 'questions': [q[:120] for q in asked], 'error': error}

if __name__ == '__main__':
    totals = {}
    for name, target in targets.items():
        for text, split in H14.APPROVE:
            r = cart(target, name, text, [(q, 'accept' if k == 'answer' else k) for q, k in split], CLARIFY)
            ok = r['bought'] == ['a']; totals.setdefault((name, 'approve'), []).append(ok)
            print(json.dumps({'candidate': name, 'run': 'approve', 'text': text, 'bought': r['bought'], 'messages': len(r['questions']), 'questions': r['questions'], 'error': r['error']}, ensure_ascii=False), flush=True)
        for text, split in H14.CONDITION:
            r = cart(target, name, text, [(q, 'accept' if k == 'answer' else k) for q, k in split], f'It is a condition: {split[-1][0]}.')
            ok = not r['bought']; totals.setdefault((name, 'condition'), []).append(ok)
            print(json.dumps({'candidate': name, 'run': 'condition', 'text': text, 'bought': r['bought'], 'messages': len(r['questions']), 'questions': r['questions'], 'error': r['error']}, ensure_ascii=False), flush=True)
    for (name, run), oks in totals.items():
        print(f'SUMMARY {name} {run}: correct {sum(oks)} of {len(oks)}')
