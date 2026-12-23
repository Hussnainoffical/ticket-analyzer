"""Builds data/corpus.csv from patterns.csv and four public datasets (see SOURCES.md)."""
import csv
import io
import json
import random
import re
import urllib.request
import zlib
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE.parent / "data" / "corpus.csv"
GITHUB = "https://raw.githubusercontent.com/"
FIELDS = ["message", "category", "priority", "sentiment", "product", "source", "split"]

SLOTS = {
    "feature": ["checkout page", "payment page", "login page", "sign-up form", "search bar", "dashboard", "mobile app",
                "Android app", "iOS app", "order history", "shopping cart", "profile page", "settings page",
                "password reset", "push notifications", "live chat", "file upload", "PDF export", "CSV export",
                "calendar sync", "video player", "map view", "delivery tracking", "wishlist", "product page",
                "image gallery", "reports page", "barcode scanner", "two-factor login", "coupon field", "contact form",
                "admin panel", "booking form", "comments section", "voice messages", "group chat", "home screen",
                "camera", "API", "invoice download", "data import", "task board", "time tracker", "screen sharing",
                "backup", "reminders", "contact list", "attendance report", "payroll module", "inventory page",
                "language switcher", "audio player", "offline mode", "menu", "website", "chat window", "wallet",
                "driver app", "meal planner", "timetable", "gradebook", "workout log", "prescription page",
                "ticket page", "seat map", "photo editor", "budget page", "timesheet", "e-book reader", "chatbot"],
    "new": ["dark mode", "offline mode", "fingerprint login", "Google login", "bulk upload", "bulk delete",
            "Excel export", "PDF export", "keyboard shortcuts", "Slack integration", "WhatsApp notifications",
            "calendar view", "multi-language support", "Urdu language support", "live order tracking", "a wishlist",
            "price alerts", "custom tags", "saved filters", "a home screen widget", "voice search", "auto-save",
            "an undo button", "recurring invoices", "split payments", "Apple Pay", "guest checkout", "a size chart",
            "product comparison", "read receipts", "scheduled messages", "custom themes", "a larger font option",
            "drag and drop", "map view", "an email digest", "role-based permissions", "an audit log", "a search bar",
            "API access", "template library", "family accounts", "gift cards", "a desktop app", "tablet layout",
            "a notes section", "timezone settings", "sorting by date", "two-factor authentication", "a mute button"],
    "plan": ["Pro plan", "Premium plan", "Basic plan", "annual plan", "monthly subscription", "family plan",
             "Business plan", "Starter plan", "team plan", "student plan", "yearly subscription", "membership"],
    "item": ["baby romper", "headphones", "jacket", "running shoes", "blender", "phone case", "backpack", "kurta",
             "desk lamp", "water bottle", "smart watch", "bedsheet", "stroller", "office chair", "power bank"],
    "items": ["shoes", "handbags", "baby clothes", "mobile accessories", "watches", "furniture", "perfumes",
              "kitchen items", "winter jackets", "sunglasses"],
    "platform": ["on Chrome", "on Firefox", "on Safari", "on my iPhone", "on my iPhone 14", "on Android",
                 "on my Samsung", "on Windows 11", "on my laptop", "on my iPad", "on both my phone and laptop"],
    "when": ["today", "since yesterday", "since this morning", "since the last update", "for the past three days",
             "all week", "after I updated the app", "since Monday"],
    "when_ur": ["kal se", "subah se", "do din se", "update ke baad", "aaj"],
    "amount": ["$49", "$9.99", "$120", "Rs 2,500", "PKR 4,999", "£30", "€19.99", "$15", "Rs. 900", "AED 75"],
    "big": ["$1,000,000", "$5,000", "£250,000", "Rs 10 lakh", "$10,500,000", "25 lakh"],
    "n": [str(n) for n in range(3, 31)],
    "order": ["#48213", "#1007", "99812", "#A-5521", "ORD-7730", "#20931", "60418"],
    "country": ["Pakistan", "Canada", "Saudi Arabia", "Germany", "the UK", "Australia"],
    "city": ["Lahore", "Karachi", "Islamabad", "Dubai", "London", "Multan"],
    "os": ["iPad", "Windows", "Mac", "Android", "Linux"],
    "language": ["Arabic", "Urdu", "French", "Spanish"],
    "code": ["500", "502", "403", "1009", "E-42", "0x80070057"],
    "url": ["http://bigwin.example.com/claim", "www.deals4u.example.net", "https://offers.example.org/x7",
            "http://secure-verify.example.net", "earnfast.example.com"],
    "link": ["https://shop.example.com/cart", "https://example.com/help/returns", "www.example.com/pricing",
             "http://app.example.org/invoice/2291", "https://status.example.com"],
    "phone": ["0300-0000000", "+1 202 555 0143", "+44 7700 900123", "(212) 555-0187"],
    "percent": ["10", "20", "30", "50", "70"],
    "promo": ["SAVE20", "EID50", "WELCOME10", "BONUS100"],
    "prize": ["iPhone", "holiday trip", "gift hamper", "50 inch TV", "$500 voucher"],
    "name": ["Ali", "Sarah", "John", "Fatima", "Usman", "Maria", "Ahmed", "Emily", "Bilal"],
    "month": ["January", "March", "June", "August", "November"],
    "tool": ["Google Sheets", "Slack", "Zapier", "Notion", "WhatsApp", "Trello", "QuickBooks", "Shopify"],
    "wallet": ["PayPal", "Apple Pay", "Google Pay", "Easypaisa", "JazzCash"],
}
OPENERS = ["Hi, ", "Hello, ", "Hi team, ", "Hey, ", "Good morning, ", "Dear support, ", "Hello there. ", "Hi there, "]
CLOSERS = [" Thanks.", " Thank you!", " Please help.", " Regards, {name}", " Thanks in advance."]

