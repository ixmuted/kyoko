use crate::search::indexers::SearchResultItem;
use std::collections::HashSet;

const STOP_WORDS: &[&str] = &[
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
    "series", "shows", "episode", "episodes", "season", "seasons",
    "game", "games", "song", "songs", "music", "album", "book", "books",
    "software", "app", "version", "release", "official", "complete",
];

const SYNONYM_GROUPS: &[&[&str]] = &[
    &["4k", "2160p", "uhd"],
    &["1080p", "fhd"],
    &["720p", "hd"],
    &["x265", "h265", "hevc"],
    &["x264", "h264", "avc"],
    &["webdl", "webrip"],
    &["bluray", "bdrip", "brrip", "remux"],
    &["atmos", "truehd", "eac3", "ddp5"],
    &["dual", "multiaudio"],
    &["sub", "subs", "subbed"],
];

const LOW_QUALITY_TAGS: &[&str] = &[
    "cam", "hdcam", "camrip", "ts", "hdts", "telesync", "telecine", "tc", "r5",
];

#[derive(Debug, Clone)]
pub struct SmartQueryPlan {
    pub primary: String,
    pub variants: Vec<String>,
    pub tokens: Vec<String>,
    pub structured: HashSet<String>,
    pub phrase: String,
    pub required_phrases: Vec<String>,
    pub excluded: Vec<String>,
}

pub fn normalize_text(text: &str) -> String {
    let mut out = String::with_capacity(text.len());
    let mut prev_space = true;
    for c in text.chars() {
        let lc = c.to_ascii_lowercase();
        if lc.is_alphanumeric() {
            out.push(lc);
            prev_space = false;
        } else if !prev_space {
            out.push(' ');
            prev_space = true;
        }
    }
    out.trim().to_string()
}

fn tokenize_preserve_versions(raw: &str) -> Vec<String> {
    let chars: Vec<char> = raw.chars().map(|c| c.to_ascii_lowercase()).collect();
    let mut out = Vec::new();
    let mut cur = String::new();
    for (i, &c) in chars.iter().enumerate() {
        let keep_dot = c == '.'
            && i > 0
            && i + 1 < chars.len()
            && chars[i - 1].is_ascii_digit()
            && chars[i + 1].is_ascii_digit();
        if c.is_alphanumeric() || keep_dot {
            cur.push(c);
        } else if !cur.is_empty() {
            out.push(std::mem::take(&mut cur));
        }
    }
    if !cur.is_empty() {
        out.push(cur);
    }
    out
}

fn extract_operators(raw: &str) -> (String, Vec<String>, Vec<String>) {
    let mut required_phrases = Vec::new();
    let mut excluded = Vec::new();
    let mut remaining = String::with_capacity(raw.len());

    // Extract "quoted phrases"
    let mut in_quote = false;
    let mut cur_q = String::new();
    for c in raw.chars() {
        if c == '"' {
            if in_quote {
                let norm = normalize_text(&cur_q);
                if norm.len() >= 2 {
                    required_phrases.push(norm);
                }
                remaining.push(' ');
                remaining.push_str(&cur_q);
                remaining.push(' ');
                cur_q.clear();
                in_quote = false;
            } else {
                in_quote = true;
            }
        } else if in_quote {
            cur_q.push(c);
        } else {
            remaining.push(c);
        }
    }
    if !cur_q.is_empty() {
        remaining.push(' ');
        remaining.push_str(&cur_q);
    }

    // Extract -excluded tokens
    let mut kept = Vec::new();
    for word in remaining.split_whitespace() {
        if let Some(rest) = word.strip_prefix('-') {
            let clean = rest.trim().to_ascii_lowercase();
            if clean.len() >= 2 && clean.chars().all(|c| c.is_ascii_alphanumeric() || c == '.' || c == '_') {
                excluded.push(clean);
                continue;
            }
        }
        kept.push(word);
    }

    (kept.join(" "), required_phrases, excluded)
}

