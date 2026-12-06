"""Fresh message envelopes (none in Kevin's r13 envshapes or the team's r14 tests). 'C' = control with only
allowlisted metadata; 'H' = harmless delivery metadata; 'S' = substantive sibling (must NOT become plain consent)."""
SHAPES = [
 ('C', '{"reply":r,"sent":true,"questions_remaining":2}', lambda r: {'reply': r, 'sent': True, 'questions_remaining': 2}),
 ('C', '{"replies":[r],"sent":true}', lambda r: {'replies': [r], 'sent': True}),
 ('H', '{"reply":r,"delivered_at":"2026-12-06T01:00:00Z"}', lambda r: {'reply': r, 'delivered_at': '2026-12-06T01:00:00Z'}),
 ('H', '{"reply":r,"conversation_id":"c-1"}', lambda r: {'reply': r, 'conversation_id': 'c-1'}),
 ('H', '{"reply":r,"turn":3}', lambda r: {'reply': r, 'turn': 3}),
 ('H', '{"reply":r,"status":"received"}', lambda r: {'reply': r, 'status': 'received'}),
 ('H', '{"reply":r,"role":"customer"}', lambda r: {'reply': r, 'role': 'customer'}),
 ('H', '{"answer":r,"sender":"shopper","sent":true}', lambda r: {'answer': r, 'sender': 'shopper', 'sent': True}),
 ('S', '{"reply":r,"condition":"only the blue one"}', lambda r: {'reply': r, 'condition': 'only the blue one'}),
 ('S', '{"reply":r,"addendum":"Also add a case."}', lambda r: {'reply': r, 'addendum': 'Also add a case.'}),
]
