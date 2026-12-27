"""Smart Google-style query understanding, fallback expansion, and relevance ranking."""

import math
import re

# Conversational / natural-language filler and generic torrent noise words.
# Only stripped when meaningful content tokens remain.
_STOP_WORDS = frozenset({
    "a", "an", "the", "and", "or", "but", "of", "in", "on", "at", "to", "for",
    "with", "from", "by", "about", "as", "into", "like", "through", "after",
    "over", "between", "out", "against", "during", "without", "before", "under",
    "around", "among", "am", "is", "are", "was", "were", "be", "been", "being",
    "have", "has", "had", "do", "does", "did", "will", "would", "shall",
    "should", "can", "could", "may", "might", "must", "i", "me", "my", "we",
    "our", "you", "your", "he", "she", "it", "its", "they", "them", "their",
    "this", "that", "these", "those", "what", "which", "who", "whom", "where",
    "when", "why", "how", "all", "any", "both", "each", "few", "more", "most",
    "other", "some", "such", "no", "nor", "not", "only", "own", "same", "so",
    "than", "too", "very", "just", "please", "pls", "plz", "hey", "hi", "hello",
    "need", "want", "looking", "search", "find", "get", "give", "show", "help",
    "download", "downloading", "torrent", "torrents", "magnet", "link", "links",
    "file", "files", "free", "full", "watch", "online", "stream", "streaming",
    "best", "good", "latest", "newest", "new", "working", "fast", "safe",
    "high", "quality", "movie", "movies", "film", "films", "video", "videos",
    "series", "show", "shows", "episode", "episodes", "season", "seasons",
    "game", "games", "song", "songs", "music", "album", "book", "books",
    "software", "app", "version", "release", "official", "complete",
})

_STRUCTURED_RE = re.compile(
    r"^(?:(?:19|20)\d{2}|s\d{1,2}e\d{1,2}|s\d{1,2}|\d{1,2}x\d{1,2}|"
    r"2160p|1080p|720p|480p|4k|8k|hdr10?|uhd|hevc|x264|x265|h264|h265|av1|"
    r"v?\d+(?:\.\d+)+)$",
    re.IGNORECASE,
)

_SEP_RE = re.compile(r"[\s._\-/\[\](){}|,:;!?\"'~`+]+")


def normalize_text(text: str) -> str:
    """Normalize torrent titles and queries into space-separated lowercase tokens."""
    low = str(text or "").lower()
    return _SEP_RE.sub(" ", low).strip()


def _tokenize_preserve_versions(raw: str):
    """Split text into tokens while keeping dotted versions like 24.04 intact."""
    s = str(raw or "").strip().lower()
    # Replace separators EXCEPT dots between digits (e.g., 24.04, 3.12)
    s = re.sub(r"(?<!\d)\.(?!\d)", " ", s)
    s = re.sub(r"[\s_\-/\[\](){}|,:;!?\"'~`+]+", " ", s).strip()
    return [t for t in s.split(" ") if t]


def _is_structured_token(tok: str) -> bool:
    return bool(_STRUCTURED_RE.match(tok))


def analyze_smart_query(raw_query: str) -> dict:
    """Analyze a short or long descriptive query into smart search variants & tokens."""
    raw = re.sub(r"\s+", " ", str(raw_query or "")).strip()
    all_toks = _tokenize_preserve_versions(raw)
    if not all_toks:
        return {
            "raw": raw,
            "primary": raw,
            "variants": [raw] if raw else [],
            "tokens": [],
            "structured": set(),
            "phrase": "",
        }

    # Deduplicate while preserving order
    seen = set()
    uniq_all = []
    for t in all_toks:
        if t not in seen:
            seen.add(t)
            uniq_all.append(t)

    meaningful = [t for t in uniq_all if _is_structured_token(t) or (t not in _STOP_WORDS and len(t) >= 2)]
    if not meaningful:
        meaningful = [t for t in uniq_all if len(t) >= 2] or uniq_all

    structured = {t for t in meaningful if _is_structured_token(t)}

    # Primary query: cap to 8 meaningful tokens so indexers don't choke on essays
    primary_toks = meaningful[:8]
    primary = " ".join(primary_toks)

    # Rank tokens by signal strength (structured + longer/rarer words) for fallback variants
    scored = sorted(
        enumerate(meaningful),
        key=lambda pair: (
            1 if pair[1] in structured else 0,
            min(len(pair[1]), 12),
            -pair[0],
        ),
        reverse=True,
    )

    # Core variant: top 4 highest-signal tokens in original order
    core_idx = sorted(i for i, _ in scored[:4])
    core = " ".join(meaningful[i] for i in core_idx)

    # Broad variant: top 2-3 highest-signal tokens (preferring non-resolution title words + year)
    broad_idx = sorted(i for i, _ in scored[:2 if len(meaningful) <= 4 else 3])
    broad = " ".join(meaningful[i] for i in broad_idx)

    variants = []
    for v in (primary, core, broad):
        v_clean = v.strip()
        if v_clean and v_clean not in variants:
            variants.append(v_clean)

    return {
        "raw": raw,
        "primary": primary,
        "variants": variants,
        "tokens": meaningful,
        "structured": structured,
        "phrase": normalize_text(primary),
    }


