import re
SEGMENT = re.compile(r"(?:what|which) (.+?)(?: would you like| do you want| should (?:it|they) (?:be|have))? for (?:the |your |a |an )?(.+?)(?=, and (?:what|which)|; and |\? |\?$|$)", re.I)
def parse(message):
    out = []
    for props, item in SEGMENT.findall(message.strip()):
        names = [p.strip() for p in re.split(r',|\bor\b|\band\b', props) if p.strip()]
        out.append((re.sub(r'\W+', ' ', item.lower()).strip(), names))
    return out
