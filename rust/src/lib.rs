#![forbid(unsafe_code)]

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct TextMetrics {
    pub fnv64_hex: String,
    pub estimated_tokens: usize,
    pub code_block_tokens: usize,
    pub heading_count: usize,
    pub link_count: usize,
    pub volatile_head_hits: usize,
    pub norm_shingle_hash: String,
}

pub fn fnv1a_64_hex(data: &[u8]) -> String {
    let mut hash: u64 = 0xcbf29ce484222325;
    for &b in data {
        hash ^= u64::from(b);
        hash = hash.wrapping_mul(0x100000001b3);
    }
    format!("{hash:016x}")
}

fn estimate_tokens_formula(raw: &str) -> usize {
    if raw.is_empty() {
        return 0;
    }
    let utf8_bytes = raw.len();
    let mut punct_count = 0usize;
    let mut newline_count = 0usize;
    for ch in raw.chars() {
        if ch == '\n' {
            newline_count += 1;
        } else if ch.is_ascii_punctuation() {
            punct_count += 1;
        }
    }
    (utf8_bytes + 3) / 4 + punct_count / 2 + newline_count / 2
}

fn has_volatile_marker(line_lower: &str) -> bool {
    let markers = ["generated_at", "timestamp", "session_id", "uuid", "last_updated"];
    if markers.iter().any(|m| line_lower.contains(m)) {
        return true;
    }
    // Match ISO date prefix YYYY-MM-DD (e.g., 2026-12-09)
    let bytes = line_lower.as_bytes();
    if bytes.len() >= 10 {
        for i in 0..=bytes.len() - 10 {
            if bytes[i].is_ascii_digit()
                && bytes[i + 1].is_ascii_digit()
                && bytes[i + 2].is_ascii_digit()
                && bytes[i + 3].is_ascii_digit()
                && bytes[i + 4] == b'-'
                && bytes[i + 5].is_ascii_digit()
                && bytes[i + 6].is_ascii_digit()
                && bytes[i + 7] == b'-'
                && bytes[i + 8].is_ascii_digit()
                && bytes[i + 9].is_ascii_digit()
            {
                return true;
            }
        }
    }
    false
}

pub fn analyze_text(raw: &str) -> TextMetrics {
    let estimated_tokens = estimate_tokens_formula(raw);
    let lines: Vec<&str> = raw.lines().collect();
    let total_lines = lines.len();
    let head_cutoff = if total_lines == 0 {
        0
    } else {
        (total_lines + 3) / 4
    };

    let mut heading_count = 0usize;
    let mut link_count = 0usize;
    let mut volatile_head_hits = 0usize;
    let mut in_fence = false;
    let mut code_buf = String::new();

    for (idx, line) in lines.iter().enumerate() {
        let t = line.trim_start();
        if t.starts_with("```") {
            in_fence = !in_fence;
            continue;
        }
        if in_fence {
            code_buf.push_str(line);
            code_buf.push('\n');
        } else if t.starts_with("# ") || t.starts_with("## ") || t.starts_with("### ") {
            heading_count += 1;
        }
        link_count += line.match_indices("](").count();
        if idx < head_cutoff && has_volatile_marker(&line.to_ascii_lowercase()) {
            volatile_head_hits += 1;
        }
    }

    let code_block_tokens = estimate_tokens_formula(&code_buf);
    let mut norm_tokens: Vec<String> = Vec::new();
    let mut cur = String::new();
    for ch in raw.chars() {
        if ch.is_alphanumeric() {
            for lc in ch.to_lowercase() {
                cur.push(lc);
            }
        } else if !cur.is_empty() {
            norm_tokens.push(std::mem::take(&mut cur));
        }
    }
    if !cur.is_empty() {
        norm_tokens.push(cur);
    }
    let norm_joined = norm_tokens.join(" ");

    TextMetrics {
        fnv64_hex: fnv1a_64_hex(raw.as_bytes()),
        estimated_tokens,
        code_block_tokens,
        heading_count,
        link_count,
        volatile_head_hits,
        norm_shingle_hash: fnv1a_64_hex(norm_joined.as_bytes()),
    }
}

pub fn decode_hex(hex_str: &str) -> Option<Vec<u8>> {
    let s = hex_str.trim();
    if s.len() % 2 != 0 {
        return None;
    }
    let mut out = Vec::with_capacity(s.len() / 2);
    let bytes = s.as_bytes();
    let mut i = 0usize;
    while i < bytes.len() {
        let hi = (bytes[i] as char).to_digit(16)?;
        let lo = (bytes[i + 1] as char).to_digit(16)?;
        out.push(((hi << 4) | lo) as u8);
        i += 2;
    }
    Some(out)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn analyzes_headings_links_and_volatile_head() {
        let doc = "generated_at: 2026-12-09\n# Root\n[L1](ccm/README.md)\n```py\nx = 1\n```\n";
        let m = analyze_text(doc);
        assert_eq!(m.heading_count, 1);
        assert_eq!(m.link_count, 1);
        assert_eq!(m.volatile_head_hits, 1);
        assert!(m.code_block_tokens > 0);
        assert!(m.estimated_tokens >= m.code_block_tokens);
    }

    #[test]
    fn empty_text_returns_zero_tokens() {
        let m = analyze_text("");
        assert_eq!(m.estimated_tokens, 0);
        assert_eq!(m.volatile_head_hits, 0);
    }
}