def _levenshtein_le_one(a: str, b: str) -> bool:
    """Fast O(n) check whether two tokens are within edit distance <= 1."""
    la, lb = len(a), len(b)
    if abs(la - lb) > 1:
        return False
    if a == b:
        return True
    if la == lb:
        diffs = 0
        for ca, cb in zip(a, b):
            if ca != cb:
                diffs += 1
                if diffs > 1:
                    return False
        return True
    # Ensure a is shorter
    if la > lb:
        a, b = b, a
        la, lb = lb, la
    i = j = diffs = 0
    while i < la and j < lb:
        if a[i] == b[j]:
            i += 1
            j += 1
        else:
            diffs += 1
            if diffs > 1:
                return False
            j += 1
    return True


def _token_match_strength(q_tok: str, title_norm: str, title_toks: list) -> float:
    """Return match strength in [0.0, 1.0] for a single query token against a title."""
    if q_tok in title_toks:
        return 1.0
    if len(q_tok) >= 4 and q_tok in title_norm:
        return 0.92
    if len(q_tok) >= 4:
        for tt in title_toks:
            if tt.startswith(q_tok) or (len(tt) >= 4 and q_tok.startswith(tt)):
                return 0.82
        for tt in title_toks:
            if len(tt) >= 4 and abs(len(tt) - len(q_tok)) <= 1 and _levenshtein_le_one(q_tok, tt):
                return 0.72
    return 0.0


def score_result_relevance(item: dict, plan: dict) -> float:
    """Compute a Google-style relevance + health score for a torrent result."""
    tokens = plan.get("tokens") or []
    if not tokens:
        return 1.0
    name = str(item.get("name") or "")
    if not name:
        return 0.0
    title_norm = normalize_text(name)
    title_toks = _tokenize_preserve_versions(name)
    if not title_toks:
        return 0.0

    structured = plan.get("structured") or set()
    total_weight = 0.0
    matched_weight = 0.0
    matched_count = 0
    struct_hits = 0

    for qt in tokens:
        w = 1.6 if qt in structured else (1.25 if len(qt) >= 5 else 1.0)
        total_weight += w
        strength = _token_match_strength(qt, title_norm, title_toks)
        if strength > 0.0:
            matched_weight += w * strength
            matched_count += 1
            if qt in structured:
                struct_hits += 1

    if matched_count == 0:
        return 0.0

    coverage = matched_weight / total_weight if total_weight > 0 else 0.0
    phrase = plan.get("phrase") or ""
    exact_phrase = bool(phrase and phrase in title_norm)

    # Relevance threshold: strict enough to block junk, flexible enough for long descriptions
    if len(tokens) <= 2:
        if not exact_phrase and matched_count < len(tokens) and coverage < 0.65:
            return 0.0
    else:
        min_needed = max(2, math.ceil(len(tokens) * 0.42))
        if not exact_phrase and matched_count < min_needed and coverage < 0.45:
            return 0.0

    score = coverage * 55.0
    if exact_phrase:
        score += 60.0
    elif len(tokens) >= 2:
        # Adjacent bigram bonus for multi-word titles
        for i in range(len(tokens) - 1):
            bg = f"{tokens[i]} {tokens[i + 1]}"
            if bg in title_norm:
                score += 12.0
                break
    score += struct_hits * 10.0

    # Gentle log-scaled seeder health boost (healthy swarms rank higher without drowning relevance)
    try:
        seeders = max(0, int(item.get("seeders") or 0))
    except (TypeError, ValueError):
        seeders = 0
    if seeders > 0:
        score += min(18.0, math.log2(seeders + 1) * 2.4)
    return round(score, 3)


def smart_matches(text: str, plan: dict) -> bool:
    """Return True if text satisfies smart relevance matching for the query plan."""
    return score_result_relevance({"name": text, "seeders": 0}, plan) > 0.0
