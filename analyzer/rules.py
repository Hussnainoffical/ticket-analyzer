"""Priority, product name and reply for the local engine.

These are plain rules rather than a model so a support team can read and change them.
"""
import re

LEVELS = ("Low", "Medium", "High", "Urgent")
NO_PRODUCT = "Not specified"


def _pattern(*parts):
    return re.compile("|".join(parts), re.IGNORECASE)


def _any(words):
    return f"(?:{'|'.join(words.split())})"


DANGER = _pattern(
    r"hack(ed|er)", r"compromised", r"taken over", r"unauthori[sz]ed", r"broke into", r"data (leak|breach)",
    r"security (leak|breach|issue|problem|hole|flaw)", r"strangers? can",
    r"(some(one|body) else|other people|another customer|stranger)'s",
    r"\b(all|everything|years)\b.*\b(deleted|gone|lost|wiped|erased|vanished|disappeared)\b",
    r"\b(data|files|photos|records|notes|projects)\b.{0,20}\b(missing|deleted|gone|lost|wiped|erased|vanished|disappeared)\b",
    r"\b(whole|entire|all our|everyone|nobody|production|server)\b.*\b(down|locked out|can't|cannot|fails?|stuck)\b",
    r"\bnobody\b.{0,30}\bcan\b",
)
HURRY = _pattern(
    r"\basap\b", r"urgent", r"immediately", r"emergency", r"critical", r"hurry", r"as soon as possible",
    r"\b(help|fix|stop|lock|needs?|please)\b.{0,40}\bright (now|away)", r"\b(fix|freeze|cancel|block) (this|it) (now|today)",
    r"\bin (an?|one|two|ten|\d+) (minutes?|hours?)\b", r"\bjaldi\b", r"فوری",
)
CAN_WAIT = _pattern(
    r"not (very |really |that )?(urgent|important)", r"no (rush|hurry)", r"low priority", r"some ?day",
    r"when(ever)? you (have|get) (the |some )?time", r"just (so|letting) you know", r"\bfyi\b",
    r"typo", r"spell", r"cosmetic", r"\bminor\b", r"\btiny\b", r"\bslight", r"\bsmall (thing|glitch)",
)
BLOCKED = _pattern(
    r"can'?t\b", r"cannot", r"won'?t\b", r"unable", r"refuses", r"not letting", r"\bblocking\b",
    r"(not|n't|nt|never|stopped) (work|load|open|respond|connect|finish|sync|start|play)",
    r"crash", r"brok", r"fail", r"error", r"free?z", r"froze", r"stuck", r"\bhang", r"unresponsive", r"corrupt",
    r"locked", r"suspended", r"denied", r"expired", r"invalid", r"(log|kick)(s|ed) me out", r"kicked out",
    r"\bdown\b", r"\bdead\b", r"offline (since|for)", r"\b404\b", r"tim(es?|ed|ing) ?out", r"closes itself",
    r"blank", r"empty page", r"nothing (happens|loads)", r"(does|hear) nothing", r"loading (forever|screen)",
    r"\bband\b", r"nahi (ho|chal|khul|kar|aa)", r"بند", r"ایرر", r"نہیں (ہو|کھل|کر)",
)
WAITING = _pattern(
    r"where('s| is) my", r"\border #?[a-z-]*\d", r"supposed to arrive", r"shipped yet",
    r"(not|n't|never) (yet )?(arrived?|received?|come|came)", r"kahan hai", r"nahi (pohncha|aya|mila)",
)


def priority(text, category, sentiment):
    """Start from the category, then move up or down on what the customer says."""
    if sentiment != "Positive" and DANGER.search(text):
        return "Urgent"
    if CAN_WAIT.search(text):
        return "Low"
    level = 0 if category == "General Inquiry" else 1
    if category == "Bug Report":
        level += bool(BLOCKED.search(text))
    elif category != "Feature Request":
        level += sentiment == "Negative" or bool(WAITING.search(text))
    level += bool(HURRY.search(text))
    return LEVELS[min(level, 3)]


