import pytest

from analyzer.filters import clean, no_request


@pytest.mark.parametrize("raw, expected", [
    ("  two\n\n lines\t", "two lines"),
    ("The app&#39;s search is broken &amp; slow", "The app's search is broken & slow"),
    ("<p>Please add <b>dark mode</b></p>", "Please add dark mode"),
    ("I <3 this app, 5 < 6 > 4", "I <3 this app, 5 < 6 > 4"),
    ("𝐅𝐑𝐄𝐄 gift", "FREE gift"),
    ("The\u200b app\u00a0crashes\ufeff", "The app crashes"),
    ("nul\x00l and bell\x07", "null and bell"),
    ("“Checkout” doesn’t work", "\"Checkout\" doesn't work"),
    ("ایپ بند ہے 😡", "ایپ بند ہے 😡"),
])
def test_clean(raw, expected):
    assert clean(raw) == expected


@pytest.mark.parametrize("text", [
    "", "   ", "???", "...", "👋", "😀😀", "12345", "-", "N/A", "null", "https://example.com/a", "<br>",
])
def test_nothing_to_read(text):
    assert no_request(clean(text)) == "Empty"


@pytest.mark.parametrize("text", [
    "hi", "HELLO", "hello!!!", "hiiiiii", "heyyy", "Hello?", "hello hello hello", "Hi team", "Dear Sir/Madam,", "hi 👋",
    "Good morning!", "good afternoon everyone", "Assalam o Alaikum", "AOA sir", "السلام علیکم", "namaste", "hola",
    "Hello, how are you?", "Hello, hope you are having a nice day!", "Hi team, hope everyone is doing great today",
    "Happy New Year!", "Eid Mubarak to everyone", "Merry Christmas to the whole team 🎄", "Have a nice weekend",
    "thanks", "Thank you so much!", "ok", "okay thanks", "bye", "shukriya", "test", "testing 123",
    "Hiya", "hmm", "Wa alaikum assalam", "Allah hafiz",
])
def test_greetings_and_pleasantries(text):
    assert no_request(clean(text)) == "Small Talk"


@pytest.mark.parametrize("text", [
    "refund", "crash", "broken", "help", "Excellent", "Terrible.", "invoice?", "slow", "love it", "not good",
    "good app",
    "Hi, the app crashes", "hi need refund", "Hello team, my order never came", "thanks for nothing", "error 502",
    "Hello, hope you are having a nice day! My invoice is missing.", "how much?", "so good", "nothing works", "are you open today",
    "how are you going to fix this", "ایپ کام نہیں کر رہی", "La app no funciona", "app theek nahi hai",
])
def test_anything_with_a_real_word_is_kept(text):
    assert no_request(clean(text)) is None
