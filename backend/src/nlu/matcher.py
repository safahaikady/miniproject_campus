"""Multilingual fuzzy intent + entity matcher.

Pipeline (target: < 5 ms per query on a standard CPU, no LLM):

  1. normalise the text (case, punctuation, ZWJ/ZWNJ, Unicode NFC)
  2. find the campus ENTITY (department / place) mentioned, using longest alias
     wins; the matched span is removed from the query so that e.g.
     "admission office" is not mistaken for the *admissions* intent
  3. score every INTENT phrase (English + Kannada + Tulu + romanised Kannada are
     all searched together, so code-mixed speech works) with exact whole-word
     containment first and RapidFuzz token-sort / partial / per-token ratios as
     the fuzzy fallback for STT spelling variations
  4. combine into (intent, entity, confidence)
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

from .fuzzy import HAVE_RAPIDFUZZ, partial_ratio, ratio, token_sort_ratio

KANNADA_RE = re.compile(r"[ಀ-೿]")
LATIN_RE = re.compile(r"[a-z]")

FUZZY_MIN = 86          # minimum fuzzy score to accept a phrase
ACCEPT_MIN = 80         # minimum confidence to act on an intent
GENERIC = {"greeting", "thanks", "bye", "help"}   # de-prioritised when others match
SPECIFICITY = {"location": 0, "departments": 1}    # everything else = 2 (greeting/etc = 0)


def normalize(text: str) -> str:
    t = unicodedata.normalize("NFC", text or "").lower()
    t = t.replace("‌", "").replace("‍", "")
    t = "".join(ch if (ch.isalnum() or unicodedata.category(ch).startswith("M") or ch.isspace()) else " "
                for ch in t)
    return " ".join(t.split())


def has_kannada(text: str) -> bool:
    return bool(KANNADA_RE.search(text or ""))


def _is_latin(s: str) -> bool:
    return bool(LATIN_RE.search(s)) and not KANNADA_RE.search(s)


def _contains(phrase: str, text: str) -> int:
    """Return start index of `phrase` inside `text` (whole-word for Latin), else -1."""
    if not phrase:
        return -1
    if _is_latin(phrase):
        m = re.search(r"(?<![a-z0-9])" + re.escape(phrase) + r"(?![a-z0-9])", text)
        return m.start() if m else -1
    return text.find(phrase)


@dataclass
class Parse:
    intent: str | None
    entity: str | None
    confidence: float
    remainder: str = ""
    scores: dict = field(default_factory=dict)


class Matcher:
    def __init__(self, intents: dict, entities: dict):
        # intents: {intent: {lang: [phrases]}}  -> flat list of (intent, phrase)
        self.phrases: list[tuple[str, str]] = []
        for intent, by_lang in intents.items():
            for _lang, plist in by_lang.items():
                for p in plist:
                    n = normalize(p)
                    if n:
                        self.phrases.append((intent, n))
        # longest phrases first so the specific ones win ties
        self.phrases.sort(key=lambda x: -len(x[1]))

        self.aliases: list[tuple[str, str]] = []
        for ent, alist in entities.items():
            for a in alist:
                n = normalize(a)
                if n:
                    self.aliases.append((ent, n))
        self.aliases.sort(key=lambda x: -len(x[1]))
        self.using_rapidfuzz = HAVE_RAPIDFUZZ

    # ------------------------------------------------------------------ #
    def find_entity(self, q: str):
        """Return (entity_id | None, remainder_text)."""
        best = None  # (len, pos, ent, alias)
        for ent, alias in self.aliases:
            pos = _contains(alias, q)
            if pos >= 0 and (len(alias) >= 3 or _is_latin(alias)):
                cand = (len(alias), pos, ent, alias)
                if best is None or cand[0] > best[0] or (cand[0] == best[0] and cand[1] > best[1]):
                    best = cand
        if best:
            _, pos, ent, alias = best
            rem = (q[:pos] + " " + q[pos + len(alias):]).strip()
            return ent, " ".join(rem.split())

        # fuzzy fallback (misheard / misspelt names), long aliases only
        tokens = q.split()
        grams = tokens + [" ".join(tokens[i:i + 2]) for i in range(len(tokens) - 1)]
        top = (0, None, None)
        for ent, alias in self.aliases:
            if len(alias) < 6:
                continue
            if _is_latin(alias):
                for g in grams:
                    if abs(len(g) - len(alias)) <= 3:
                        s = ratio(alias, g)
                        if s >= 87 and s > top[0]:
                            top = (s, ent, g)
            elif len(alias) >= 5:
                s = partial_ratio(alias, q)
                if s >= 90 and s > top[0]:
                    top = (s, ent, None)
        if top[1]:
            rem = q.replace(top[2], " ") if top[2] else q
            return top[1], " ".join(rem.split())
        return None, q

    # ------------------------------------------------------------------ #
    def _phrase_score(self, phrase: str, q: str, q_tokens: list[str]) -> float:
        if _contains(phrase, q) >= 0:
            return 100.0
        if len(phrase) <= 3:
            return 0.0
        best = 0.0
        p_tokens = phrase.split()
        if len(p_tokens) == 1:
            for t in q_tokens:
                if len(t) >= 4 and abs(len(t) - len(phrase)) <= 3:
                    best = max(best, ratio(phrase, t))
        else:
            best = max(best, token_sort_ratio(phrase, q))
            if len(phrase) >= 6:
                best = max(best, partial_ratio(phrase, q) - 4)
        return best if best >= FUZZY_MIN else 0.0

    def classify(self, q: str):
        q_tokens = q.split()
        best: dict[str, tuple[float, int, int]] = {}
        for intent, phrase in self.phrases:
            s = self._phrase_score(phrase, q, q_tokens)
            if s <= 0:
                continue
            spec = SPECIFICITY.get(intent, 0 if intent in GENERIC else 2)
            cur = best.get(intent)
            cand = (s, spec, len(phrase))
            if cur is None or cand > cur:
                best[intent] = cand
        if not best:
            return None, 0.0, {}
        ranked = sorted(best.items(), key=lambda kv: (round(kv[1][0]), kv[1][1], kv[1][2]), reverse=True)
        top_intent, (score, _, _) = ranked[0]
        # prefer a real intent over a generic pleasantry when both matched
        if top_intent in GENERIC:
            for it, (sc, _, _) in ranked[1:]:
                if it not in GENERIC and sc >= ACCEPT_MIN:
                    top_intent, score = it, sc
                    break
        return top_intent, score, {k: round(v[0], 1) for k, v in best.items()}

    # ------------------------------------------------------------------ #
    def parse(self, text: str) -> Parse:
        q = normalize(text)
        if not q:
            return Parse(None, None, 0.0)
        entity, remainder = self.find_entity(q)
        intent, score, scores = self.classify(remainder) if remainder else (None, 0.0, {})
        if intent is None and entity:
            return Parse("entity_info", entity, 92.0, remainder, scores)
        if intent == "departments" and entity:
            # "where is the CSE department" -> directions; "CSE department" -> department card
            if scores.get("location", 0) >= ACCEPT_MIN:
                return Parse("location", entity, scores["location"], remainder, scores)
            return Parse("entity_info", entity, max(score, 92.0), remainder, scores)
        if intent is not None and score >= ACCEPT_MIN:
            return Parse(intent, entity, score, remainder, scores)
        if entity:
            return Parse("entity_info", entity, 85.0, remainder, scores)
        return Parse(None, None, score, remainder, scores)
