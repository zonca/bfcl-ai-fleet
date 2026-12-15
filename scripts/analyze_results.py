#!/usr/bin/env python3
"""Analysis for the ai-fleet BFCL runs (github.com/zonca/bfcl-ai-fleet).

Computes a like-for-like "core overall" for our fleet AND for the official
leaderboard snapshot models, replicating the harness aggregation exactly
(bfcl_eval/eval_checker/eval_runner_helper.py at commit f7cf735):

  simple_ast      = unweighted mean(simple_python, simple_java, simple_javascript)
  non_live        = unweighted mean(simple_ast, multiple, parallel, parallel_multiple)
  live            = ENTRY-WEIGHTED mean over (live_simple, live_multiple,
                    live_parallel, live_parallel_multiple) with the dataset
                    entry counts (258, 1053, 16, 24)
  irrelevance     = unweighted mean(irrelevance, live_irrelevance)
  multi_turn      = unweighted mean(base, miss_func, miss_param, long_context)
  agentic (full)  = unweighted mean(web_search_summary, memory_summary)
  agentic (core)  = memory_summary = unweighted mean(memory_kv, memory_vector,
                    memory_rec_sum)
  overall         = 0.10*non_live + 0.10*live + 0.10*irrelevance
                    + 0.30*multi_turn + 0.40*agentic

The CORE overall uses agentic = memory only (we do not run web_search), applied
identically to our models and the official ones. The harness's own "Overall Acc"
for our runs would count the missing web_search as zero, so it must not be used.

The FULL overall (with web_search) is also recomputed for the official models
and compared against their published "Overall Acc" as a validation of the
replication.

Usage:
  analyze_results.py <harness_root> <snapshot_dir> <output_dir>

  harness_root  the berkeley-function-call-leaderboard checkout (score/, result/)
  snapshot_dir  results/official_snapshot_2026-04-12 (the 5 official CSVs)
  output_dir    where core_overall.md / core_overall.csv are written
"""

import csv
import json
import sys
from pathlib import Path

# Entry counts of the live categories in BFCL_v4 at commit f7cf735,
# needed to replicate the entry-weighted live aggregation for official models.
LIVE_COUNTS = {"live_simple": 258, "live_multiple": 1053,
               "live_parallel": 16, "live_parallel_multiple": 24}

FAMILY_WEIGHTS = {"non_live": 10, "live": 10, "irrelevance": 10,
                  "multi_turn": 30, "agentic": 40}

# Official-snapshot column -> category
CSV_COLUMNS = {
    "data_non_live.csv": {
        "Python Simple AST": "simple_python", "Java Simple AST": "simple_java",
        "JavaScript Simple AST": "simple_javascript", "Multiple AST": "multiple",
        "Parallel AST": "parallel", "Parallel Multiple AST": "parallel_multiple",
        "Irrelevance Detection": "irrelevance",
    },
    "data_live.csv": {
        "Python Simple AST": "live_simple", "Python Multiple AST": "live_multiple",
        "Python Parallel AST": "live_parallel",
        "Python Parallel Multiple AST": "live_parallel_multiple",
        "Irrelevance Detection": "live_irrelevance",
        "Relevance Detection": "live_relevance",
    },
    "data_multi_turn.csv": {
        "Base": "multi_turn_base", "Miss Func": "multi_turn_miss_func",
        "Miss Param": "multi_turn_miss_param",
        "Long Context": "multi_turn_long_context",
    },
    "data_agentic.csv": {
        "Memory KV": "memory_kv", "Memory Vector": "memory_vector",
        "Memory Recursive Summarization": "memory_rec_sum",
        "Web Search Base": "web_search_base",
        "Web Search No Snippet": "web_search_no_snippet",
    },
}

FLEET_MODELS = [
    "nrp-deepseek-v4-flash-FC", "nrp-glm-5-FC", "nrp-qwen3-FC",
    "nrp-qwen3-small-FC", "nrp-qwen4-35b-a3b-FC",
    "macmini-qwen4-35b-a3b-nvfp4-FC", "macmini-qwen4-35b-a3b-nvfp4-nothink-FC",
]

# Comparison models from the official snapshot, exact display names (FC entries).
OFFICIAL_SELECTION = [
    # standard candles
    "Claude-Opus-4-5-20251101 (FC)",
    "Claude-Sonnet-4-5-20250929 (FC)",
    "Claude-Haiku-4-5-20251001 (FC)",
    "Gemini-3-Pro-Preview (FC)",
    "Gemini-2.5-Flash (FC)",
    "Gemini-2.5-Flash-Lite (FC)",
    "GPT-5.2-2025-12-11 (FC)",
    "GPT-5-mini-2025-08-07 (FC)",
    "GPT-4.1-2025-04-14 (FC)",
    # same family, previous generation
    "GLM-4.6 (FC thinking)",
    "DeepSeek-V3.2-Exp (FC)",
    "Qwen3-235B-A22B-Instruct-2507 (FC)",
    "Qwen3-30B-A3B-Instruct-2507 (FC)",
]