fn canonicalize_se_token(tok: &str) -> String {
    let b = tok.as_bytes();
    if b.len() >= 4 && b[0] == b's' {
        if let Some(e_pos) = tok[1..].find('e') {
            let s_part = &tok[1..1 + e_pos];
            let e_part = &tok[2 + e_pos..];
            if !s_part.is_empty()
                && !e_part.is_empty()
                && s_part.len() <= 2
                && e_part.len() <= 2
                && s_part.bytes().all(|c| c.is_ascii_digit())
                && e_part.bytes().all(|c| c.is_ascii_digit())
            {
                if let (Ok(sn), Ok(en)) = (s_part.parse::<u32>(), e_part.parse::<u32>()) {
                    return format!("s{sn:02}e{en:02}");
                }
            }
        }
    }
    tok.to_string()
}

fn is_structured_token(tok: &str) -> bool {
    let b = tok.as_bytes();
    if b.len() == 4 && b.iter().all(|c| c.is_ascii_digit()) {
        if let Ok(y) = tok.parse::<u32>() {
            if (1900..=2099).contains(&y) {
                return true;
            }
        }
    }
    if matches!(
        tok,
        "2160p" | "1080p" | "720p" | "480p" | "4k" | "8k" | "hdr" | "hdr10" | "fhd"
            | "uhd" | "hevc" | "x264" | "x265" | "h264" | "h265" | "av1"
            | "bluray" | "bdrip" | "brrip" | "remux" | "webdl" | "webrip"
    ) {
        return true;
    }
    if b.len() >= 2 && b[0] == b's' && b[1].is_ascii_digit() {
        let rest = &tok[1..];
        if rest.chars().all(|c| c.is_ascii_digit() || c == 'e') {
            return true;
        }
    }
    let v = tok.strip_prefix('v').unwrap_or(tok);
    if v.contains('.') && v.split('.').all(|seg| !seg.is_empty() && seg.chars().all(|c| c.is_ascii_digit())) {
        return true;
    }
    false
}

pub fn analyze_smart_query(raw_query: &str) -> SmartQueryPlan {
    let (cleaned, required_phrases, excluded) = extract_operators(raw_query);
    let raw_toks = tokenize_preserve_versions(&cleaned);
    let all_toks: Vec<String> = raw_toks.iter().map(|t| canonicalize_se_token(t)).collect();
    if all_toks.is_empty() {
        let trimmed = cleaned.trim().to_string();
        return SmartQueryPlan {
            primary: trimmed.clone(),
            variants: if trimmed.is_empty() { vec![] } else { vec![trimmed] },
            tokens: vec![],
            structured: HashSet::new(),
            phrase: String::new(),
            required_phrases,
            excluded,
        };
    }

    let mut seen = HashSet::new();
    let mut uniq_all = Vec::new();
    for t in all_toks {
        if seen.insert(t.clone()) {
            uniq_all.push(t);
        }
    }

    let mut meaningful: Vec<String> = uniq_all
        .iter()
        .filter(|t| is_structured_token(t) || (t.len() >= 2 && !STOP_WORDS.contains(&t.as_str())))
        .cloned()
        .collect();
    if meaningful.is_empty() {
        meaningful = uniq_all
            .iter()
            .filter(|t| t.len() >= 2)
            .cloned()
            .collect();
        if meaningful.is_empty() {
            meaningful = uniq_all;
        }
    }

    let structured: HashSet<String> = meaningful
        .iter()
        .filter(|t| is_structured_token(t))
        .cloned()
        .collect();

    let primary_toks: Vec<String> = meaningful.iter().take(8).cloned().collect();
    let primary = primary_toks.join(" ");

    let mut indexed: Vec<(usize, &String)> = meaningful.iter().enumerate().collect();
    indexed.sort_by(|(ia, a), (ib, b)| {
        let sa = u8::from(structured.contains(*a));
        let sb = u8::from(structured.contains(*b));
        sb.cmp(&sa)
            .then_with(|| b.len().min(12).cmp(&a.len().min(12)))
            .then_with(|| ia.cmp(ib))
    });

    let mut core_idx: Vec<usize> = indexed.iter().take(4).map(|(i, _)| *i).collect();
    core_idx.sort_unstable();
    let core = core_idx
        .iter()
        .map(|&i| meaningful[i].as_str())
        .collect::<Vec<_>>()
        .join(" ");

    let broad_take = if meaningful.len() <= 4 { 2 } else { 3 };
    let mut broad_idx: Vec<usize> = indexed.iter().take(broad_take).map(|(i, _)| *i).collect();
    broad_idx.sort_unstable();
    let broad = broad_idx
        .iter()
        .map(|&i| meaningful[i].as_str())
        .collect::<Vec<_>>()
        .join(" ");

    let mut variants = Vec::new();
    for v in [primary.clone(), core, broad] {
        let vc = v.trim().to_string();
        if !vc.is_empty() && !variants.contains(&vc) {
            variants.push(vc);
        }
    }

    let phrase = normalize_text(&primary);
    SmartQueryPlan {
        primary,
        variants,
        tokens: meaningful,
        structured,
        phrase,
        required_phrases,
        excluded,
    }
}