class ProductFinder:
    """Finds the product or feature a message is about."""

    WORD = r"(?!(?:the|an?|and|or|it|i|we|you|so|too|until)\b)[\w'-]+"
    NAME = rf"((?:{WORD} ){{0,3}}?{WORD})"

    # "add <name> to", "there is no <name>"
    REQUEST = (r"(?:add|adding|have|having|had|include|support|see|get|need|want|build|bring back|put in|request:"
               r"|(?:integrate|connect) (?:with|to)|(?:there|there's|is|still) no)")
    NOT_REQUESTED = _any("an? the some to this that it them one more been you any my your who time every option button way "
                         "kar karein aa")
    AFTER = _any("to in on for so please option feature support button that when and like with after too")
    REQUESTED = _pattern(rf"\b{REQUEST} (?:support for |an option for |something like )?(?:an? |the |some )?"
                         rf"(?!{NOT_REQUESTED}\b){NAME}(?= {AFTER}\b| ?[.,!?:;]|$)")

    # "the <name> button"
    PART = _pattern(r"\b(?:the|your|my|our) ((?:[\w-]+ ){1,2}?"
                    + _any("page button screen form menu link icon tab field section email report") + r")\b")

    # "the <name> keeps freezing", but not when the name is a person, a parcel or a pronoun
    NOT_A_SUBJECT = _any(r"""
        the your my our this that it there here i we he she they you what why how who which when if do does is are can
        could will nothing everything some\w+ nobody everyone people items? things? half both all other whole same only new
        last problem issue reason error update quality price bill money refund payment orders? parcel package team staff
        support service agent driver rider courier doctor teacher app website site""")
    VERB = _any("""
        is isn'?t are aren'?t was were has had does doesn'?t do don'?t did didn'?t won'?t can'?t cannot not never still just
        always only now keeps? shows? says? thinks? goes gets? takes? comes? gives? turns? turned looks? sounds? plays?
        works? loads? opens? closes? quit crash stop freez fail hangs resets sync disappear nahi""")
    SUBJECT = _pattern(rf"(?:^|[.!?] |\b(?:the|your|my|our) )(?!{NOT_A_SUBJECT}\b){NAME} {VERB}")

    COMMON = _pattern(r"\b(checkout|login|search|delivery|subscription|account)\b"), _pattern(r"\b(app|website|site)\b")

    def __init__(self, names):
        self.names = {n.lower(): n for n in names}
        longest_first = sorted(map(re.escape, self.names), key=len, reverse=True)
        self.known = _pattern(r"\b(" + "|".join(longest_first) + r")\b")

    def __call__(self, text, category):
        patterns = {"Feature Request": [self.REQUESTED, self.known], "Bug Report": [self.known, self.PART, self.SUBJECT],
                    "General Inquiry": [self.known, self.SUBJECT], "Billing Issue": [self.known]}
        for pattern in (*patterns[category], *self.COMMON):
            match = pattern.search(text)
            if match:
                known = self.known.search(match[1])
                return self.names[known[1].lower()] if known else match[1].lower()
        return NO_PRODUCT


def reply(category, level, sentiment, product):
    """Draft a reply. It never promises a refund, a date or a fix."""
    named = product != NO_PRODUCT
    if category == "Bug Report":
        if level == "Low":
            return (f"Thank you for letting us know{f' about the {product}' if named else ''}. We've added it to our list "
                    "of fixes. If you notice anything else, please tell us.")
        return (f"We're sorry about the trouble{f' with the {product}' if named else ' this has caused you'}. We've passed "
                f"it to our technical team{' as an urgent case' if level == 'Urgent' else ''}. Could you send us a "
                "screenshot and tell us which device or browser you use? It will help us find the cause faster.")
    if category == "Feature Request":
        return (f"Thank you for your {f'{product} ' if named else ''}suggestion. We've shared it with our product team. "
                "We can't promise a date, but requests like yours help us decide what to build next.")
    if category == "Billing Issue":
        opening = ("We're sorry about this payment problem." if sentiment == "Negative"
                   else "Thank you for contacting us about billing.")
        return (f"{opening} Our billing team will check your account and reply with what they find. Please send us your "
                "order or invoice number so we can look it up quickly.")
    if sentiment == "Positive":
        return (f"Thank you for the kind words! We're glad you're happy with {f'the {product}' if named else 'us'}, "
                "and we'll pass this on to the team.")
    if sentiment == "Negative":
        return ("We're sorry we let you down, and thank you for telling us. Someone from our team will look into this and "
                "reply to you. If it's about an order, please send us the order number.")
    return ("Thank you for your message. Someone from our support team will reply with the details soon. If it's about an "
            "order, please include the order number.")
