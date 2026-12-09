#![forbid(unsafe_code)]

use std::env;
use std::io::{self, BufRead, Write};

use context_cascade_core::{analyze_text, decode_hex};

fn format_metrics(raw: &str) -> String {
    let m = analyze_text(raw);
    format!(
        "{}\t{}\t{}\t{}\t{}\t{}\t{}",
        m.fnv64_hex,
        m.estimated_tokens,
        m.code_block_tokens,
        m.heading_count,
        m.link_count,
        m.volatile_head_hits,
        m.norm_shingle_hash
    )
}

fn run_worker() {
    let stdin = io::stdin();
    let stdout = io::stdout();
    let mut out = io::BufWriter::new(stdout.lock());
    for line_res in stdin.lock().lines() {
        let Ok(line) = line_res else {
            break;
        };
        let trimmed = line.trim();
        if trimmed == "__QUIT__" {
            break;
        }
        let formatted = match decode_hex(trimmed) {
            Some(bytes) => {
                let text = String::from_utf8_lossy(&bytes);
                format_metrics(&text)
            }
            None => "ERR\tinvalid_hex".to_string(),
        };
        if writeln!(out, "{formatted}").is_err() || out.flush().is_err() {
            break;
        }
    }
}

fn main() {
    let args: Vec<String> = env::args().collect();
    if args.iter().any(|a| a == "--worker") {
        run_worker();
    } else {
        let m = analyze_text("context-cascade-worker");
        println!("{}", m.fnv64_hex);
    }
}
