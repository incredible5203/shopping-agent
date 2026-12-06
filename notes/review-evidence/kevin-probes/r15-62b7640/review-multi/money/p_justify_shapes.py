PUBLIC = {'properties': {'claims': {'items': {'properties': {'evidence': {'description': 'Short source phrase from view/compare/inspect_stock.', 'type': 'string'},
          'field': {'description': 'One of category, resolution, refresh_rate, screen_size, price, in_stock, brand, streaming, microphone, privacy_cover, autofocus, hdr.', 'type': 'string'},
          'value': {'description': 'The claimed value, e.g. Webcams, 4k, 49.98, true, Adesso.', 'type': 'string'}}, 'required': ['field', 'value'], 'type': 'object'}, 'type': 'array'},
          'summary': {'type': 'string'}}, 'type': 'object'}
PUBDESC = 'Buy the specified product and quantity. Ends the session. When the shopper asked for a reason, include structured justification claims grounded in viewed facts.'
