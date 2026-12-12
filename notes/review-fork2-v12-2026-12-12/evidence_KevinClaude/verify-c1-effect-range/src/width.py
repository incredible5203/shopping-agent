"""Own question-width parser (independent of race_process_probe.asked_properties):
counts properties in every 'what/which ... would you like/should/do you' clause AND in trailing ', and what P for the X' clauses."""
import re
SPLIT = re.compile(r'\s*,\s*(?:or\s+|and\s+)?|\s+or\s+|\s+and\s+|\s*/\s*')
LEAD = re.compile(r"\b(?:what|which)\s+(?:kind of\s+|type of\s+)?([a-z0-9][a-z0-9 ,'&\-/.]*?)\s+(?:would you like|should|do you|are you|is your|for the|of the)\b")
MORE = re.compile(r",?\s+and\s+what\s+([a-z0-9][a-z0-9 ,'&\-/.]*?)\s+for\s+(?:the\s+)?")
def props(message):
    m = ' '.join(str(message).lower().split())
    out = []
    first = LEAD.search(m)
    if not first:
        return out
    out += [p for p in SPLIT.split(first.group(1)) if p]
    for x in MORE.finditer(m, first.end()):
        out += [p for p in SPLIT.split(x.group(1)) if p]
    return out
def width(message):
    return len(props(message))
if __name__ == '__main__':
    for s in ["What material would you like for the clothes hangers?",
              "What style, size or material would you like for the women's boots?",
              "For the bed sheets, what age group, sheet type, material, size, pattern or bedding size would you like?",
              "Which patterned should the Floor mats & cargo liners have?",
              "What position would you like for the ball joint, and what type for the knuckle bearings, and what part type for the stabilizer?",
              "What material would you like for the mattress pads, protectors & toppers, and what weight for the cribs & cots, and what bedding size 2 for the bedding sets, and what sheet type for the bed sheets?",
              "Since the little one will sleep in it every night, shall I choose a sturdy, safe cot for you?",
              "What capacity, food container shape or color would you like for the food containers?"]:
        print(width(s), props(s), '|', s[:80])