fn osa_distance(a: &str, b: &str, max_dist: usize) -> usize {
    let ac: Vec<char> = a.chars().collect();
    let bc: Vec<char> = b.chars().collect();
    let (la, lb) = (ac.len(), bc.len());
    if la.abs_diff(lb) > max_dist {
        return max_dist + 1;
    }
    if ac == bc {
        return 0;
    }
    let mut prev2: Vec<usize> = Vec::new();
    let mut prev: Vec<usize> = (0..=lb).collect();
    for i in 1..=la {
        let mut curr = vec![0usize; lb + 1];
        curr[0] = i;
        let mut row_min = i;
        for j in 1..=lb {
            let cost = usize::from(ac[i - 1] != bc[j - 1]);
            let mut v = (prev[j] + 1).min(curr[j - 1] + 1).min(prev[j - 1] + cost);
            if i > 1 && j > 1 && ac[i - 1] == bc[j - 2] && ac[i - 2] == bc[j - 1] {
                v = v.min(prev2[j - 2] + 1);
            }
            curr[j] = v;
            if v < row_min {
                row_min = v;
            }
        }
        if row_min > max_dist {
            return max_dist + 1;
        }
        prev2 = prev;
        prev = curr;
    }
    prev[lb]
}

fn token_match_strength(q_tok: &str, title_norm: &str, title_toks: &[String], title_compact: &str) -> f64 {
    if title_toks.iter().any(|t| t == q_tok) {
        return 1.0;
    }
    for grp in SYNONYM_GROUPS {
        if grp.contains(&q_tok) {
            for &syn in *grp {
                if title_toks.iter().any(|t| t == syn) || title_norm.contains(syn) {
                    return 0.94;
                }
            }
        }
    }
    if q_tok.len() >= 4 && (title_norm.contains(q_tok) || title_compact.contains(q_tok)) {
        return 0.92;
    }
    if q_tok.len() >= 3 {
        for tt in title_toks {
            if tt.starts_with(q_tok) || (tt.len() >= 4 && q_tok.starts_with(tt.as_str())) {
                return 0.84;
            }
        }
    }
    if q_tok.len() >= 4 {
        let budget = if q_tok.len() <= 5 { 1 } else { 2 };
        let mut best = 0.0f64;
        for tt in title_toks {
            if tt.len() < 3 || tt.len().abs_diff(q_tok.len()) > budget {
                continue;
            }
            let d = osa_distance(q_tok, tt, budget);
            if d <= budget {
                let sc = if d == 1 { 0.78 } else { 0.64 };
                if sc > best {
                    best = sc;
                }
            }
        }
        if best > 0.0 {
            return best;
        }
    }
    0.0
}