def pct(value):
    return None if value in (None, "N/A", "") else float(str(value).strip().rstrip("%")) / 100


def mean(values):
    vals = [v for v in values if v is not None]
    return sum(vals) / len(vals) if vals else None


def weighted(pairs):
    """pairs: list of (accuracy, count).

    Within a completed family, None accuracies count as 0, as the harness
    does. If no accuracy is present at all (family not run yet), return
    None so partial runs show N/A instead of a fake 0%.
    """
    if all(a is None for a, _ in pairs):
        return None
    total = sum(c for _, c in pairs)
    return sum((a or 0.0) * c for a, c in pairs) / total


def aggregate(cats):
    """Replicate the official overall from a {category: accuracy} dict."""
    def cat(name):
        return cats.get(name)

    simple_ast = mean([cat("simple_python"), cat("simple_java"), cat("simple_javascript")])
    non_live = mean([simple_ast, cat("multiple"), cat("parallel"), cat("parallel_multiple")])
    live = weighted([(cat("live_simple"), LIVE_COUNTS["live_simple"]),
                     (cat("live_multiple"), LIVE_COUNTS["live_multiple"]),
                     (cat("live_parallel"), LIVE_COUNTS["live_parallel"]),
                     (cat("live_parallel_multiple"), LIVE_COUNTS["live_parallel_multiple"])])
    irrelevance = mean([cat("irrelevance"), cat("live_irrelevance")])
    multi_turn = mean([cat("multi_turn_base"), cat("multi_turn_miss_func"),
                       cat("multi_turn_miss_param"), cat("multi_turn_long_context")])
    memory = mean([cat("memory_kv"), cat("memory_vector"), cat("memory_rec_sum")])
    web_search = mean([cat("web_search_base"), cat("web_search_no_snippet")])
    agentic_full = mean([web_search, memory])
    agentic_core = memory

    def overall(agentic):
        parts = [non_live, live, irrelevance, multi_turn, agentic]
        if any(p is None for p in parts):
            return None
        w = FAMILY_WEIGHTS
        return (w["non_live"] * non_live + w["live"] * live
                + w["irrelevance"] * irrelevance + w["multi_turn"] * multi_turn
                + w["agentic"] * agentic) / sum(w.values())

    return {
        "non_live": non_live, "live": live, "irrelevance": irrelevance,
        "multi_turn": multi_turn, "memory": memory,
        "core_overall": overall(agentic_core), "full_overall": overall(agentic_full),
    }


def load_official(snapshot_dir):
    models = {}
    for filename, colmap in CSV_COLUMNS.items():
        with open(Path(snapshot_dir) / filename) as f:
            for row in csv.DictReader(f):
                name = row["Model"].strip()
                m = models.setdefault(name, {})
                for col, cat in colmap.items():
                    m[cat] = pct(row.get(col))
    published = {}
    with open(Path(snapshot_dir) / "data_overall.csv") as f:
        for row in csv.DictReader(f):
            published[row["Model"].strip()] = pct(row.get("Overall Acc"))
    for name in models:
        models[name]["published_overall"] = published.get(name)
    return models


def load_fleet(harness_root):
    out = {}
    for model in FLEET_MODELS:
        mdir = Path(harness_root) / "score" / model
        cats = {}
        if not mdir.is_dir():
            out[model] = cats
            continue
        for f in mdir.rglob("*_score.json"):
            category = f.name.removeprefix("BFCL_v4_").removesuffix("_score.json")
            if "prereq" in category:
                continue
            raw = f.read_text().strip()
            try:
                d = json.loads(raw)
            except json.JSONDecodeError:
                d = json.loads(raw.splitlines()[0])  # JSONL: first line is the summary
            cats[category] = d.get("accuracy")
        out[model] = cats
    return out


def load_latency(harness_root):
    stats = {}
    for model in FLEET_MODELS:
        rdir = Path(harness_root) / "result" / model
        lats = []
        if rdir.is_dir():
            for f in rdir.rglob("*_result.json"):
                for line in open(f):
                    if not line.strip():
                        continue
                    try:
                        e = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    stack = [e.get("latency")]
                    while stack:
                        v = stack.pop()
                        if isinstance(v, (int, float)):
                            lats.append(v)
                        elif isinstance(v, list):
                            stack.extend(v)
        if lats:
            lats.sort()
            n = len(lats)
            stats[model] = {
                "calls": n, "mean": sum(lats) / n,
                "p95": lats[min(n - 1, int(0.95 * n))],
            }
    return stats


def fmt(x):
    return "N/A" if x is None else f"{100 * x:.2f}%"


