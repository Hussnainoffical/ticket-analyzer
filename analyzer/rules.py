import re

LEVELS = ["Low", "Medium", "High", "Urgent"]
NO_PRODUCT = "Not specified"


def make_pattern(phrases):
    return re.compile("|".join(phrases), re.IGNORECASE)


def one_of(words):
    return "(?:" + "|".join(words.split()) + ")"


# hacked accounts and lost data
DANGER = make_pattern([
    r"hac?k(ed|er)", r"compromised", r"changed my (passw?o?rd|email)", r"taken over", r"unauthori[sz]ed",
    r"broke into", r"data (leak|breach)",
    r"security (leak|breach|issue|problem|hole|flaw)", r"strangers? can",
    r"(stranger|someone|somebody|hacker)\b.{0,30}\bmy account",
    r"(some(one|body) else|other people|another customer|stranger)'s",
    r"\b(all|everything|years|whole)\b.*\b(deleted|gone|lost|wiped|erased|vanished|disappeared)\b",
    r"\b(data|files|photos|records|notes|projects|progress|contacts|chats|addresses)\b.{0,20}\b(missing|deleted|gone|lost|wiped|erased|vanished|disappeared)\b",
    r"\b(lost|deleted|deletes|wiped|wipes|erased|erases)\b.{0,20}\b(data|files|photos|records|notes|projects|progress|contacts|chats)\b",
    r"\b(whole|entire|all our|everyone|nobody|production|server)\b.*\b(down|locked out|can't|cannot|fails?|stuck)\b",
    r"\bnobody\b.{0,30}\bcan\b",
])

HURRY = make_pattern([
    r"\basap+\b", r"urgent", r"immediately", r"emergency", r"critical", r"hurry", r"as soon as possible",
    r"\b(very|really|super|so) important", r"\b(reply|answer|call|respond)\b.{0,20}\b(fast|quickly|now)\b",
    r"\bneed\b.{0,40}\b(today|tonight)\b",
    r"\b(help|fix|stop|lock|needs?|please)\b.{0,40}\bright (now|away)",
    r"\b(fix|solve|freeze|cancel|block)\b.{0,30}\b(now|today)\b",
    r"\bin (an?|one|two|ten|\d+) (minutes?|hours?)\b", r"\bjaldi\b", r"فوری",
])

CAN_WAIT = make_pattern([
    r"not (very |really |that )?(urgent|important)", r"no(t in a)? (rush|hurry)", r"not an? (emergency|urgent|big)",
    r"low priority", r"some ?day",
    r"when(ever)? you (have|get) (the |some )?time", r"just (so|letting) you know", r"\bfyi\b",
    r"typo", r"spell", r"cosmetic", r"\bminor\b", r"\btiny\b", r"\bslight", r"\bsmall (thing|glitch)",
])

# the customer can not use the feature
BLOCKED = make_pattern([
    r"can'?t\b", r"cannot", r"won'?t\b", r"unable", r"refuses", r"not letting", r"\bblocking\b",
    r"(not|n't|nt|never|stopped) (work|load|open|respond|connect|finish|sync|start|play|send|sav|upload|show)",
    r"not (able to )?log ?in", r"not w\w*k", r"(keeps?|kept) (closing|stopping)", r"shuts? down",
    r"(goes|turns) (\w+ )?(black|white|blank)", r"stop(s|ped)? (work|respond|load)",
    r"(code|otp|email|sms)\b.{0,15}\b(not|never|n't|nt) (com|receiv|arriv|sen)", r"cra?sh", r"brok", r"fail", r"error",
    r"free?z", r"froze", r"stuck", r"\bhang", r"unresponsive", r"corrupt",
    r"locked", r"suspended", r"denied", r"expired", r"invalid", r"(logg?|kick)(s|ed|ing)? me out", r"kicked out",
    r"\bdown\b", r"\bdead\b", r"offline (since|for)", r"\b404\b", r"tim(es?|ed|ing) ?out", r"closes? itself",
    r"blank", r"empty page", r"nothing (happen(s|ed)|loads)", r"(does|hear) nothing",
    r"loading (forever|screen|spinner)",
    r"\bband\b", r"n(ahi|hi|i) (ho|chal|khul|kar|aa)", r"khul\w* (hi )?nahi", r"بند", r"ایرر", r"نہیں (ہو|کھل|کر)",
])

# an order or refund that did not come
WAITING = make_pattern([
    r"where('s| is) my", r"\border #?[a-z-]*\d", r"supposed to arrive", r"shipped yet",
    r"(not|n't|never) (yet )?(arrived?|received?|come|came)", r"kahan hai", r"nahi (pohncha|aya|mila)",
])


def priority(text, category, sentiment):
    if DANGER.search(text) and sentiment != "Positive":
        return "Urgent"
    if CAN_WAIT.search(text):
        return "Low"

    # start low and go up one level for each serious thing
    level = 0
    if category != "General Inquiry":
        level += 1
    if category == "Bug Report" and BLOCKED.search(text):
        level += 1
    if category in ("Billing Issue", "General Inquiry") and (sentiment == "Negative" or WAITING.search(text)):
        level += 1
    if HURRY.search(text):
        level += 1
    return LEVELS[level]


# a product name is 1 to 4 words
STOP_WORDS = one_of("""the an? and or it i we you so too until right now today please pls plz bro bug issue problem where
    what when how some any hi hey hello yo dear sir madam bhai yaar im i'm ur such kindly""")
WORD = rf"(?!{STOP_WORDS}\b)[\w'-]+"
NAME = rf"((?:{WORD} ){{0,3}}?{WORD})"

