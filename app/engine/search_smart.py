"""Smart Google-style query understanding, synonym/operator parsing, typo-tolerant matching, and relevance ranking."""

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
    r"2160p|1080p|720p|480p|4k|8k|hdr10?|uhd|hevc|x264|x265|h264|h265|av1|fhd|"
    r"bluray|bdrip|brrip|remux|webdl|webrip|v?\d+(?:\.\d+)+)$",
    re.IGNORECASE,
)

_SEP_RE = re.compile(r'[\s._\-/\[\](){}|,:;!?"\'~`+]+')
_QUOTED_RE = re.compile(r'"([^"]{2,80})"')
_EXCLUDE_RE = re.compile(r"(?:^|\s)-([a-z0-9][a-z0-9._-]{1,30})(?=\s|$)", re.IGNORECASE)
_SE_EP_RE = re.compile(r"^s(\d{1,2})e(\d{1,2})$", re.IGNORECASE)
_SEASON_WORD_RE = re.compile(r"\bseason\s+(\d{1,2})\b", re.IGNORECASE)
_EP_WORD_RE = re.compile(r"\b(?:episode|ep)\s+(\d{1,2})\b", re.IGNORECASE)

_SYNONYM_GROUPS = (
    ("4k", "2160p", "uhd"),
    ("1080p", "fhd"),
    ("720p", "hd"),
    ("x265", "h265", "hevc"),
    ("x264", "h264", "avc"),
    ("webdl", "webrip"),
    ("bluray", "bdrip", "brrip", "remux"),
    ("atmos", "truehd", "eac3", "ddp5"),
    ("dual", "multiaudio"),
    ("sub", "subs", "subbed"),
)

_SYNONYM_MAP = {}
for _grp in _SYNONYM_GROUPS:
    _gset = frozenset(_grp)
    for _tok in _grp:
        _SYNONYM_MAP[_tok] = _gset

_LOW_QUALITY_TAGS = frozenset({"cam", "hdcam", "camrip", "ts", "hdts", "telesync", "telecine", "tc", "r5"})


def normalize_text(text: str) -> str:
    """Normalize torrent titles and queries into space-separated lowercase tokens."""
    low = str(text or "").lower()
    return _SEP_RE.sub(" ", low).strip()


def _tokenize_preserve_versions(raw: str):
    """Split text into tokens while keeping dotted versions like 24.04 intact."""
    s = str(raw or "").strip().lower()
    # Replace separators EXCEPT dots between digits (e.g., 24.04, 3.12)
    s = re.sub(r"(?<!\d)\.|\.(?!\d)", " ", s)
    s = re.sub(r'[\s_\-/\[\](){}|,:;!?"\'~`+]+', " ", s).strip()
    return [t for t in s.split(" ") if t]


def _canonicalize_season_ep(raw: str) -> str:
    """Convert 'season 1 episode 2' or 's1e2' into canonical 's01e02' / 's01'."""
    s = _SEASON_WORD_RE.sub(lambda m: f"s{int(m.group(1)):02d}", raw)
    s = _EP_WORD_RE.sub(lambda m: f"e{int(m.group(1)):02d}", s)
    s = re.sub(r"\bs(\d{1,2})\s+e(\d{1,2})\b", lambda m: f"s{int(m.group(1)):02d}e{int(m.group(2)):02d}", s, flags=re.I)
    s = re.sub(r"\bs(\d{1,2})e(\d{1,2})\b", lambda m: f"s{int(m.group(1)):02d}e{int(m.group(2)):02d}", s, flags=re.I)
    return s


def _is_structured_token(tok: str) -> bool:
    return bool(_STRUCTURED_RE.match(tok))


def analyze_smart_query(raw_query: str) -> dict:
    """Analyze a short or long descriptive query into smart search variants, operators & tokens."""
    raw = re.sub(r"\s+", " ", str(raw_query or "")).strip()
    required_phrases = [normalize_text(m) for m in _QUOTED_RE.findall(raw) if normalize_text(m)]
    excluded = [m.lower() for m in _EXCLUDE_RE.findall(raw)]

    cleaned_for_toks = _EXCLUDE_RE.sub(" ", raw)
    cleaned_for_toks = _canonicalize_season_ep(cleaned_for_toks)
    all_toks = _tokenize_preserve_versions(cleaned_for_toks)
    if not all_toks:
        return {
            "raw": raw,
            "primary": raw,
            "variants": [raw] if raw else [],
            "tokens": [],
            "structured": set(),
            "phrase": "",
            "required_phrases": required_phrases,
            "excluded": excluded,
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

    # Broad variant: top 2-3 highest-signal tokens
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
        "required_phrases": required_phrases,
        "excluded": excluded,
    }


def _osa_distance(a: str, b: str, max_dist: int) -> int:
    """Bounded Optimal String Alignment (Damerau-Levenshtein) distance with early exit."""
    la, lb = len(a), len(b)
    if abs(la - lb) > max_dist:
        return max_dist + 1
    if a == b:
        return 0
    prev2 = None
    prev = list(range(lb + 1))
    for i in range(1, la + 1):
        curr = [i] + [0] * lb
        row_min = i
        ca = a[i - 1]
        for j in range(1, lb + 1):
            cost = 0 if ca == b[j - 1] else 1
            v = min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost)
            if i > 1 and j > 1 and ca == b[j - 2] and a[i - 2] == b[j - 1]:
                t = prev2[j - 2] + 1
                if t < v:
                    v = t
            curr[j] = v
            if v < row_min:
                row_min = v
        if row_min > max_dist:
            return max_dist + 1
        prev2, prev = prev, curr
    return prev[lb]