def main():
    harness_root, snapshot_dir, output_dir = (Path(p).expanduser() for p in sys.argv[1:4])
    output_dir.mkdir(parents=True, exist_ok=True)

    official = load_official(snapshot_dir)
    fleet = load_fleet(harness_root)
    latency = load_latency(harness_root)

    # --- validation: recompute the FULL overall for every official model
    deltas = []
    for name, cats in official.items():
        agg = aggregate(cats)
        pub = cats.get("published_overall")
        if agg["full_overall"] is not None and pub is not None:
            deltas.append((abs(agg["full_overall"] - pub), name, agg["full_overall"], pub))
    deltas.sort(reverse=True)

    # --- selection of comparison models (exact names from the snapshot)
    selected = {}
    for name in OFFICIAL_SELECTION:
        if name in official:
            selected[name] = name
        else:
            print(f"WARNING: no official model matches '{name}'")

    rows = []
    for model in FLEET_MODELS:
        agg = aggregate(fleet[model])
        rows.append(("fleet", model, agg, fleet[model], latency.get(model)))
    for sub, name in selected.items():
        agg = aggregate(official[name])
        rows.append(("official", name, agg, official[name], None))

    lines = ["# BFCL ai-fleet analysis — core overall (no web_search)", ""]
    lines.append("Core overall = 10% non-live + 10% live + 10% irrelevance + "
                 "30% multi-turn + 40% memory, replicating the official "
                 "aggregation with the agentic family reduced to memory "
                 "(we do not run web_search).")
    lines.append("")
    lines.append("## Fleet")
    lines.append("| Run | Core overall | Non-live | Live | Irrelevance | Multi-turn | Memory | API calls | Latency mean |")
    lines.append("|---|---|---|---|---|---|---|---|---|")
    for kind, name, agg, cats, lat in rows:
        if kind != "fleet":
            continue
        lat_s = f"{lat['mean']:.1f}s" if lat else "-"
        calls = str(lat["calls"]) if lat else "-"
        lines.append(f"| `{name}` | {fmt(agg['core_overall'])} | {fmt(agg['non_live'])} | "
                     f"{fmt(agg['live'])} | {fmt(agg['irrelevance'])} | {fmt(agg['multi_turn'])} | "
                     f"{fmt(agg['memory'])} | {calls} | {lat_s} |")
    lines += ["", "## Official snapshot (2026-04-12) — same-family and standard candles"]
    lines.append("| Model | Core overall | Published overall | Recomputed full overall | Multi-turn | Memory |")
    lines.append("|---|---|---|---|---|---|")
    for kind, name, agg, cats, lat in rows:
        if kind != "official":
            continue
        lines.append(f"| {name} | {fmt(agg['core_overall'])} | {fmt(cats.get('published_overall'))} | "
                     f"{fmt(agg['full_overall'])} | {fmt(agg['multi_turn'])} | {fmt(agg['memory'])} |")
    lines += ["", "## Replication validation (full overall vs published, all 108 snapshot models)",
              f"- models checked: {len(deltas)}",
              f"- max deviation: {deltas[0][0] * 100:.3f} pct-points ({deltas[0][1]})" if deltas else "- no data",
              f"- median deviation: {sorted(d[0] for d in deltas)[len(deltas) // 2] * 100:.3f} pct-points" if deltas else ""]
    lines += ["", "## Missing categories for fleet models (run still in progress)",
              ""]
    required = set(LIVE_COUNTS) | {"simple_python", "simple_java", "simple_javascript",
                                   "multiple", "parallel", "parallel_multiple", "irrelevance",
                                   "live_irrelevance", "live_relevance",
                                   "multi_turn_base", "multi_turn_miss_func",
                                   "multi_turn_miss_param", "multi_turn_long_context",
                                   "memory_kv", "memory_vector", "memory_rec_sum"}
    for model in FLEET_MODELS:
        missing = sorted(required - set(fleet[model]))
        if missing:
            lines.append(f"- `{model}`: {', '.join(missing)}")

    md = "\n".join(lines) + "\n"
    (output_dir / "core_overall.md").write_text(md)
    print(md)

    with open(output_dir / "core_overall.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["kind", "model", "core_overall", "non_live", "live", "irrelevance",
                    "multi_turn", "memory", "full_overall", "published_overall",
                    "api_calls", "latency_mean_s", "latency_p95_s"])
        for kind, name, agg, cats, lat in rows:
            w.writerow([kind, name,
                        *(fmt(agg[k]) for k in ["core_overall", "non_live", "live",
                                                "irrelevance", "multi_turn", "memory",
                                                "full_overall"]),
                        fmt(cats.get("published_overall")),
                        lat["calls"] if lat else "",
                        f"{lat['mean']:.2f}" if lat else "",
                        f"{lat['p95']:.2f}" if lat else ""])


if __name__ == "__main__":
    main()
