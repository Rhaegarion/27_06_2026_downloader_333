"""
Category matching and report-format selection.

    raw category text from the DB  ->  CategoryMatcher  ->  canonical category
    canonical counts x weights     ->  choose_plan()    ->  ordered section list

Matching is typo-tolerant and fully offline (difflib), so stations that spell
categories slightly differently still land on the right format.
"""
from __future__ import annotations

import difflib
import re
from collections import Counter
from typing import Dict, Iterable, List, Tuple

from backend.core.app_config import ReportConfig

UNKNOWN = "Unknown"
_SPLIT = re.compile(r"[,;|/\n]+")
_ABBREV = {"commn": "communication", "comm": "communication", "tech": "technology",
           "defense": "defence", "intl": "intelligence", "int": "intelligence",
           "govt": "government", "pak": "pakistan"}


def normalise(text: str) -> str:
    t = str(text or "").lower()
    t = t.replace("&", " and ")
    t = re.sub(r"[^a-z0-9 ]+", " ", t)          # drops *, dots, hyphens, brackets
    words = [_ABBREV.get(w, w) for w in t.split()]
    return " ".join(words)


class CategoryMatcher:
    def __init__(self, rc: ReportConfig):
        self.rc = rc
        self.lookup: Dict[str, str] = {}
        for name, spec in rc.categories.items():
            self.lookup[normalise(name)] = name
            for a in spec.aliases:
                self.lookup[normalise(a)] = name
        self._keys = list(self.lookup.keys())
        self._cache: Dict[str, Tuple[str, float]] = {}

    def match(self, raw: str) -> Tuple[str, float]:
        """Return (canonical category, confidence 0-1). Unmatched -> ('Unknown', 0)."""
        key = normalise(raw)
        if not key:
            return UNKNOWN, 0.0
        if key in self._cache:
            return self._cache[key]
        if key in self.lookup:
            res = (self.lookup[key], 1.0)
        else:
            res = (UNKNOWN, 0.0)
            # 1) close spelling of the whole string
            best = difflib.get_close_matches(key, self._keys, n=1, cutoff=self.rc.fuzzy_threshold)
            if best:
                res = (self.lookup[best[0]],
                       difflib.SequenceMatcher(None, key, best[0]).ratio())
            else:
                # 2) same words in a different order / one extra word
                kw = set(key.split())
                for k in self._keys:
                    cw = set(k.split())
                    if len(cw) > 1 and cw <= kw and len(kw) - len(cw) <= 1:
                        res = (self.lookup[k], 0.8)
                        break
        self._cache[key] = res
        return res

    def split_and_match(self, raw) -> List[str]:
        """A cell may hold several categories ('Smuggling, Narcotics')."""
        parts = [p for p in _SPLIT.split(str(raw or "")) if p.strip()]
        if not parts:
            return [UNKNOWN]
        out = []
        for p in parts:
            cat, _ = self.match(p)
            if cat not in out:
                out.append(cat)
        return out

    def weight(self, cat: str) -> float:
        spec = self.rc.categories.get(cat)
        return spec.weight if spec else self.rc.unknown_weight

    def format_of(self, cat: str) -> str:
        spec = self.rc.categories.get(cat)
        return spec.format if spec else self.rc.general_format


def tag_records(records: List[Dict], matcher: CategoryMatcher) -> Dict[str, str]:
    """Adds `categories` (canonical list) to every record. Returns the
    raw->canonical mapping for values that were not an exact match, so the
    UI/log can show what was auto-corrected or left unknown."""
    corrections: Dict[str, str] = {}
    for r in records:
        raw = r.get("category")
        cats = matcher.split_and_match(raw)
        r["categories"] = cats
        if raw and normalise(raw) not in matcher.lookup:
            corrections[str(raw)] = ", ".join(cats)
    return corrections


def score_formats(records: Iterable[Dict], matcher: CategoryMatcher) -> Dict:
    cat_counts: Counter = Counter()
    for r in records:
        cats = r.get("categories") or [UNKNOWN]
        for c in cats:
            cat_counts[c] += 1.0 / len(cats)    # a multi-category call counts once in total
    fmt_scores: Counter = Counter()
    cat_scores: Dict[str, float] = {}
    for c, n in cat_counts.items():
        s = n * matcher.weight(c)
        cat_scores[c] = s
        fmt_scores[matcher.format_of(c)] += s
    total = sum(fmt_scores.values()) or 1.0
    return {
        "category_counts": {c: round(n, 2) for c, n in cat_counts.most_common()},
        "category_scores": dict(sorted(cat_scores.items(), key=lambda kv: -kv[1])),
        "format_scores": {f: round(s, 2) for f, s in fmt_scores.most_common()},
        "format_shares": {f: round(s / total, 3) for f, s in fmt_scores.most_common()},
    }


def choose_plan(scores: Dict, matcher: CategoryMatcher) -> Dict:
    """Pick primary + secondary formats and build the ordered section list.
    Each body section carries the canonical categories whose notes it should see
    (empty list = all notes)."""
    rc = matcher.rc
    shares = scores["format_shares"]
    # The general format is only a fallback: a specific format wins whenever it
    # carries at least primary_min_share of the weighted score, even if
    # Miscellaneous/Business calls are more numerous.
    specific = [f for f in shares if f != rc.general_format and f in rc.formats]
    primary = rc.general_format
    if specific and shares[specific[0]] >= rc.primary_min_share:
        primary = specific[0]
    ranked = specific
    secondary = [f for f in ranked
                 if f != primary and shares[f] >= rc.secondary_min_share][: rc.max_secondary_formats]

    def cats_for(fmt: str) -> List[str]:
        cats = [c for c in scores["category_counts"] if matcher.format_of(c) == fmt]
        return cats

    body: List[Dict] = []
    for s in rc.opening_sections:
        body.append({"title": s.title, "guidance": s.guidance, "categories": [], "kind": "opening"})
    pcats = [] if primary == rc.general_format else cats_for(primary)
    for s in rc.formats[primary].sections:
        body.append({"title": s.title, "guidance": s.guidance, "categories": pcats,
                     "kind": "primary"})
    seen = {b["title"] for b in body}
    for f in secondary:
        for s in rc.formats[f].sections[: rc.secondary_sections_each]:
            if s.title not in seen:
                body.append({"title": s.title, "guidance": s.guidance,
                             "categories": cats_for(f), "kind": "secondary"})
                seen.add(s.title)
    for s in rc.closing_sections:
        body.append({"title": s.title, "guidance": s.guidance, "categories": [], "kind": "closing"})

    return {
        "primary_format": primary,
        "primary_title": rc.formats[primary].title,
        "secondary_formats": secondary,
        "summary": {"title": rc.summary_section.title, "guidance": rc.summary_section.guidance},
        "body": body,
    }
