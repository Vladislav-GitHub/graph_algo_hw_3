from __future__ import annotations

import argparse
import csv
import json
import multiprocessing as mp
import time
from pathlib import Path
from push_relabel import max_flow


ROOT = Path(__file__).resolve().parent
DEFAULT_TESTS = ROOT / "tests"

CONFIGS = {
    "FIFO": dict(),
    "FIFO+GR": dict(global_relabel=True),
    "FIFO+Gap": dict(gap_relabel=True),
    "HL": dict(highest_label=True),
    "HL+GR": dict(highest_label=True, global_relabel=True),
    "HL+GR+Gap": dict(highest_label=True, global_relabel=True, gap_relabel=True),
}


def read_graph(path: Path):
    with path.open("r", encoding="utf-8") as f:
        n, m, s, t = map(int, f.readline().split())
        edges = [tuple(map(int, f.readline().split())) for _ in range(m)]
    return n, edges, s, t


def _worker(path_str: str, expected: int, config: dict, conn):
    try:
        path = Path(path_str)
        n, edges, s, t = read_graph(path)
        started = time.perf_counter()
        result = max_flow(n, edges, s, t, **config)
        wall_ms = (time.perf_counter() - started) * 1000.0
        conn.send({
            "file": path.name, "n": n, "m": len(edges),
            "flow": result.flow, "expected": expected, "ok": result.flow == expected,
            "pushes": result.pushes, "relabels": result.relabels,
            "global_relabels": result.global_relabels, "gaps": result.gaps,
            "time_ms": result.elapsed_ms, "wall_ms": wall_ms,
        })
    except BaseException as exc:
        conn.send({"error": repr(exc)})
    finally:
        conn.close()


def run_one(path: Path, expected: int, config: dict, timeout: float):
    ctx = mp.get_context("spawn")
    parent, child = ctx.Pipe(duplex=False)
    process = ctx.Process(target=_worker, args=(str(path), expected, config, child))
    process.start()
    child.close()
    
    if parent.poll(timeout if timeout > 0 else None):
        result = parent.recv()
        process.join()
        parent.close()
        
        if "error" in result:
            raise RuntimeError(result["error"])
        
        return result
    
    process.terminate()
    process.join()
    parent.close()
    
    return {"file": path.name, "expected": expected, "ok": False,
            "status": f"timeout>{timeout:g}s"}


def save_rows(path: Path, rows: list[dict]):
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = list(dict.fromkeys(k for row in rows for k in row))
    
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tests", type=Path, default=DEFAULT_TESTS)
    ap.add_argument("--out", type=Path, default=ROOT / "results.csv")
    ap.add_argument("--timeout", type=float, default=60.0,
                    help="Per graph/config timeout in seconds; 0 disables timeout.")
    ap.add_argument("--configs", nargs="*", choices=CONFIGS, default=list(CONFIGS))
    ap.add_argument("--families", nargs="*", help="Optional family-name filter.")
    args = ap.parse_args()

    answers = json.loads((args.tests / "answers.json").read_text(encoding="utf-8"))
    rows = []
    
    for answer in answers:
        if args.families and answer["family"] not in args.families:
            continue
        path = args.tests / answer["path"]
        
        for name in args.configs:
            print(f"[{answer['family']}/{path.name}] {name} ...", flush=True)
            
            try:
                row = run_one(path, answer["max_flow"], CONFIGS[name], args.timeout)
            except Exception as exc:
                row = {"file": path.name, "ok": False, "status": f"error: {exc}"}
                
            row.update(family=answer["family"], config=name)
            rows.append(row)
            save_rows(args.out, rows)
            
            if "time_ms" in row:
                print(f"  flow={row['flow']} expected={row['expected']} "
                      f"time={row['time_ms']:.2f} ms pushes={row['pushes']} "
                      f"relabels={row['relabels']} ok={row['ok']}", flush=True)
            else:
                print(f"  {row.get('status', 'no result')}", flush=True)
    print(f"Saved {len(rows)} rows to {args.out}")
    
    
if __name__ == "__main__":
    main()
    