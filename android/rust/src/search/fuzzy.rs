use std::collections::HashMap;

/// Typo-tolerant fuzzy search engine matching Kyoko's Web/Android `FuzzySearch` algorithm.
///
/// Combines case/accent folding, exact & prefix substring ranking, separator-agnostic compact
/// matching, bounded Optimal String Alignment (Damerau-Levenshtein) edit distance with
/// length-adaptive typo budgets and early row-min exit, and Sørensen-Dice bigram similarity.
pub struct PreparedQuery {
    q_norm: String,
    q_comp: String,
    q_toks: Vec<String>,
}

impl PreparedQuery {
    pub fn new(raw: &str) -> Self {
        let q_norm = normalize(raw).trim().to_string();
        let q_comp = compact_alnum(&q_norm);
        let q_toks = split_tokens(&q_norm);
        Self {
            q_norm,
            q_comp,
            q_toks,
        }
    }

    pub fn is_empty(&self) -> bool {
        self.q_norm.is_empty()
    }

    /// Returns 0 for no match, or a positive relevance score (higher = better match).
    pub fn score(&self, fields: &[&str]) -> i32 {
        if self.q_norm.is_empty() {
            return 1000;
        }

        let mut combined = String::new();
        for &f in fields {
            let trimmed = f.trim();
            if !trimmed.is_empty() {
                if !combined.is_empty() {
                    combined.push(' ');
                }
                combined.push_str(trimmed);
            }
        }
        let t_norm = normalize(&combined);
        if t_norm.is_empty() {
            return 0;
        }
        if self.q_norm == t_norm {
            return 1000;
        }
        if let Some(idx) = t_norm.find(&self.q_norm) {
            if idx == 0 {
                return 940;
            }
            let char_idx = t_norm[..idx].chars().count().min(60) as i32;
            return (920 - char_idx).max(860);
        }

        let t_comp = compact_alnum(&t_norm);
        if self.q_comp.len() >= 2 && t_comp.contains(&self.q_comp) {
            return 840;
        }

        if self.q_toks.is_empty() {
            return 1000;
        }
        let t_toks = split_tokens(&t_norm);

        let mut total: i32 = 0;
        let mut matched: usize = 0;
        for qt in &self.q_toks {
            let sc = token_score(qt, &t_toks, &t_norm);
            if sc > 0 {
                matched += 1;
                total += sc;
            }
        }

        let q_len = self.q_toks.len();
        if matched == q_len {
            let avg = (total as f64) / (q_len as f64);
            return ((avg * 7.5) as i32).max(100);
        }
        if q_len >= 3 && matched + 1 >= q_len && ((matched as f64) / (q_len as f64)) >= 0.75 {
            let avg = (total as f64) / (q_len as f64);
            return ((avg * 5.0) as i32).max(60);
        }

        let qc_chars: Vec<char> = self.q_comp.chars().collect();
        let tc_chars: Vec<char> = t_comp.chars().collect();
        if qc_chars.len() >= 3 && tc_chars.len() >= 3 {
            let budget = max_typos_for(qc_chars.len());
            if budget > 0 {
                if tc_chars.len() <= qc_chars.len() + budget {
                    let d = osa_distance(&qc_chars, &tc_chars, budget);
                    if d <= budget {
                        return (420 - (d as i32) * 90).max(80);
                    }
                } else {
                    let dp = osa_distance(&qc_chars, &tc_chars[..qc_chars.len()], budget);
                    if dp <= budget {
                        return (380 - (dp as i32) * 90).max(70);
                    }
                }
            }
        }

        0
    }
}

fn normalize(raw: &str) -> String {
    if raw.is_empty() {
        return String::new();
    }
    if raw.is_ascii() {
        return raw.to_ascii_lowercase();
    }
    let mut out = String::with_capacity(raw.len());
    for ch in raw.chars() {
        for lc in ch.to_lowercase() {
            out.push(fold_latin_diacritic(lc));
        }
    }
    out
}

