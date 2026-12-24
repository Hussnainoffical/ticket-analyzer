import html
import re
import unicodedata

URL = re.compile(r"(?:https?://|www\.)\S+|\b[\w-]+\.(?:com|net|org|io|co|pk)\b\S*")

GREETINGS = set("""
    hi hii hiya helo hello hy hey heyy yo sup wassup gm gn hmm dear greetings morning mrng afternoon evening night day weekend hope wish wishing
    thanks thank thankyou thx ty cheers bye goodbye welcome test testing
    year birthday holidays christmas xmas eid ramadan mubarak diwali easter jumma
    salam aoa assalam asalam alaikum walaikum assalamualaikum hafiz bakhair shukriya namaste hola bonjour ciao
    السلام علیکم وعلیکم شکریہ مبارک عید صبح شب بخیر
""".split())

FILLERS = set("""
    a an the to of and with so much many very lot i you your u it is are am how all this new
    ok okay good great nice lovely wonderful happy merry have having well fine doing going today finds message
    team sir madam ma'am bro yaar buddy dude friend everyone everybody there guys folks friends family support whole week
    o wa allah khuda shab subha bhai sab aap ap kaise hain hai ho آپ کیسے ہیں سب کو بہت جناب
""".split())

SHORT_ANSWERS = {"ok", "okay", "k", "yes", "no", "yeah"}


def clean(text):
    # remove html tags and turn fancy letters into normal ones
    text = html.unescape(text)
    text = re.sub(r"</?[a-zA-Z][^<>]{0,500}>", " ", text)
    text = unicodedata.normalize("NFKC", text)
    text = text.replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'")

    # remove invisible characters
    text = "".join(c for c in text if c.isspace() or unicodedata.category(c) not in ("Cc", "Cf"))
    return " ".join(text.split())


def no_request(text):
    text = URL.sub(" ", text.lower())
    text = re.sub(r"(.)\1{2,}", r"\1", text)  # hiiii becomes hi
    words = set(re.findall(r"[^\W\d_]+(?:'[^\W\d_]+)*", text))

    if re.fullmatch(r"\s*\d+/\d+\s*", text):
        return None  # a rating like 10/10
    if not words or text in ("n/a", "na", "null", "none", "nan"):
        return "Empty"
    if words <= SHORT_ANSWERS:
        return "Small Talk"
    # small talk has a greeting and nothing else that matters
    if words & GREETINGS and words <= GREETINGS | FILLERS:
        return "Small Talk"
    return None
