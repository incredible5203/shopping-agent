"""Manually classed pacing pools (exact normalised texts), from allgen.py listings of generic replies (>=5 tasks)."""
POOL = {
 'race49': [
  "i'd manage better if you asked me just the one question and let me reply before the next.",
  "please don't stack your questions like parcels on the counter, but give me the first and hold the rest.",
  "too many balls coming at me together, so would you send them down singly?",
  "i'm driving between appointments, so can we do a lone query, then my answer, then your next?",
  "i'm better when you hand me questions singly, as i'd with drills at training, so please ask only the first.",
  "can you pace it, with a single query in each round, while i juggle this coffee and the phone?",
  "why not keep it to a lone question each time, as i'm typing on a train with a wobbling table?",
  "fire just one question at me, then wait, like a bowler between overs.",
  "could we take it in single deliveries, with one question and then a pause for my answer?",
  "let's slow the pace, with each question given its own turn at the crease.",
  "could we take the questions in sequence, with each answered before the next is put to me?",
  "keep to a single enquiry per turn, like a stamp on each envelope, and i'll answer it properly.",
  "send me your questions in turn, like letters through the door, and not the whole sack together.",
  "would you pose just the one question, because my thumbs and my attention are both busy?",
  # missed by shopper_replies.PACING / FM PACING:
  "my head is full of fixtures this evening, so ask about only a single matter and then wait.",
  "hold the rest back, please, and ask me only the first question for now.",
  "pose just the one enquiry now, and the others can queue patiently behind it, as at the post office.",
  "with the lads shouting behind me i can't juggle a pile of questions, so give me just one and wait for my reply.",
  "ask me the first matter only, and when i've replied, you can move on to the next.",
  "i can only manage the first thing you want to ask, then i'll answer, and then you may ask the next.",
 ],
 'race50': [
  "i'm juggling too much here with the oven timer going, so one query, please, then another.",
  "can we keep to one subject until i've answered it? the kettle's calling.",
  "why not put the next one to me after i've answered this? the doorbell's gone twice.",
  "that's three questions in a breath, love, so ask me the first on its own.",
  "is it possible to ask me just the first bit, then the second? like handing in homework page by page.",
  "easy does it; i can only answer the first, then you ask the next.",
  "slow down, would you? give me the first, and we'll do the rest after.",
  "could you split that up for me? i'd rather do it in turns, like swapping pencils.",
  "can you ask me about one matter and wait for my answer? my head's still full of removal boxes.",
  "that's a heap of questions in one go, so shall we take them in turn?",
 ],
 'race51': [
  "i'm reading this on my dinner break, so i'd be grateful for a short question apiece.",
  "my head's swamped like a dinghy in a squall, so please ask the first and leave the rest for later.",
  "i've only the two hands, love, and both are full of chisels, so could you ask me just the first of those?",
  "if you'd be so kind, pick the most pressing matter and put just that to me.",
  "begging your pardon, but you're throwing more at me than i can catch, so might we take them in turn?",
  "could we take it a bit steadier, with one matter put to me and then the next?",
  "i do better with my questions served separately, as i do my peas and my pudding.",
  # missed:
  "too many sails up for me at present, so kindly ask a single matter and we'll go on from there.",
  "let's not fill the van before we've loaded the first plank; ask me the first matter on its own.",
  "pray give me your questions in single file, like ducks on the canal.",
 ],
}
# Generic texts the repository classifier calls pacing but which are not pacing:
FALSE = {'race49': ["surprisingly, i'm open on that front, so which is the sensible choice?"]}
