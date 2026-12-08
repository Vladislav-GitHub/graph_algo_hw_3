from __future__ import annotations

import argparse
import random
from pathlib import Path


def generate(n: int, seed: int = 7):
    if n < 8:
        raise ValueError("n must be at least 8")
    
    rng = random.Random(seed)
    s, t = 0, n - 1
    edges = []
    path_len = max(3, n // 16)
    path_nodes = list(range(1, path_len + 1))
    edges.append((s, path_nodes[0], 10**6))
    
    for u, v in zip(path_nodes, path_nodes[1:]):
        edges.append((u, v, 10**6))
        
    edges.append((path_nodes[-1], t, 10**6))
    dead_start = path_len + 1
    dead_nodes = list(range(dead_start, n - 1))
    
    for v in dead_nodes:
        edges.append((s, v, rng.randint(1, 1000)))
    
    for i, u in enumerate(dead_nodes):
        candidates = dead_nodes[i + 1:]
        rng.shuffle(candidates)
        
        for v in candidates[:min(3, len(candidates))]:
            edges.append((u, v, rng.randint(1, 100)))
        
    k = len(dead_nodes)
    used = set((u, v) for u, v, _ in edges)
    
    for i in range(k):
        a, b = dead_nodes[i], dead_nodes[(i + 1) % k]
        
        for u, v in ((a, b), (b, a)):
            if (u, v) not in used:
                edges.append((u, v, rng.randint(500, 1000)))
                used.add((u, v))    
        
    return n, edges, s, t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-n", type=int, default=2048)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--out", type=Path, default=Path("custom_graph.txt"))
    args = ap.parse_args()
    n, edges, s, t = generate(args.n, args.seed)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    
    with args.out.open("w", encoding="utf-8") as f:
        f.write(f"{n} {len(edges)} {s} {t}\n")
        
        for u, v, c in edges:
            f.write(f"{u} {v} {c}\n")
    print(f"Wrote {len(edges)} edges to {args.out}; expected max flow = 1000000")


if __name__ == "__main__":
    main()
    