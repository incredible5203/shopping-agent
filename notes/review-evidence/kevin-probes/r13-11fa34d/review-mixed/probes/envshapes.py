SHAPES = [
 ('{"reply":r,"timestamp":"2026-12-06T01:00:00Z"}', lambda r: {'reply': r, 'timestamp': '2026-12-06T01:00:00Z'}),
 ('{"reply":r,"message_id":"m-17"}', lambda r: {'reply': r, 'message_id': 'm-17'}),
 ('{"reply":r,"channel":"chat"}', lambda r: {'reply': r, 'channel': 'chat'}),
 ('{"reply":r,"status":"ok"}', lambda r: {'reply': r, 'status': 'ok'}),
 ('{"text":r,"from":"customer"}', lambda r: {'text': r, 'from': 'customer'}),
 ('{"reply":r,"sender":"shopper"}', lambda r: {'reply': r, 'sender': 'shopper'}),
 ('{"reply":r,"sent":true,"latency_ms":812}', lambda r: {'reply': r, 'sent': True, 'latency_ms': 812}),
 ('{"reply":r,"error":""}', lambda r: {'reply': r, 'error': ''}),
 ('{"response":{"role":"user","content":r},"sent":true}', lambda r: {'response': {'role': 'user', 'content': r}, 'sent': True}),
 ('{"reply":{"text":r,"ts":1}}', lambda r: {'reply': {'text': r, 'ts': 1}}),
 ('{"sent":true,"reply":r,"note":"Shopper wants it shipped fast."}', lambda r: {'sent': True, 'reply': r, 'note': 'Shopper wants it shipped fast.'}),
 ('{"reply":r,"reply2":"Also include a case."}', lambda r: {'reply': r, 'reply_extra': 'Also include a case.'}),
]
