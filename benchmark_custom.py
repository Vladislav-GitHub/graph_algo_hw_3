from __future__ import annotations

import argparse
import csv
import time
from pathlib import Path
from generate_custom import generate
from push_relabel import max_flow
from benchmark import CONFIGS


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sizes", nargs="+", type=int, default=[256, 512, 1024, 2048, 4096])
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--out", type=Path, default=Path("custom_results.csv"))
    ap.add_argument("--configs", nargs="*", choices=CONFIGS, default=list(CONFIGS))
    args = ap.parse_args()
    rows = []
    
    for n in args.sizes:
        graph_n, edges, s, t = generate(n, args.seed)
        
        for name in args.configs:
            started = time.perf_counter()
            result = max_flow(graph_n, edges, s, t, **CONFIGS[name])
            wall_ms = (time.perf_counter() - started) * 1000
            row = {"family": "custom_dead_end", "n": graph_n, "m": len(edges),
                   "config": name, "flow": result.flow, "expected": 1_000_000,
                   "ok": result.flow == 1_000_000, "pushes": result.pushes,
                   "relabels": result.relabels, "global_relabels": result.global_relabels,
                   "gaps": result.gaps, "time_ms": result.elapsed_ms, "wall_ms": wall_ms}
            rows.append(row)
            args.out.parent.mkdir(parents=True, exist_ok=True)
            
            with args.out.open("w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
                
            print(f"n={n} {name}: {result.elapsed_ms:.2f} ms, "
                  f"push={result.pushes}, relabel={result.relabels}, "
                  f"flow={result.flow}", flush=True)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    
    with args.out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Saved {len(rows)} rows to {args.out}")
    
if __name__ == "__main__":
    main()
    