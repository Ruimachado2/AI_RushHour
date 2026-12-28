"""Benchmark iterations in the simulator.

python -m rushhour.bench v0 v3 --seeds 1 2 3
python -m rushhour.bench v2 --levels 8 9 10
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from rushhour.registry import VERSIONS
from rushhour.sim import SimulatedSocket


def run(name, seed=1, compute_scale=1.0, levels=None, max_ticks=None, crazy=True):
    socket = SimulatedSocket(seed, compute_scale, levels, max_ticks, crazy)
    VERSIONS[name].play(socket)
    return socket.result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("versions", nargs="*", default=list(VERSIONS), help="default: all")
    parser.add_argument("--seeds", type=int, nargs="+", default=[1])
    parser.add_argument("--levels", type=int, nargs="+", help="only these level numbers")
    parser.add_argument(
        "--logical", action="store_true", help="ignore thinking time (deterministic)"
    )
    parser.add_argument("--no-crazy", action="store_true", help="disable random moves")
    parser.add_argument("--max-ticks", type=int, default=200_000)
    parser.add_argument("--json", type=Path, help="also write the raw results here")
    args = parser.parse_args(argv)

    unknown = set(args.versions) - set(VERSIONS)
    if unknown:
        sys.exit(f"Unknown version(s) {sorted(unknown)}; choose from {list(VERSIONS)}")

    records = []
    print(
        f"{'version':<12}{'seed':>5}{'levels':>8}{'ticks':>8}{'time':>8}{'compute':>9}{'score':>10}"
    )
    for name in args.versions:
        for seed in args.seeds:
            r = run(
                name,
                seed,
                0.0 if args.logical else 1.0,
                args.levels,
                args.max_ticks,
                not args.no_crazy,
            )
            minutes, seconds = divmod(r.game_seconds, 60)
            print(
                f"{name:<12}{seed:>5}{r.levels_completed:>5}/{r.levels_total:<2}{r.ticks:>8}"
                f"{int(minutes):>5}:{int(seconds):02}{r.compute_seconds:>8.1f}s{r.score:>10}",
                flush=True,
            )
            records.append(
                {
                    "version": name,
                    "seed": seed,
                    "finished": r.finished,
                    "levels_completed": r.levels_completed,
                    "ticks": r.ticks,
                    "compute_seconds": round(r.compute_seconds, 2),
                    "late_ticks": r.late_ticks,
                    "score": r.score,
                    "level_ticks": r.level_ticks,
                }
            )
            if args.json:
                args.json.parent.mkdir(parents=True, exist_ok=True)
                args.json.write_text(json.dumps(records, indent=1) + "\n")


if __name__ == "__main__":
    main()
