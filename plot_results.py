from __future__ import annotations

import argparse
import csv
import matplotlib.pyplot as plt
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv_file", type=Path)
    ap.add_argument("--out", type=Path, default=Path("plots"))
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    
    with args.csv_file.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))

    metrics = [("time_ms", "Time, ms"), ("pushes", "Push operations"),
               ("relabels", "Relabel operations")]
    families = sorted({r["family"] for r in rows})
    configs = list(dict.fromkeys(r["config"] for r in rows))
    
    for family in families:
        subset = [r for r in rows if r["family"] == family and r["ok"] == "True"]
        
        for metric, ylabel in metrics:
            fig, ax = plt.subplots(figsize=(8, 5))
            
            for config in configs:
                points = sorted((int(r["n"]), float(r[metric]))
                                 for r in subset if r["config"] == config)
                if points:
                    ax.plot([p[0] for p in points], [p[1] for p in points],
                            marker="o", label=config)
            ax.set_xlabel("Number of vertices |V|")
            ax.set_ylabel(ylabel)
            ax.set_title(f"{family}: {ylabel.lower()} vs |V|")
            ax.grid(True, alpha=0.3)
            
            ax.set_yscale("symlog", linthresh=1)
            ax.legend()
            fig.tight_layout()
            fig.savefig(args.out / f"{family}_{metric}.png", dpi=160)
            
            plt.close(fig)


if __name__ == "__main__":
    main()
