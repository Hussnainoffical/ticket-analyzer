"""Cleans messages and spots the ones that ask for nothing."""
import html
import re
import unicodedata

URL = re.compile(r"(?:https?://|www\.)\S+|\b[\w-]+\.(?:com|net|org|io|co|pk)\b\S*")
QUOTES = str.maketrans("“”‘’", "\"\"''")

# Small talk = every word is in one of these lists, and at least one is a greeting.
GREETINGS = set("""
    hi hii hiya hello hey heyy hmm dear greetings morning afternoon evening night day weekend hope wish wishing
    thanks thank thx ty cheers ok okay bye goodbye welcome test testing
    year birthday holidays christmas xmas eid ramadan mubarak diwali easter jumma
    salam aoa assalam asalam alaikum walaikum assalamualaikum hafiz shukriya namaste hola bonjour ciao
    السلام علیکم وعلیکم شکریہ مبارک عید صبح شب بخیر
""".split())
FILLERS = set("""
    a an the to of and with so much many very lot i you your u it is are am how all this new
    good great nice lovely wonderful happy merry have having well fine doing going today finds message
    team sir madam ma'am everyone everybody there guys folks friends family support whole week
    o wa allah khuda bhai sab aap ap kaise hain hai ho آپ کیسے ہیں سب کو بہت جناب
""".split())


def clean(text):
    """Undo HTML, fancy unicode letters, invisible characters and odd spacing."""
    text = re.sub(r"</?[a-zA-Z][^<>]{0,500}>", " ", html.unescape(text))
    text = unicodedata.normalize("NFKC", text).translate(QUOTES)
    text = "".join(c for c in text if c.isspace() or unicodedata.category(c) not in ("Cc", "Cf"))
    return " ".join(text.split())


def no_request(text):
    """Return 'Empty' or 'Small Talk' if there is nothing to act on, otherwise None."""
    text = re.sub(r"(.)\1{2,}", r"\1", URL.sub(" ", text.lower()))  # hiiii -> hi
    words = re.findall(r"[^\W\d_]+(?:'[^\W\d_]+)*", text)
    if not words or text in ("n/a", "na", "null", "none", "nan"):
        return "Empty"
    if GREETINGS.intersection(words) and GREETINGS.union(FILLERS).issuperset(words):
        return "Small Talk"
    return None
