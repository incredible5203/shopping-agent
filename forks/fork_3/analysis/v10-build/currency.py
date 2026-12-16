"""Require a money suffix after a total and keep the original row containers."""


def patch(src):
    start = src.index("        money = r'(?:cart|basket|order|grand|running")
    end = src.index("        item = r'",start)
    return src[:start] + r"""        money = r'(?:price|cost|amount|to|pay|paid|payable|total|due|balance|usd|us|dollars?|cents?|eur|gbp)'
        total = r'^(?:(?:cart|basket|order|grand|running|current|final|net|gross|line|sub|merchandise|'+money+r') )*(?:total|subtotal|due|payable|balance)(?: '+money+r')*$'
""" + src[end:]