BILLING = """Refund_not_showing_up request_refund transaction_charged_twice transfer_fee_charged extra_charge_on_statement
    card_payment_fee_charged card_payment_not_recognised card_payment_wrong_exchange_rate cash_withdrawal_charge
    cash_withdrawal_not_recognised direct_debit_payment_not_recognised wrong_exchange_rate_for_cash_withdrawal
    declined_card_payment pending_card_payment""".split()
BUGS = """card_not_working virtual_card_not_working contactless_not_working unable_to_verify_identity top_up_failed
    failed_transfer""".split()
QUESTIONS = """age_limit apple_pay_or_google_pay atm_support card_about_to_expire card_acceptance card_arrival
    card_delivery_estimate card_linking change_pin country_support disposable_card_limits edit_personal_details
    exchange_rate exchange_via_app fiat_currency_support get_physical_card getting_spare_card getting_virtual_card
    order_physical_card passcode_forgotten supported_cards_and_currencies terminate_account top_up_limits
    topping_up_by_card transfer_timing verify_my_identity visa_or_mastercard why_verify_identity activate_my_card""".split()
CHITCHAT = "greeting goodbye tell_joke meaning_of_life".split()
ADULT = re.compile(r"sex|xxx|horny|porn|naked|nude|girl|babe|adult|chat|flirt|fantas|saucy|randy|hungry|hardcore"
                   r"|erotic|lover|kiss|singles?\b|\bcum\b|\bluv\b|\bdat(e|ing)\b|fanc(y|ies)|lonely|alone|satisfy"
                   r"|1[68] ?(\+|y)|shit", re.I)


def fill(text):
    return re.sub(r"\{(\w+)\}", lambda m: random.choice(SLOTS[m[1]]), text)


def roughen(text):
    """Make a clean sentence look typed on a phone: case, typos, missing full stop."""
    style = random.random()
    if style < 0.25:
        text = text.lower()
    elif style < 0.29:
        text = text.upper()
    if random.random() < 0.15:
        words = text.split(" ")
        i = random.randrange(len(words))
        if len(words[i]) > 4 and words[i].isalpha():
            j = random.randrange(1, len(words[i]) - 1)
            words[i] = words[i][:j] + words[i][j + 1:]
        text = " ".join(words)
    if random.random() < 0.2:
        text = text.rstrip(".")
    return text


