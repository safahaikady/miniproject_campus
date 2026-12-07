"""Fuzzy string primitives.

Uses RapidFuzz when installed (as specified in the synopsis).  If it is not
available the module falls back to a pure-Python implementation built on
difflib so that the kiosk still runs - just a little slower.
"""
from __future__ import annotations

try:  # pragma: no cover - depends on environment
    from rapidfuzz import fuzz as _fuzz

    HAVE_RAPIDFUZZ = True
    ratio = _fuzz.ratio
    partial_ratio = _fuzz.partial_ratio
    token_sort_ratio = _fuzz.token_sort_ratio
except ImportError:  # pragma: no cover
    from difflib import SequenceMatcher

    HAVE_RAPIDFUZZ = False

    def ratio(a: str, b: str) -> float:
        if not a and not b:
            return 100.0
        return 100.0 * SequenceMatcher(None, a, b, autojunk=False).ratio()

    def partial_ratio(a: str, b: str) -> float:
        if not a or not b:
            return 0.0
        short, long_ = (a, b) if len(a) <= len(b) else (b, a)
        n = len(short)
        if n == len(long_):
            return ratio(short, long_)
        best = 0.0
        for i in range(len(long_) - n + 1):
            best = max(best, ratio(short, long_[i:i + n]))
            if best >= 100:
                break
        return best

    def token_sort_ratio(a: str, b: str) -> float:
        return ratio(" ".join(sorted(a.split())), " ".join(sorted(b.split())))