fn fold_latin_diacritic(c: char) -> char {
    match c {
        'à' | 'á' | 'â' | 'ã' | 'ä' | 'å' | 'ā' | 'ă' | 'ą' => 'a',
        'ç' | 'ć' | 'ĉ' | 'ċ' | 'č' => 'c',
        'ď' | 'đ' => 'd',
        'è' | 'é' | 'ê' | 'ë' | 'ē' | 'ĕ' | 'ė' | 'ę' | 'ě' => 'e',
        'ĝ' | 'ğ' | 'ġ' | 'ģ' => 'g',
        'ĥ' | 'ħ' => 'h',
        'ì' | 'í' | 'î' | 'ï' | 'ĩ' | 'ī' | 'ĭ' | 'į' | 'ı' => 'i',
        'ĵ' => 'j',
        'ķ' => 'k',
        'ĺ' | 'ļ' | 'ľ' | 'ŀ' | 'ł' => 'l',
        'ñ' | 'ń' | 'ņ' | 'ň' => 'n',
        'ò' | 'ó' | 'ô' | 'õ' | 'ö' | 'ø' | 'ō' | 'ŏ' | 'ő' => 'o',
        'ŕ' | 'ŗ' | 'ř' => 'r',
        'ś' | 'ŝ' | 'ş' | 'š' => 's',
        'ţ' | 'ť' | 'ŧ' => 't',
        'ù' | 'ú' | 'û' | 'ü' | 'ũ' | 'ū' | 'ŭ' | 'ů' | 'ű' | 'ų' => 'u',
        'ŵ' => 'w',
        'ý' | 'ÿ' | 'ŷ' => 'y',
        'ź' | 'ż' | 'ž' => 'z',
        _ => c,
    }
}

fn is_separator(c: char) -> bool {
    c.is_whitespace()
        || matches!(
            c,
            '.' | '_' | '-' | '/' | '\\' | ':' | '+' | '(' | ')' | '[' | ']' | '{' | '}' | ',' | '|'
        )
}

fn compact_alnum(s: &str) -> String {
    s.chars().filter(|c| c.is_alphanumeric()).collect()
}

fn split_tokens(s: &str) -> Vec<String> {
    s.split(is_separator)
        .filter(|tok| !tok.is_empty())
        .map(|tok| tok.to_string())
        .collect()
}

fn max_typos_for(len: usize) -> usize {
    match len {
        0..=2 => 0,
        3..=4 => 1,
        5..=8 => 2,
        _ => (len / 3).min(3),
    }
}

/// Bounded Optimal String Alignment (Damerau-Levenshtein) distance with early row-min exit.
pub fn osa_distance(a: &[char], b: &[char], max_dist: usize) -> usize {
    let la = a.len();
    let lb = b.len();
    if la.abs_diff(lb) > max_dist {
        return max_dist + 1;
    }
    if a == b {
        return 0;
    }
    if la == 0 {
        return lb;
    }
    if lb == 0 {
        return la;
    }

    let mut prev2 = vec![0usize; lb + 1];
    let mut prev: Vec<usize> = (0..=lb).collect();
    let mut curr = vec![0usize; lb + 1];

    for i in 1..=la {
        curr[0] = i;
        let ai = a[i - 1];
        let mut row_min = i;
        for j in 1..=lb {
            let cost = usize::from(ai != b[j - 1]);
            let mut v = (prev[j] + 1).min(curr[j - 1] + 1).min(prev[j - 1] + cost);
            if i > 1 && j > 1 && ai == b[j - 2] && a[i - 2] == b[j - 1] {
                let tv = prev2[j - 2] + 1;
                if tv < v {
                    v = tv;
                }
            }
            curr[j] = v;
            if v < row_min {
                row_min = v;
            }
        }
        if row_min > max_dist {
            return max_dist + 1;
        }
        std::mem::swap(&mut prev2, &mut prev);
        std::mem::swap(&mut prev, &mut curr);
    }
    prev[lb]
}