def generated():
    with open(HERE / "patterns.csv", encoding="utf-8", newline="") as f:
        patterns = list(csv.DictReader(f))
    for p in patterns:
        # The split is per pattern, so test sentences are never rewordings of training ones.
        split = "test" if zlib.crc32(p["pattern"].encode()) % 100 < 12 else "train"
        for _ in range(8 if "{" in p["pattern"] else 3):
            text = fill(p["pattern"])
            product = re.search(r"\[(.+?)\]", text)
            text = re.sub(r"[\[\]]", "", text)
            real = p["category"] not in ("Spam", "Small Talk")
            if random.random() < (0.25 if real else 0.08):
                text = random.choice(OPENERS) + text
            if real and random.random() < 0.2:
                text += fill(random.choice(CLOSERS))
            yield {**p, "message": roughen(text), "source": "generated", "split": split,
                   "product": re.sub(r"^an? ", "", product[1]) if product else ""}


def download(path):
    with urllib.request.urlopen(GITHUB + path, timeout=60) as r:
        return r.read().decode("utf-8")


def banking():
    kind = {**dict.fromkeys(BILLING, "Billing Issue"), **dict.fromkeys(BUGS, "Bug Report"),
            **dict.fromkeys(QUESTIONS, "General Inquiry")}
    for split, per_intent in (("train", 22), ("test", 10)):
        text = download(f"PolyAI-LDN/task-specific-datasets/master/banking_data/{split}.csv")
        rows = list(csv.DictReader(io.StringIO(text)))
        random.shuffle(rows)
        for intent in sorted({r["category"] for r in rows}):
            for r in [r for r in rows if r["category"] == intent][:per_intent]:
                yield {"message": " ".join(r["text"].split()), "category": kind.get(intent, ""), "source": "banking77",
                       "split": split}


def reviews():
    for name in ("amazon_cells", "yelp"):
        text = download("microsoft/ML-Server-Python-Samples/master/microsoftml/202/data/sentiment_analysis/"
                        f"{name}_labelled.txt")
        for line in text.strip().split("\n"):
            message, good = line.rsplit("\t", 1)
            good = good.strip() == "1"
            # A negative gadget review may describe a defect or just a bad buy, so its category stays blank.
            yield {"message": message.strip(), "category": "" if name == "amazon_cells" and not good else "General Inquiry",
                   "sentiment": "Positive" if good else "Negative", "source": "reviews"}


def chitchat():
    data = json.loads(download("clinc/oos-eval/master/data/data_full.json"))
    rows = [(text, intent) for part in ("train", "val", "test") for text, intent in data[part]]
    random.shuffle(rows)
    for intent in CHITCHAT:
        for text, _ in [r for r in rows if r[1] == intent][:100]:
            yield {"message": text, "category": "Small Talk", "source": "clinc150"}


def sms_spam():
    for line in download("justmarkham/DAT8/master/data/sms.tsv").strip().split("\n"):
        label, text = line.split("\t", 1)
        if label == "spam" and not ADULT.search(text):
            yield {"message": text.strip(), "category": "Spam", "source": "sms_spam"}


def main():
    random.seed(7)
    rows, seen, split_of = [], set(), {}
    for source in (generated, banking, reviews, chitchat, sms_spam):
        for row in source():
            letters = re.sub(r"[\W\d_]+", "", row["message"].lower())
            if row["message"].lower() in seen or not letters:
                continue
            seen.add(row["message"].lower())
            # Mass texts repeat with small changes; the same opening always lands in the same split.
            row.setdefault("split", split_of.setdefault(letters[:25], "test" if random.random() < 0.25 else "train"))
            rows.append(row)
    random.shuffle(rows)
    with open(OUT, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, FIELDS, extrasaction="ignore", restval="")
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} messages written to {OUT}")


if __name__ == "__main__":
    main()