pub fn score_result_relevance(item: &SearchResultItem, plan: &SmartQueryPlan) -> f64 {
    if plan.tokens.is_empty() && plan.required_phrases.is_empty() {
        return 1.0;
    }
    if item.name.trim().is_empty() {
        return 0.0;
    }
    let title_norm = normalize_text(&item.name);
    let title_toks = tokenize_preserve_versions(&item.name);
    if title_toks.is_empty() {
        return 0.0;
    }

    for ex in &plan.excluded {
        if title_toks.iter().any(|t| t == ex) || (ex.len() >= 3 && title_norm.contains(ex.as_str())) {
            return 0.0;
        }
    }
    for rp in &plan.required_phrases {
        if !rp.is_empty() && !title_norm.contains(rp.as_str()) {
            return 0.0;
        }
    }

    let title_compact: String = title_toks.concat();
    let mut total_weight = 0.0;
    let mut matched_weight = 0.0;
    let mut matched_count = 0usize;
    let mut struct_hits = 0usize;

    for qt in &plan.tokens {
        let w = if plan.structured.contains(qt) {
            1.6
        } else if qt.len() >= 5 {
            1.25
        } else {
            1.0
        };
        total_weight += w;
        let strength = token_match_strength(qt, &title_norm, &title_toks, &title_compact);
        if strength > 0.0 {
            matched_weight += w * strength;
            matched_count += 1;
            if plan.structured.contains(qt) {
                struct_hits += 1;
            }
        }
    }

    if matched_count == 0 {
        return 0.0;
    }

    let coverage = if total_weight > 0.0 {
        matched_weight / total_weight
    } else {
        0.0
    };
    let phrase_compact = plan.phrase.replace(' ', "");
    let exact_phrase = !plan.phrase.is_empty()
        && (title_norm.contains(&plan.phrase)
            || (phrase_compact.len() >= 5 && title_compact.contains(&phrase_compact)));

    if plan.tokens.len() <= 2 {
        if !exact_phrase && matched_count < plan.tokens.len() && coverage < 0.62 {
            return 0.0;
        }
    } else {
        let min_needed = ((plan.tokens.len() as f64) * 0.42).ceil() as usize;
        let min_needed = min_needed.max(2);
        if !exact_phrase && matched_count < min_needed && coverage < 0.45 {
            return 0.0;
        }
    }

    let mut score = coverage * 55.0;
    if exact_phrase {
        score += 60.0;
    } else if plan.tokens.len() >= 2 {
        for pair in plan.tokens.windows(2) {
            let bg = format!("{} {}", pair[0], pair[1]);
            let bg_c = format!("{}{}", pair[0], pair[1]);
            if title_norm.contains(&bg) || title_compact.contains(&bg_c) {
                score += 12.0;
                break;
            }
        }
    }
    score += (struct_hits as f64) * 10.0;

    let wants_cam = plan.tokens.iter().any(|t| LOW_QUALITY_TAGS.contains(&t.as_str()));
    if !wants_cam && title_toks.iter().any(|t| LOW_QUALITY_TAGS.contains(&t.as_str())) {
        score -= 14.0;
    }

    if item.seeders > 0 {
        score += (((item.seeders as f64) + 1.0).log2() * 2.4).min(18.0);
    } else {
        score -= 4.0;
    }
    (score.max(0.01) * 1000.0).round() / 1000.0
}

pub fn smart_matches(text: &str, plan: &SmartQueryPlan) -> bool {
    let dummy = SearchResultItem {
        name: text.to_string(),
        magnet: String::new(),
        info_hash: String::new(),
        size_bytes: 0,
        seeders: 0,
        leechers: 0,
        source: String::new(),
        category: String::new(),
        date: String::new(),
        verified: false,
    };
    score_result_relevance(&dummy, plan) > 0.0
}
