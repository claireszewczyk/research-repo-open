"""Provisional paired metric. Synthetic tests only. No dataset reader."""
import re
import unicodedata
from fractions import Fraction

STOP = frozenset("""
a an and are as at be been being but by can could did do does for from had has
have he her here him his how if in into is it its me more my no of on or our
she should so some than that the their them then there these they this those
to up us was we were what when where which who why will with would you your
""".split())


def tokens(text):
    normalized = unicodedata.normalize('NFKC', text).lower()
    return {w for w in re.findall(r'[^\W_]+', normalized)
            if len(w) > 1 and w not in STOP}


def exclusive(opener, replies):
    base = tokens(opener)
    sets = [tokens(r) for r in replies]
    return [words.difference(base, *sets[:i], *sets[i+1:]) for i, words in enumerate(sets)]


def contrast(opener, replies, retained, rival, followup):
    """Indices refer to the two top replies already validated by the caller."""
    if not (2 <= len(replies) <= 4 and retained != rival
            and all(i in range(len(replies)) for i in (retained, rival))):
        raise ValueError('invalid pair')
    sets = exclusive(opener, replies)
    left, right = sets[retained], sets[rival]
    if not left or not right or followup.strip() in ('', 'EMPTY STRING'):
        return None
    following = tokens(followup)
    return (Fraction(len(left & following), len(left))
            - Fraction(len(right & following), len(right)))
