"""Seconds per case and per step, from the write times of the step files in runs/<folder>/<id>/.

Older runs logged no timings, so durations are derived from file mtimes:
  direct:   struct.json is written first (start); router, pillar, jury start in parallel after it;
            referee starts when router and pillar are done; writer when referee (or router) and jury are done.
  baseline: one call per case, cases run one after another -> duration = mtime(case) - mtime(previous case);
            the first case of a run has no start mark and is skipped.
Cached steps (e.g. pillar reused from cache/) count as ~0 s; their rows say how many cases actually ran them.

Usage (from code/): python scripts/latency.py direct direct_sonnet_ref --baseline baseline baseline_sonnet
"""
import argparse
import json
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
IDS = [c["id"] for c in json.loads((CODE.parent / "task/cases/index.json").read_text())]


def mt(folder: str, cid: str, step: str) -> float | None:
    p = CODE / "runs" / folder / cid / f"{step}.json"
    return p.stat().st_mtime if p.exists() else None


def direct(folder: str) -> dict[str, list[float]]:
    out: dict[str, list[float]] = {}
    for cid in IDS:
        t = {s: mt(folder, cid, s) for s in ("struct", "router", "pillar", "jury", "referee", "writer")}
        if not (t["struct"] and t["writer"]):
            continue
        s0 = t["struct"]
        d = {"router": t["router"] - s0}
        if t["pillar"] and t["pillar"] > s0:
            d["pillar"] = t["pillar"] - s0
        if t["jury"] and t["jury"] > s0:
            d["jury"] = t["jury"] - s0
        before_writer = [t["router"]]
        if t["referee"] and t["referee"] > s0:
            d["referee"] = t["referee"] - max(t["router"], t["pillar"] or s0)
            before_writer.append(t["referee"])
        if t["jury"] and t["jury"] > s0:
            before_writer.append(t["jury"])
        d["writer"] = t["writer"] - max(before_writer)
        d["total"] = t["writer"] - s0
        for k, v in d.items():
            out.setdefault(k, []).append(max(v, 0.0))
    return out


def baseline(folder: str) -> dict[str, list[float]]:
    times = [(mt(folder, cid, "baseline"), cid) for cid in IDS]
    times = sorted(x for x in times if x[0])
    gaps = [b[0] - a[0] for a, b in zip(times, times[1:])]
    return {"baseline": gaps, "total": gaps}


def fmt(v: list[float]) -> str:
    return f"{sum(v) / len(v):.0f} / {max(v):.0f}" if v else "-"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("direct", nargs="*")
    ap.add_argument("--baseline", nargs="*", default=[])
    a = ap.parse_args()
    runs = [(f, direct(f)) for f in a.direct] + [(f, baseline(f)) for f in a.baseline]
    steps = ["router", "pillar", "jury", "referee", "writer", "baseline", "total"]
    print("| run | " + " | ".join(steps) + " |")
    print("|---|" + "---|" * len(steps))
    for f, r in runs:
        cells = [f"{fmt(r.get(s, []))} (n={len(r.get(s, []))})" if r.get(s) else "-" for s in steps]
        print(f"| {f} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    main()