fn bigram_dice(a: &[char], b: &[char]) -> f64 {
    if a.len() < 2 || b.len() < 2 {
        return 0.0;
    }
    let mut counts: HashMap<(char, char), usize> = HashMap::with_capacity(a.len());
    for pair in a.windows(2) {
        *counts.entry((pair[0], pair[1])).or_insert(0) += 1;
    }
    let mut inter = 0usize;
    for pair in b.windows(2) {
        if let Some(c) = counts.get_mut(&(pair[0], pair[1])) {
            if *c > 0 {
                inter += 1;
                *c -= 1;
            }
        }
    }
    (2.0 * inter as f64) / ((a.len() - 1 + b.len() - 1) as f64)
}

fn token_score(qt: &str, target_tokens: &[String], target_norm: &str) -> i32 {
    if qt.is_empty() {
        return 100;
    }
    let qt_chars: Vec<char> = qt.chars().collect();
    let mut best = 0i32;

    for tt in target_tokens {
        if tt == qt {
            return 100;
        }
        if tt.starts_with(qt) {
            best = best.max(92);
            continue;
        }
        if tt.contains(qt) {
            best = best.max(84);
            continue;
        }
        let tt_chars: Vec<char> = tt.chars().collect();
        if qt_chars.len() >= 3 && tt_chars.len() >= 3 {
            let budget = max_typos_for(qt_chars.len().max(tt_chars.len().min(qt_chars.len())));
            if budget > 0 {
                let d = osa_distance(&qt_chars, &tt_chars, budget);
                if d <= budget {
                    best = best.max((80 - (d as i32) * 14).max(45));
                    continue;
                }
                if tt_chars.len() > qt_chars.len() {
                    let pref_len = tt_chars.len().min(qt_chars.len() + budget);
                    let dp = osa_distance(&qt_chars, &tt_chars[..pref_len], budget);
                    if dp <= budget {
                        best = best.max((76 - (dp as i32) * 14).max(42));
                        continue;
                    }
                    let de = osa_distance(&qt_chars, &tt_chars[..qt_chars.len()], budget);
                    if de <= budget {
                        best = best.max((78 - (de as i32) * 14).max(44));
                        continue;
                    }
                }
                if qt_chars.len() >= 4 && tt_chars.len() >= 4 {
                    let dice = bigram_dice(&qt_chars, &tt_chars);
                    if dice >= 0.58 {
                        best = best.max((35.0 + dice * 35.0).floor() as i32);
                    }
                }
            }
        }
    }

    if best == 0 && target_norm.contains(qt) {
        return 80;
    }
    best
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn exact_and_prefix_outrank_fuzzy() {
        let q = PreparedQuery::new("jujutsu");
        let exact = q.score(&["Jujutsu"]);
        let prefix = q.score(&["Jujutsu Kaisen S02"]);
        let fuzzy = q.score(&["Jujtsu Kaisen S02"]);
        assert_eq!(exact, 1000);
        assert!(prefix > fuzzy);
        assert!(fuzzy > 0);
    }

    #[test]
    fn handles_typos_and_transpositions() {
        let q = PreparedQuery::new("jujtsu kasien");
        assert!(q.score(&["[Judas] Jujutsu Kaisen (Season 2) 1080p"]) > 0);
        let q2 = PreparedQuery::new("ubntu");
        assert!(q2.score(&["ubuntu-24.04-desktop-amd64.iso"]) > 0);
    }

    #[test]
    fn handles_separator_agnostic_and_diacritics() {
        let q = PreparedQuery::new("sevenhavens");
        assert!(q.score(&["Avatar.Seven.Havens.S01E13.1080p.mkv"]) >= 840);
        let q2 = PreparedQuery::new("pokemon");
        assert!(q2.score(&["Pokémon Horizons Episode 12"]) > 0);
    }

    #[test]
    fn rejects_unrelated_strings() {
        let q = PreparedQuery::new("interstellar");
        assert_eq!(q.score(&["ubuntu-24.04-desktop-amd64.iso", "Linux"]), 0);
    }
}
