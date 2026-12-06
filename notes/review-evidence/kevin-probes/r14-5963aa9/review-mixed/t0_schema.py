"""X0: message tool declares a non-object response_schema; the reply is a plain string (string schema)
or {"reply": ...} (object schema without metadata). Recorded TF6 normal world, ideal planner."""
import copy
from h0 import *
class SW(LimWorld):
    def __init__(self, schema, plain):
        super().__init__('normal'); self.plain = plain
        for t in self.tools:
            if t['function']['name'] == 'message' and schema is not None: t['function']['response_schema'] = schema
    def handle(self, name, args):
        out = super().handle(name, args)
        if name == 'message' and self.plain: out = out['reply']
        return out
for label, schema, plain in [('no schema, {"reply"}', None, False), ('no schema, plain string', None, True),
                             ('schema {type:string}, plain string', {'type': 'string'}, True),
                             ('schema {type:object, properties:{reply:string}}, {"reply"}', {'type': 'object', 'properties': {'reply': {'type': 'string'}}, 'required': ['reply']}, False)]:
    for v in ('v16', 'new'):
        w, t, _ = quiet_run(SW(schema, plain), v, ask_all=False)
        print('%-62s %-4s -> %s steps=%d msgs=%d' % (label, v, w.outcome, len(w.calls), len(w.messages)))
