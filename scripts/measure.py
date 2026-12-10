"""Measure the sketch against exact answers on a prefix of the bundled web-NotreDame stream.

Every edge is streamed 1-3 times (seeded), so each has a known true weight. For every distinct edge it compares the
sketch's edge_query with the truth and reports: edges the sketch can't find (dropped), the weight error on the ones it
finds, and memory for the sketch vs a plain dict of exact weights (tracemalloc, Python allocations only).

Usage: python scripts/measure.py --edges 20000 --width 50 --depth 2
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import time
import tracemalloc
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "server"))
from adaptive_hash_sketch import AdaptiveHashSketch  # noqa: E402


def read_edges(n: int) -> list[tuple[str, str]]:
    out = []
    with (ROOT / "dataset" / "web-NotreDame.txt").open(encoding="utf-8") as f:
        for line in f:
            if line.startswith("#"):
                continue
            s, d = line.split()
            out.append((s, d))
            if len(out) == n:
                break
    return out


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--edges", type=int, default=20000)
    p.add_argument("--width", type=int, default=50)
    p.add_argument("--depth", type=int, default=2)
    p.add_argument("--conflict-limit", type=int, default=3)
    p.add_argument("--seed", type=int, default=7)
    p.add_argument("--json", default=None, help="also write the result here")
    a = p.parse_args()

    rng = random.Random(a.seed)
    edges = read_edges(a.edges)
    stream = [e for e in edges for _ in range(rng.randint(1, 3))]
    rng.shuffle(stream)
    truth = Counter(stream)

    tracemalloc.start()
    t0 = time.perf_counter()
    sk = AdaptiveHashSketch(a.width, a.depth, pattern_length=8, conflict_limit=a.conflict_limit)
    for i in range(0, len(stream), 1000):  # the server feeds batches of 1000
        sk.update([{"source": s, "dest": d, "weight": 1.0} for s, d in stream[i:i + 1000]])
    ingest_s = time.perf_counter() - t0
    sketch_bytes = tracemalloc.get_traced_memory()[0]
    tracemalloc.stop()

    tracemalloc.start()
    exact = dict(truth)
    dict_bytes = tracemalloc.get_traced_memory()[0]
    tracemalloc.stop()
    del exact

    found, dropped, exact_hits, abs_err = 0, 0, 0, []
    for (s, d), w in truth.items():
        q = sk.edge_query(s, d)
        if q == 0.0:
            dropped += 1
            continue
        found += 1
        exact_hits += abs(q - w) < 1e-6
        abs_err.append(abs(q - w) / w)
    stats = sk.get_stats()
    result = {
        "edges_distinct": len(truth), "updates": len(stream), "width": a.width, "depth": a.depth,
        "conflict_limit": a.conflict_limit, "hash_functions_end": stats["hash_functions"],
        "dropped": dropped, "dropped_pct": round(100 * dropped / len(truth), 2),
        "weight_exact_pct": round(100 * exact_hits / max(found, 1), 2),
        "weight_mean_rel_err_pct": round(100 * sum(abs_err) / max(len(abs_err), 1), 2),
        "sketch_mb": round(sketch_bytes / 2**20, 1), "exact_dict_mb": round(dict_bytes / 2**20, 2),
        "ingest_s": round(ingest_s, 1), "updates_per_s": round(len(stream) / ingest_s),
    }
    print(json.dumps(result, indent=2))
    if a.json:
        Path(a.json).write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
