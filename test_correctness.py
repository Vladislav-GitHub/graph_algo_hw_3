import random
from push_relabel import max_flow


def min_cut(n, edges, s, t):
    middle = [v for v in range(n) if v != s and v != t]
    best = None
    
    for mask in range(1 << len(middle)):
        source_side = {s}
        
        for i, v in enumerate(middle):
            if mask & (1 << i):
                source_side.add(v)
        capacity = sum(c for u, v, c in edges if u in source_side and v not in source_side)
        best = capacity if best is None else min(best, capacity)
    
    return best or 0


def main():
    configs = [
        {},
        {"global_relabel": True},
        {"gap_relabel": True},
        {"highest_label": True},
        {"highest_label": True, "global_relabel": True, "gap_relabel": True},
    ]
    
    for n in range(2, 9):
        for seed in range(100):
            rng = random.Random(seed + n * 1000)
            edges = []
            
            for u in range(n):
                for v in range(n):
                    if u != v and rng.random() < 0.2:
                        edges.append((u, v, rng.randint(1, 20)))
            expected = min_cut(n, edges, 0, n - 1)
            
            for config in configs:
                actual = max_flow(n, edges, 0, n - 1, **config).flow
                assert actual == expected, (n, seed, config, actual, expected)
    print("All randomized min-cut checks passed.")
    
    
if __name__ == "__main__":
    main()
    