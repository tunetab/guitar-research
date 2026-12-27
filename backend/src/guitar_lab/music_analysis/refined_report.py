"""Export a local comparison of exact seeds and approximate nested cycles."""

import argparse
import html
import json
from pathlib import Path
from time import perf_counter

from .experiment import prepare
from .refined_cycles import refined_cycles
from .segmentation import attacks


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--score", required=True, type=Path)
    parser.add_argument("--previous", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    t = perf_counter()
    score = prepare(args.score)
    total = sum(h["length_ticks"] for h in score["headers"])
    old = json.loads(args.previous.read_text())
    tracks, rows = [], []
    for track in score["tracks"]:
        events = attacks(track, score["headers"])
        cycles = refined_cycles(events)
        tracks.append({"track_id": track["id"], "name": track["name"], "cycles": cycles})
        rows.append(f"<h2>{html.escape(track['name'])}</h2>")
        for c in cycles:
            label = f"{c['id']} · {c['period_ticks']} ticks"
            if c["parent_id"]:
                label += f" · within {c['parent_id']}"
            rows.append(f"<p>{html.escape(label)}</p><div class='lane'>")
            for o in c["occurrences"]:
                a, b = o["start"], o["end"]
                detail = html.escape(json.dumps(o["comparison"]), quote=True)
                rows.append(f'<span title="{detail}" style="left:{100*a/total:.4f}%;'
                            f'width:{100*(b-a)/total:.4f}%">{a}–{b}</span>')
            rows.append("</div>")
    summary = {
        "previous": {"repeat_pairs": sum(len(r["candidates"]) for r in old),
                     "selected_intervals": sum(len(r["regions"]) for r in old)},
        "refined": {"cycles": sum(len(t["cycles"]) for t in tracks),
                    "nested": sum(c["parent_id"] is not None for t in tracks for c in t["cycles"]),
                    "occurrences": sum(len(c["occurrences"]) for t in tracks for c in t["cycles"])},
        "seconds": round(perf_counter() - t, 3),
        "model_calls": 0,
        "limitations": [
            "Candidate cycles use exact seeds and a 0.8 full-period similarity threshold.",
            "Containment is geometric and does not establish musical hierarchy.",
            "Phase alignment and repeated accompaniment can produce ambiguous candidates.",
            "Unmatched material remains unclassified. Human musical review is required.",
        ],
    }
    (args.output / "cycles.json").write_text(json.dumps(tracks, indent=2) + "\n")
    (args.output / "comparison.json").write_text(json.dumps(summary, indent=2) + "\n")
    page = """<!doctype html><meta charset="utf-8"><title>Gimme Shelter cycles</title>
<style>body{font:16px system-ui;margin:2rem}.lane{position:relative;height:28px;background:#eee}
span{position:absolute;height:100%;background:#a4d3bd;border:1px solid white;box-sizing:border-box;
overflow:hidden;font-size:12px}</style><h1>Gimme Shelter · cycle candidates</h1>
<p>Written score ticks. Hover over a block for similarity evidence. Nesting is estimated.</p>
""" + "".join(rows)
    (args.output / "comparison.html").write_text(page)


if __name__ == "__main__":
    main()
