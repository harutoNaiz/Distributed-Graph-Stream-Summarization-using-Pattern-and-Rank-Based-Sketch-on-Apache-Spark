"""The sketch against exact answers: nothing inserted is lost, and every weight comes back exactly."""
import random
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "server"))
from adaptive_hash_sketch import AdaptiveHashSketch  # noqa: E402


def stream(n_edges, seed=1, nodes=400):
    rng = random.Random(seed)
    edges = list({(str(rng.randrange(nodes)), str(rng.randrange(nodes))) for _ in range(n_edges * 2)})[:n_edges]
    out = [e for e in edges for _ in range(rng.randint(1, 3))]
    rng.shuffle(out)
    return out


def feed(sk, edges):
    sk.update([{"source": s, "dest": d, "weight": 1.0} for s, d in edges])


def test_every_inserted_edge_comes_back_with_its_exact_weight():
    edges = stream(3000)
    sk = AdaptiveHashSketch(width=20, depth=2, pattern_length=8)  # small on purpose: cells fill up
    feed(sk, edges)
    truth = Counter(edges)
    assert all(sk.edge_query(s, d) == w for (s, d), w in truth.items())
    assert sk.get_stats()["total_edges"] == len(truth)
    assert sk.get_stats()["total_weight"] == sum(truth.values())


def test_weights_survive_expansion():
    sk = AdaptiveHashSketch(width=4, depth=1, pattern_length=8, conflict_limit=1)  # 16 cells: forces expansion
    edges = stream(200, seed=3, nodes=50)
    feed(sk, edges)
    assert sk.current_hash_count > 1
    assert all(sk.edge_query(s, d) == w for (s, d), w in Counter(edges).items())


def test_unknown_edges_and_reachability():
    sk = AdaptiveHashSketch(width=10, depth=2, pattern_length=8)
    feed(sk, [("1", "2"), ("1", "2"), ("2", "3")])
    assert sk.edge_query("1", "2") == 2.0 and sk.edge_query("2", "1") == 0.0
    assert sk.reachability_query("2", "3") and not sk.reachability_query("3", "2")
    assert sk.edge_query(1, 2) == 2.0  # ints are queried as strings, as the server passes them