def _levenshtein_le_one(a: str, b: str) -> bool:
    """Compatibility helper: True when OSA edit distance <= 1."""
    return _osa_distance(a, b, 1) <= 1


def _token_match_strength(q_tok: str, title_norm: str, title_toks: list, title_compact: str = "") -> float:
    """Return match strength in [0.0, 1.0] for a single query token against a title."""
    if q_tok in title_toks:
        return 1.0

    # Release-tag / codec / resolution synonym match (e.g. 4k <-> 2160p, x265 <-> hevc)
    syns = _SYNONYM_MAP.get(q_tok)
    if syns:
        for st in syns:
            if st in title_toks or st in title_norm:
                return 0.94

    # Episode shorthand cross-match (s01e02 <-> 1x02)
    m_se = _SE_EP_RE.match(q_tok)
    if m_se:
        alt_ep = f"{int(m_se.group(1))}x{int(m_se.group(2)):02d}"
        if alt_ep in title_toks or alt_ep in title_norm:
            return 0.95

    if len(q_tok) >= 4 and (q_tok in title_norm or (title_compact and q_tok in title_compact)):
        return 0.92

    if len(q_tok) >= 3:
        for tt in title_toks:
            if tt.startswith(q_tok) or (len(tt) >= 4 and q_tok.startswith(tt)):
                return 0.84

    # Typo-tolerant OSA (Damerau-Levenshtein) matching: distance 1 for len 4..5, distance 2 for len >= 6
    if len(q_tok) >= 4:
        budget = 1 if len(q_tok) <= 5 else 2
        best_fuzzy = 0.0
        for tt in title_toks:
            if len(tt) < 3 or abs(len(tt) - len(q_tok)) > budget:
                continue
            d = _osa_distance(q_tok, tt, budget)
            if d <= budget:
                sc = 0.78 if d == 1 else 0.64
                if sc > best_fuzzy:
                    best_fuzzy = sc
        if best_fuzzy > 0.0:
            return best_fuzzy
    return 0.0


def score_result_relevance(item: dict, plan: dict) -> float:
    """Compute a Google-style relevance + quality + health score for a torrent result."""
    tokens = plan.get("tokens") or []
    required_phrases = plan.get("required_phrases") or []
    excluded = plan.get("excluded") or []
    if not tokens and not required_phrases:
        return 1.0
    name = str(item.get("name") or "")
    if not name:
        return 0.0
    title_norm = normalize_text(name)
    title_toks = _tokenize_preserve_versions(name)
    if not title_toks:
        return 0.0

    # Enforce -exclude operators
    if excluded:
        title_set = set(title_toks)
        for ex in excluded:
            if ex in title_set or (len(ex) >= 3 and ex in title_norm):
                return 0.0

    # Enforce "exact phrase" operators
    for rp in required_phrases:
        if rp and rp not in title_norm:
            return 0.0

    title_compact = "".join(title_toks)
    structured = plan.get("structured") or set()
    total_weight = 0.0
    matched_weight = 0.0
    matched_count = 0
    struct_hits = 0

    for qt in tokens:
        w = 1.6 if qt in structured else (1.25 if len(qt) >= 5 else 1.0)
        total_weight += w
        strength = _token_match_strength(qt, title_norm, title_toks, title_compact)
        if strength > 0.0:
            matched_weight += w * strength
            matched_count += 1
            if qt in structured:
                struct_hits += 1

    if matched_count == 0:
        return 0.0

    coverage = matched_weight / total_weight if total_weight > 0 else 0.0
    phrase = plan.get("phrase") or ""
    exact_phrase = bool(phrase and (phrase in title_norm or (len(phrase) >= 5 and phrase.replace(" ", "") in title_compact)))

    # Relevance threshold: strict enough to block junk, flexible enough for typos & long descriptions
    if len(tokens) <= 2:
        if not exact_phrase and matched_count < len(tokens) and coverage < 0.62:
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
            if bg in title_norm or (tokens[i] + tokens[i + 1]) in title_compact:
                score += 12.0
                break
    score += struct_hits * 10.0

    # Penalize CAM/TS rips unless the user explicitly searched for them
    q_set = set(tokens)
    if not (q_set & _LOW_QUALITY_TAGS) and (set(title_toks) & _LOW_QUALITY_TAGS):
        score -= 14.0

    # Gentle log-scaled seeder health boost (healthy swarms rank higher without drowning relevance)
    try:
        seeders = max(0, int(item.get("seeders") or 0))
    except (TypeError, ValueError):
        seeders = 0
    if seeders > 0:
        score += min(18.0, math.log2(seeders + 1) * 2.4)
    else:
        score -= 4.0

    # Multi-indexer consensus bonus if merged from multiple sources
    try:
        src_count = int(item.get("indexer_count") or 1)
    except (TypeError, ValueError):
        src_count = 1
    if src_count > 1:
        score += min(8.0, (src_count - 1) * 3.0)

    return round(max(0.01, score), 3)


def smart_matches(text: str, plan: dict) -> bool:
    """Return True if text satisfies smart relevance matching for the query plan."""
    return score_result_relevance({"name": text, "seeders": 0}, plan) > 0.0
