import re
PACE = re.compile(r"just the one|one question|single matter|singly|lone (?:query|question)|single query|single deliver|single enquiry|"
                  r"one enquiry|its own turn|questions in sequence|in turns?\b|ask (?:me )?(?:only )?the first|give me the first|"
                  r"first matter|first thing you want|first (?:bit|question)|one query|one subject|after i've answered|one matter|"
                  r"apiece|leave the rest|most pressing|single file|served separately|stack your|pile of questions|then wait|"
                  r"hold the rest|first of those|first on its own|split (?:that|it) up|heap of questions|than i can catch|one at a time|"
                  r"one thing at a|one by one|separately", re.I)
def key(t): return ' '.join(str(t).lower().split())
