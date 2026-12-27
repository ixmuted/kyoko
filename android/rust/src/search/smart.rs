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

#[derive(Debug, Clone)]
pub struct SmartQueryPlan {
    pub primary: String,
    pub variants: Vec<String>,
    pub tokens: Vec<String>,
    pub structured: HashSet<String>,
    pub phrase: String,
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

fn is_structured_token(tok: &str) -> bool {
    let b = tok.as_bytes();
    // 4-digit year 1900..=2099
    if b.len() == 4 && b.iter().all(|c| c.is_ascii_digit()) {
        if let Ok(y) = tok.parse::<u32>() {
            if (1900..=2099).contains(&y) {
                return true;
            }
        }
    }
    // Resolutions / codecs
    if matches!(
        tok,
        "2160p" | "1080p" | "720p" | "480p" | "4k" | "8k" | "hdr" | "hdr10"
            | "uhd" | "hevc" | "x264" | "x265" | "h264" | "h265" | "av1"
    ) {
        return true;
    }
    // S01E02 / S01
    if b.len() >= 2 && b[0] == b's' && b[1].is_ascii_digit() {
        let rest = &tok[1..];
        if rest.chars().all(|c| c.is_ascii_digit() || c == 'e') {
            return true;
        }
    }
    // Dotted version like 24.04 or v2.1
    let v = tok.strip_prefix('v').unwrap_or(tok);
    if v.contains('.') && v.split('.').all(|seg| !seg.is_empty() && seg.chars().all(|c| c.is_ascii_digit())) {
        return true;
    }
    false
}

pub fn analyze_smart_query(raw_query: &str) -> SmartQueryPlan {
    let all_toks = tokenize_preserve_versions(raw_query);
    if all_toks.is_empty() {
        let trimmed = raw_query.trim().to_string();
        return SmartQueryPlan {
            primary: trimmed.clone(),
            variants: if trimmed.is_empty() { vec![] } else { vec![trimmed] },
            tokens: vec![],
            structured: HashSet::new(),
            phrase: String::new(),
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
    }
}

fn levenshtein_le_one(a: &str, b: &str) -> bool {
    let ac: Vec<char> = a.chars().collect();
    let bc: Vec<char> = b.chars().collect();
    let (la, lb) = (ac.len(), bc.len());
    if la.abs_diff(lb) > 1 {
        return false;
    }
    if ac == bc {
        return true;
    }
    if la == lb {
        return ac.iter().zip(bc.iter()).filter(|(x, y)| x != y).count() <= 1;
    }
    let (short, long) = if la < lb { (&ac, &bc) } else { (&bc, &ac) };
    let (mut i, mut j, mut diffs) = (0usize, 0usize, 0usize);
    while i < short.len() && j < long.len() {
        if short[i] == long[j] {
            i += 1;
            j += 1;
        } else {
            diffs += 1;
            if diffs > 1 {
                return false;
            }
            j += 1;
        }
    }
    true
}

fn token_match_strength(q_tok: &str, title_norm: &str, title_toks: &[String]) -> f64 {
    if title_toks.iter().any(|t| t == q_tok) {
        return 1.0;
    }
    if q_tok.len() >= 4 && title_norm.contains(q_tok) {
        return 0.92;
    }
    if q_tok.len() >= 4 {
        for tt in title_toks {
            if tt.starts_with(q_tok) || (tt.len() >= 4 && q_tok.starts_with(tt.as_str())) {
                return 0.82;
            }
        }
        for tt in title_toks {
            if tt.len() >= 4 && tt.len().abs_diff(q_tok.len()) <= 1 && levenshtein_le_one(q_tok, tt) {
                return 0.72;
            }
        }
    }
    0.0
}

pub fn score_result_relevance(item: &SearchResultItem, plan: &SmartQueryPlan) -> f64 {
    if plan.tokens.is_empty() {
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
        let strength = token_match_strength(qt, &title_norm, &title_toks);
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
    let exact_phrase = !plan.phrase.is_empty() && title_norm.contains(&plan.phrase);

    if plan.tokens.len() <= 2 {
        if !exact_phrase && matched_count < plan.tokens.len() && coverage < 0.65 {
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
            if title_norm.contains(&bg) {
                score += 12.0;
                break;
            }
        }
    }
    score += (struct_hits as f64) * 10.0;
    if item.seeders > 0 {
        score += ((f64::from(item.seeders) + 1.0).log2() * 2.4).min(18.0);
    }
    score
}

#[cfg(test)]
mod tests {
    use super::*;

    fn mk(name: &str, seeders: u32) -> SearchResultItem {
        SearchResultItem {
            name: name.to_string(),
            magnet: "magnet:?xt=urn:btih:0123456789abcdef0123456789abcdef01234567".to_string(),
            info_hash: "0123456789abcdef0123456789abcdef01234567".to_string(),
            size_bytes: 1_000_000_000,
            seeders,
            leechers: 5,
            source: "Knaben".to_string(),
            category: "General".to_string(),
        }
    }

    #[test]
    fn extracts_keywords_from_long_natural_language_description() {
        let plan = analyze_smart_query(
            "I am looking for the latest Ubuntu 24.04 desktop Linux ISO torrent download please",
        );
        assert_eq!(plan.primary, "ubuntu 24.04 desktop linux iso");
        assert!(plan.structured.contains("24.04"));
        assert!(plan.variants.len() >= 2);
    }

    #[test]
    fn ranks_exact_and_fuzzy_matches_above_unrelated_noise() {
        let plan = analyze_smart_query("interstelar 2014 1080p bluray");
        let good = mk("Interstellar.2014.1080p.BluRay.x264", 120);
        let noise = mk("Random.Documentary.2022.720p", 5000);
        assert!(score_result_relevance(&good, &plan) > 40.0);
        assert_eq!(score_result_relevance(&noise, &plan), 0.0);
    }
}
