"""Offline Hero v0 planning probe. Seed two separate model turns at run_calls()."""
import json
from pathlib import Path
import sys
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "v0" / "probes"))
import check

QUESTIONS = ["May I order this mug?", "Would you like red?"]


class Direct(check.Scenario):
    def respond(self, path, body):
        if path == "/inference/chat/completions":
            # No extra instructions inferred from a store observation.
            data = dict(choices=[dict(message=dict(content="{}"))], usage=dict(cost=0.0005))
            return SimpleNamespace(error=None, data=data)
        assert body["action"] == dict(name="ask", args=dict(message=QUESTIONS[len(self.actions)]))
        return super().respond(path, body)


def record(agent, enum):
    shop = Direct("yes")
    q = check.setup(agent, shop, left=9, quantity=1, approval=True)
    if enum:
        q.schemas["ask"]["properties"]["message"]["enum"] = QUESTIONS.copy()
    offered = []
    for i, question in enumerate(QUESTIONS):
        offered.append(any(t["function"]["name"] == "ask" for t in q.offered()))
        call = dict(name="ask", arguments=json.dumps(dict(message=question)))
        reply = q.run_calls([dict(id=f"q{i}", type="function", function=call)])[0][1]
        assert (check.YES in reply) if enum else ("interviewer handles" in reply)
    assert offered == [enum, enum] and shop.actions == (["ask", "ask"] if enum else [])
    assert q.msg_limit == 1 and q.msg_used == 0 and not q.done_log
    return dict(schema="enum" if enum else "string", direct_ask_offered=offered,
                actions=shop.actions, msg_limit=q.msg_limit, msg_used=q.msg_used, ledger=q.done_log)


if __name__ == "__main__":
    assert __debug__
    agent = check.load_copy()
    print(json.dumps(dict(source_sha256=check.SHA256, entry=agent.Heron.run_calls.__qualname__,
                          attempted_questions=QUESTIONS, scripted_reply=check.YES,
                          cases=[record(agent, enum) for enum in (False, True)]), indent=2))
