"""Produce diagnostic maps for the existing analysis and global cycle search."""

import argparse
import html
import json
from pathlib import Path
from time import perf_counter

from .cycles import cycle_regions
from .experiment import prepare
from .report import tab
from .segmentation import attacks, compare, slice_events


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--score", type=Path, required=True)
    parser.add_argument("--previous", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    start = perf_counter()
    score = prepare(args.score)
    total = sum(h["length_ticks"] for h in score["headers"])
    old = json.loads(args.previous.read_text())
    rows, results, examples = [], [], []
    for track in score["tracks"]:
        ev = attacks(track, score["headers"])
        regions, candidates = cycle_regions(ev)
        details = []
        for c in candidates:
            a, b, d = c["start"], c["end"], c["other_start"]
            comparison = compare(slice_events(ev, a, b), slice_events(ev, d, d + b - a))
            details.append({**c, "comparison": comparison})
        results.append(
            {
                "track_id": track["id"],
                "name": track["name"],
                "regions": regions,
                "candidates": details,
            }
        )

        def rect(a, b, label, detail):
            def esc(x):
                return html.escape(str(x), quote=True)

            return (
                f'<button style="left:{100 * a / total:.4f}%;width:{100 * (b - a) / total:.4f}%" '
                f'title="{esc(label)}" data-detail="{esc(detail)}">{esc(label)}</button>'
            )

        oldbars = [
            rect(o["start"], o["end"], o["family_id"], o)
            for o in old["occurrences"]
            if o["track_id"] == track["id"]
        ]
        newbars = [rect(a, b, "Cycle", f"{a}–{b}") for a, b in regions]
        rows.append(
            f"<h3>{html.escape(track['name'])}</h3><p>A · previous</p>"
            f"<div class='lane'>{''.join(oldbars)}</div><p>B · global repeats</p>"
            f"<div class='lane'>{''.join(newbars)}</div>"
        )
        for c in details[:3]:
            a, b, d = c["start"], c["end"], c["other_start"]
            examples.append(
                {
                    "track": track["name"],
                    "candidate": c,
                    "first_tab": tab(slice_events(ev, a, b), track["tuning"]),
                    "second_tab": tab(slice_events(ev, d, d + b - a), track["tuning"]),
                }
            )
    (args.output / "cycles.json").write_text(json.dumps(results, ensure_ascii=False))
    (args.output / "examples.json").write_text(json.dumps(examples, ensure_ascii=False, indent=2))
    stats = {
        "A": {
            "sections": len(old["sections"]),
            "occurrences": len(old["occurrences"]),
            "families": len(old["families"]),
            "regions": len(old["arrangement_regions"]),
        },
        "B": {
            "repeat_pairs": sum(len(r["candidates"]) for r in results),
            "selected_intervals": sum(len(r["regions"]) for r in results),
            "seconds": round(perf_counter() - start, 3),
            "tokens": 0,
        },
        "C": {"status": "unavailable without Astra configuration", "model_calls": 0},
    }
    (args.output / "comparison.json").write_text(json.dumps(stats, indent=2))
    page = (
        """<!doctype html><meta charset="utf-8"><title>Gimme Shelter analysis</title>
<style>body{font:16px system-ui;margin:2rem}.lane{position:relative;height:34px;background:#eee}
button{position:absolute;height:100%;overflow:hidden;border:1px solid white;background:#9fcbb5}
pre{white-space:pre-wrap}</style><h1>Gimme Shelter · diagnostic comparison</h1>
<p>Written score ticks. B shows selected global repeat pairs; gaps remain unclassified.
C awaits Astra configuration.</p>"""
        + "".join(rows)
        + """<pre id="detail">Select a block.</pre>
<script>document.querySelectorAll('button').forEach(b=>b.onclick=()=>
document.getElementById('detail').textContent=b.dataset.detail)</script>"""
    )
    (args.output / "comparison.html").write_text(page)


if __name__ == "__main__":
    main()
