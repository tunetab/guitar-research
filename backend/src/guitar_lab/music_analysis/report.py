"""Standalone research views. Does not change the application UI."""

import html
import json
from pathlib import Path

from .segmentation import attacks, slice_events
from .validation import SegmentationQualityValidator


def tab(events, tuning):
    names = "C C# D D# E F F# G G# A A# B".split()
    rows = []
    for string, midi in enumerate(tuning, 1):
        cells = []
        for e in events:
            frets = [str(n["fret"]) for n in e["notes"] if n["string"] == string]
            cells.append(frets[0] if frets else "-")
        rows.append(f"{string} {names[midi % 12]:>2} | " + " ".join(f"{c:>2}" for c in cells))
    return "\n".join(rows)


def write_report(a, destination):
    dest = Path(destination)
    dest.mkdir(parents=True, exist_ok=True)
    quality = SegmentationQualityValidator().validate(a)
    (dest / "analysis.json").write_text(json.dumps(a, ensure_ascii=False, indent=2))
    (dest / "quality.json").write_text(json.dumps(quality, ensure_ascii=False, indent=2))
    tracks = {t["id"]: t for t in a["tracks"]}
    ev = {tid: attacks(t, a["headers"]) for tid, t in tracks.items()}
    occurrences = {o["id"]: o for o in a["occurrences"]}
    sections = a["sections"]
    lines = [
        "# Music Analysis",
        "",
        f"Source: {a['source']['name']}",
        f"SHA-256: {a['source']['sha256']}",
        "",
        "All coordinates are written score ticks. Roles, inferred sections and phrase "
        "boundaries are candidates, not verified musical decisions.",
        f"Review: {a['review']['status']}; publishable: {quality['publishable']}.",
        "",
        "## Sections and role candidates",
    ]
    for s in sections:
        lines.append(f"- {s['id']}: {s['label']} [{s['start']}, {s['end']}) ({s['evidence']})")
        for r in a["roles"]:
            if r["section_id"] == s["id"]:
                lines.append(
                    f"  - {tracks[r['track_id']]['name']}: {r['role']}; evidence {r['evidence']}"
                )
    lines += ["", "## Phrase families"]
    for f in a["families"]:
        lines.append(
            f"- {f['id']}: "
            + "; ".join(
                f"{oid} / track {occurrences[oid]['track_id']} "
                f"[{occurrences[oid]['start']},{occurrences[oid]['end']}) "
                f"{','.join(occurrences[oid]['comparison']['changes']) or 'exact'}"
                for oid in f["occurrences"]
            )
        )
    lines += [
        "",
        "## Decisions requiring review",
        "- Marker labels are copied from GP3; unmarked boundaries use local feature novelty.",
        "- Roles use texture as a proxy; riff versus melody and fills need musical review.",
        "- Repeats use pitch and timing similarity; fingering and articulation are separate.",
        "- Written score coordinates are not MP3 timestamps. Audio was not analysed.",
        "- Alternate endings are retained in headers; playback order is not expanded "
        "when unsupported.",
        "",
        "## Validation",
        f"\nErrors: {len(quality['errors'])}",
    ]
    lines.extend(f"- {w['code']}: {w['detail']}" for w in quality["warnings"])
    lines += ["", "## Usage", "", json.dumps(a["usage"], indent=2)]
    (dest / "report.md").write_text("\n".join(lines) + "\n")

    pairs = sorted(
        (f for f in a["families"] if len(f["occurrences"]) > 1),
        key=lambda f: (
            not any(occurrences[o]["comparison"]["changes"] for o in f["occurrences"][1:]),
            len(f["occurrences"]),
        ),
    )
    examples = [
        "# Related phrase examples",
        "",
        "Columns are attacks, not equal-duration beats. Tick offsets are listed.",
        "These are extracted score events, not reconstructed audio.",
    ]
    fence = chr(96) * 3
    for f in pairs[:3]:
        examples += ["", f"## {f['id']}"]
        chosen = [
            f["occurrences"][0],
            next(
                (oid for oid in f["occurrences"][1:] if occurrences[oid]["comparison"]["changes"]),
                f["occurrences"][1],
            ),
        ]
        for oid in chosen:
            o = occurrences[oid]
            phrase = slice_events(ev[o["track_id"]], o["start"], o["end"])
            examples += [
                f"### {oid} · {tracks[o['track_id']]['name']}",
                f"Offsets: {[e['tick'] for e in phrase]}",
                fence + "text",
                tab(phrase, tracks[o["track_id"]]["tuning"]),
                fence,
                f"Comparison: {o['comparison']}",
            ]
    (dest / "related-tabs.md").write_text("\n".join(examples) + "\n")

    from collections import Counter

    def duration_stats(items):
        return dict(
            sorted(
                Counter(str(o["end"] - o["start"]) for o in items).items(), key=lambda x: int(x[0])
            )
        )

    starts = [0]
    for h in a["headers"]:
        starts.append(starts[-1] + h["length_ticks"])
    one_bar = sum(
        o["start"] in starts
        and o["end"] in starts
        and starts.index(o["end"]) == starts.index(o["start"]) + 1
        for o in a["occurrences"]
    )
    stats = {
        "sections": len(sections),
        "phrase_occurrences": len(occurrences),
        "families": len(a["families"]),
        "regions": len(a["arrangement_regions"]),
        "one_written_bar_occurrences": one_bar,
        "one_bar_fraction": one_bar / max(1, len(occurrences)),
        "phrase_duration_ticks": duration_stats(a["occurrences"]),
        "region_duration_ticks": duration_stats(a["arrangement_regions"]),
    }
    (dest / "distribution.json").write_text(json.dumps(stats, indent=2))
    total = a["duration_ticks"]

    def esc(s):
        return html.escape(str(s), quote=True)

    def bar(start, end, label, cls, detail):
        return (
            f'<button class="{cls}" style="left:{100 * start / total:.4f}%;'
            f'width:{100 * (end - start) / total:.4f}%" title="{esc(label)}" '
            f'data-detail="{esc(detail)}"><span>{esc(label)}</span></button>'
        )

    rows = ['<div class="row"><b>Sections</b><div class="lane">']
    for s in sections:
        rows.append(bar(s["start"], s["end"], s["label"], "section", str(s)))
    rows.append("</div></div>")
    for tid, tr in tracks.items():
        rows.append(f'<div class="row"><b>{esc(tr["name"])}</b><div class="lane">')
        for o in a["occurrences"]:
            if o["track_id"] != tid:
                continue
            phrase = slice_events(ev[tid], o["start"], o["end"])
            detail = (
                f"{o['id']} · {o['family_id']}\n{o['comparison']}\n"
                f"Tick offsets: {[e['tick'] for e in phrase]}\n" + tab(phrase, tr["tuning"])
            )
            rows.append(bar(o["start"], o["end"], o["family_id"], "phrase", detail))
        rows.append("</div></div>")
    rows.append("<h2>Arrangement regions · select to inspect occurrences</h2>")
    for tid, tr in tracks.items():
        rows.append(f'<div class="row"><b>{esc(tr["name"])}</b><div class="lane">')
        for region in a["arrangement_regions"]:
            if region["track_id"] != tid:
                continue
            detail = (
                str(region)
                + "\n"
                + "\n".join(str(occurrences[oid]) for oid in region["occurrence_ids"])
            )
            rows.append(bar(region["start"], region["end"], region["id"], "section", detail))
        rows.append("</div></div>")
    page = """<!doctype html><meta charset="utf-8"><title>Music analysis map</title>
<style>body{font:15px system-ui;margin:2rem;color:#20322c} .row{display:grid;
grid-template-columns:130px 1fr;gap:12px;margin:12px 0;align-items:center}
.lane{position:relative;height:34px;background:#edf1ef}button{position:absolute;height:100%;
border:1px solid white;overflow:hidden;text-align:left;cursor:pointer;color:#172d24}
button span{white-space:nowrap}.section{background:#a6c8b7}.phrase{background:#e2af77}
pre{white-space:pre;overflow:auto;background:#edf1ef;padding:1rem}</style>"""
    page += f"<h1>{esc(a['source']['name'])}</h1><p>Written-score candidates · review pending</p>"
    page += (
        "".join(rows) + '<h2>Selected item</h2><pre id="detail">Select a section or phrase.</pre>'
    )
    page += """<script>document.querySelectorAll('[data-detail]').forEach(b=>
b.addEventListener('click',()=>document.getElementById('detail').textContent=b.dataset.detail))</script>"""
    (dest / "map.html").write_text(page)
    return quality