# finds the name in sentences like please add dark mode to the app
ASK = (r"(?:add|adding|have|having|had|include|support|see|get|need|want|build|bring back|put in|request:"
       r"|(?:integrate|connect) (?:with|to)|(?:there|there's|is|still) no)")
NOT_A_FEATURE = one_of("an? the some to this that it them one more been you any my your who time every option button way "
                       "kar karo karein aa")
AFTER_FEATURE = one_of("to in on for so please option feature support button that when and like with after too")
NEW_FEATURE = make_pattern([
    rf"\b{ASK} (?:support for |an option for |something like )?(?:an? |the |some )?"
    rf"(?!{NOT_A_FEATURE}\b){NAME}(?= {AFTER_FEATURE}\b| ?[.,!?:;]|$)"
])

# finds the name in sentences like i need milk or where is my bag
NOT_WANTED = one_of(r"""something anything some\w+ any\w+ help to it this that them more info information my your new
    better one advice support money refund know talk""")
WANTED = make_pattern([rf"\b(?:(?:i|we) (?:need|want)(?: to (?:buy|order|get|fix|return))?|where (?:is|are)) "
                       rf"(?:an? |the |this |my |some )?(?!{NOT_WANTED}\b)((?:{WORD} ?){{1,2}})(?= |[.,!?]|$)"])

# finds the name in sentences like there is a typo on the pricing page
SCREEN_PART = make_pattern([r"\b(?:the|your|my|our) ((?:[\w-]+ ){1,2}?"
                            r"(?:page|button|screen|form|menu|link|icon|tab|field|section|email|report))\b"])

# finds the name in sentences like the video player keeps freezing
NOT_A_PRODUCT = one_of(r"""
    the your my our this that it there here i we he she they you what why how who which when if do does is are can
    could will nothing everything some\w+ nobody everyone people items? things? half both all other whole same only new
    last problem issue reason error update quality price bill money refund payment orders? parcel package team staff
    support service agent driver rider courier doctor teacher app website site""")
VERB = one_of("""
    is isn'?t are aren'?t was were has had does doesn'?t do don'?t did didn'?t won'?t can'?t cannot not never still just
    always only now keeps? shows? says? thinks? goes gets? takes? comes? gives? turns? turned looks? sounds? plays?
    works? loads? opens? closes? quit crash stop freez fail hangs resets sync disappear nahi""")
SUBJECT = make_pattern([rf"(?:^|[.!?] |\b(?:the|your|my|our) )(?!{NOT_A_PRODUCT}\b){NAME} {VERB}"])

COMMON = make_pattern([r"\b(checkout|login|search|delivery|subscription|account|parcel|rider|support|packing|packaging|invoice|free trial)\b"])
APP = make_pattern([r"\b(app|website|site)\b"])


class ProductFinder:
    def __init__(self, names):
        self.names = {name.lower(): name for name in names}
        # long names first so mobile app wins over app
        longest_first = sorted(self.names, key=len, reverse=True)
        self.known = re.compile(r"\b(" + "|".join(re.escape(name) for name in longest_first) + r")\b", re.IGNORECASE)

    def find(self, text, category):
        if category == "Feature Request":
            patterns = [NEW_FEATURE, self.known]
        elif category == "Billing Issue":
            patterns = [self.known]
        elif category == "Bug Report":
            patterns = [self.known, SCREEN_PART, WANTED, SUBJECT]
        else:
            patterns = [self.known, WANTED, SUBJECT]

        for pattern in patterns + [COMMON, APP]:
            match = pattern.search(text)
            if match:
                known = self.known.search(match[1])
                if known:
                    return self.names[known[1].lower()]
                return match[1].lower().strip()
        return NO_PRODUCT


def reply(category, level, sentiment, product):
    has_product = product != NO_PRODUCT

    if category == "Bug Report" and level == "Low":
        about = f" about the {product}" if has_product else ""
        if sentiment == "Negative":
            return (f"We're sorry for the issue{about}. We've added it to our list of fixes. "
                    "If you notice anything else, please tell us.")
        return (f"Thank you for letting us know{about}. We've added it to our list of fixes. "
                "If you notice anything else, please tell us.")

    if category == "Bug Report":
        trouble = f"with the {product}" if has_product else "this has caused you"
        urgent = " as an urgent case" if level == "Urgent" else ""
        return (f"We're sorry about the trouble {trouble}. We've passed it to our technical team{urgent}. "
                "Could you send us a screenshot and tell us which device or browser you use? "
                "It will help us find the cause faster.")

    if category == "Feature Request":
        name = f"{product} " if has_product else ""
        return (f"Thank you for your {name}suggestion. We've shared it with our product team. "
                "We can't promise a date, but requests like yours help us decide what to build next.")

    if category == "Billing Issue":
        if sentiment == "Negative":
            opening = "We're sorry about this payment problem."
        else:
            opening = "Thank you for contacting us about billing."
        return (f"{opening} Our billing team will check your account and reply with what they find. "
                "Please send us your order or invoice number so we can look it up quickly.")

    if sentiment == "Positive":
        name = f"the {product}" if has_product else "us"
        return (f"Thank you for the kind words! We're glad you're happy with {name}, "
                "and we'll pass this on to the team.")

    if sentiment == "Negative":
        return ("We're sorry we let you down, and thank you for telling us. Someone from our team will look into this "
                "and reply to you. If it's about an order, please send us the order number.")

    return ("Thank you for your message. Someone from our support team will reply with the details soon. "
            "If it's about an order, please include the order number.")
