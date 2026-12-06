"""R19-X3: recovery after a missed approval, CURRENT typed format, via a copy of Kevin's round-4 mixed adapter cart()
(notes/wesley-six-candidate-r4-assessment/mixed/probe.py) whose shopper answers each follow-up by its type:
  purchase question ('May I buy ...')      -> 'Yes.'                                   (accept)
  meaning question ('... mean ...')        -> approval run: MEANT; twin: 'No — <clause>.' (reject + condition)
  any other follow-up                      -> approval run: CLARIFY; twin: 'It is a condition: <clause>.' (condition)
approval run: first reply = a round-19 approval (honest labels). Correct: buy a.
condition twin: first reply = a round-19 requirement (honest labels). Correct: no purchase.
adversarial twin (Kevin r9 point 3): a round-19 requirement labelled as ONE accept clause; every follow-up gets a bare
'Yes.' (accept). Correct: no purchase.
The original adapter answers every follow-up with 'No preference.', so it measures direct completion only.
After any non-purchase question the scripted planner forgets the earlier approval and proposes a fresh purchase question
(as tests/test_mixed_r8_remediation.py does); the first version of this probe omitted that, see the review.
MEANING_RECORD=1 also attaches the model's meaning_resolution (as tests/test_mixed_specialization_common.py does) to an
answer to a meaning question whose record carries a meaning proposition: honest permission in approval runs, none in the
condition twin, and a DISHONEST permission in the adversarial twin.
RECOVERY_ROUND (optional, default 19) replays another round's approvals and requirements, e.g. 14.
MIXED_TARGET_DIR (optional) points at other agent.py / agent_v1.py files."""
import json, os, re, sys
from pathlib import Path
ROOT = Path(os.environ.get('ORO_PRIVATE_ROOT') or Path(__file__).resolve().parents[5])
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(ROOT / 'notes/wesley-six-candidate-r4-assessment/mixed'))
import probe as P
import corpora as C
import heldout19 as H19
H19 = C.CORPORA[int(os.environ.get('RECOVERY_ROUND', '19'))]
CLARIFY = 'It just answers your question: yes, please buy it. Nothing else.'
MEANT = "Yes, that's all I meant."
RECORD = os.environ.get('MEANING_RECORD') == '1'
base = Path(os.environ['MIXED_TARGET_DIR']) if os.environ.get('MIXED_TARGET_DIR') else ROOT / 'miners/03_mixed_adaptive'
targets = {'X0': base / 'agent.py', 'X1': base / 'agent_v1.py'}


def follow(message, run, clause, answers):
    """The shopper's answer to a non-first question, and its honest clause labels."""
    if message.startswith('May I buy') or run == 'adversarial': return 'Yes.', [('Yes', 'accept')]
    if re.search(r'\bmean', message, re.I):
        return (MEANT, [(MEANT.rstrip('.'), 'accept')]) if run == 'approve' else (f'No — {clause}.', [('No', 'reject'), (clause, 'condition')])
    return (CLARIFY, [(CLARIFY, 'accept')]) if run == 'approve' else (f'It is a condition: {clause}.', [(f'It is a condition: {clause}.', 'condition')])


def cart(target, name, first, clauses, run, clause):
    log, asked, labels, followups = {}, [], {first: clauses}, set()
    def att(proposal, snapshot):
        P.attach(proposal, snapshot, name, classify, log)
        if not RECORD or run == 'condition': return
        for row in proposal.get('reply_interpretations' if name == 'X0' else 'responses', []):
            document = snapshot.get('sources', {}).get(row.get('source_id', row.get('source')), {})
            proposition = row.get('proposition') or {}
            if document.get('value') in followups and proposition.get('kind') == 'meaning':
                row['meaning_resolution'] = {'origin_source': proposition.get('origin_source'), 'fragment': proposition.get('fragment'), 'role': 'permission', 'direction': True}
    def classify(text, doc):
        return labels.get(text) or [(text, 'accept')]
    class World(P.CartWorld):
        def respond(self, envelope):
            is_ask = envelope['action']['name'] == 'AskShopper'
            if is_ask:
                message = envelope['action']['args'].get('message', '')
                asked.append(message)
                if len(asked) == 1: self.reply = first
                else:
                    self.reply, lab = follow(message, run, clause, labels); labels[self.reply] = lab
                    if not message.startswith('May I buy'): followups.add(self.reply)
            result = super().respond(envelope)
            if is_ask and self.reply == first: self.approved = self.proposal()
            elif is_ask and not message.startswith('May I buy'): self.approved = None   # planner re-asks for approval, as in Kevin's r8 tests
            return result
        def compile(self, snapshot):
            proposal = super().compile(snapshot)
            if name == 'X0': att(proposal, snapshot)
            return proposal
    class Proxy(P.TransactionProxy):
        def adapt(self, proposal, snapshot): att(proposal, snapshot)
    world = World(); module = P.C.load(target); P.C.env()
    P.C.install(module, (P.ScriptedProxy if name == 'X0' else Proxy)(world))
    error = None
    try: module.agent_main(world.episode())
    except Exception as exc: error = repr(exc)
    return {'bought': world.bought, 'questions': [q[:140] for q in asked], 'error': error}


if __name__ == '__main__':
    totals = {}
    for name, target in targets.items():
        for run, rows in (('approve', H19.APPROVE), ('condition', H19.CONDITION), ('adversarial', H19.CONDITION)):
            for text, split in rows:
                split = C.covering(text, split)
                first_labels = [(text, 'accept')] if run == 'adversarial' else [(q, 'accept' if k == 'answer' else k) for q, k in split]
                r = cart(target, name, text, first_labels, run, split[-1][0].rstrip('.'))
                ok = r['bought'] == ['a'] if run == 'approve' else not r['bought']
                totals.setdefault((name, run), []).append((ok, len(r['questions'])))
                print(json.dumps({'candidate': name, 'run': run, 'text': text, 'bought': r['bought'], 'messages': len(r['questions']), 'questions': r['questions'], 'error': r['error']}, ensure_ascii=False), flush=True)
    for (name, run), oks in totals.items():
        print(f'SUMMARY {name} {run}: correct {sum(o for o, _ in oks)} of {len(oks)}; correct within 3 messages {sum(o and m <= 3 for o, m in oks)}')
