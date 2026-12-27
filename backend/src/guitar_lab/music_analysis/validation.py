"""Publication gate for score-analysis artifacts."""

from collections import defaultdict


class SegmentationQualityValidator:
    def validate(self, a):
        errors, warnings = [], []

        def error(code, detail):
            errors.append({"code": code, "detail": detail})

        def warn(code, detail):
            warnings.append({"code": code, "detail": detail})

        total = a["duration_ticks"]
        sections = a["sections"]
        cursor = 0
        for s in sections:
            if s["start"] != cursor or not s["start"] < s["end"] <= total:
                error("section_partition", s["id"])
            cursor = s["end"]
        if cursor != total:
            error("section_coverage", str(cursor))
        tracks = {t["id"]: t for t in a["tracks"]}
        source_events = {
            e["id"]: (tid, e)
            for tid, t in tracks.items()
            for m in t["measures"]
            for e in m["events"]
        }
        families = {f["id"]: f for f in a["families"]}
        occurrences = {o["id"]: o for o in a["occurrences"]}
        if len(occurrences) != len(a["occurrences"]) or len(families) != len(a["families"]):
            error("duplicate_id", "Occurrence or family")
        by_track = defaultdict(list)
        for o in occurrences.values():
            tid = o["track_id"]
            if tid not in tracks or not 0 <= o["start"] < o["end"] <= total:
                error("occurrence_bounds", o["id"])
            if (
                o["family_id"] not in families
                or o["id"] not in families[o["family_id"]]["occurrences"]
            ):
                error("family_reference", o["id"])
            for ref in o["event_ids"]:
                if ref not in source_events or source_events[ref][0] != tid:
                    error("event_reference", ref)
            by_track[tid].append(o)
        for items in by_track.values():
            items.sort(key=lambda o: o["start"])
            for x, y in zip(items, items[1:], strict=False):
                if x["end"] > y["start"]:
                    error("overlap", x["id"] + "/" + y["id"])
        for tid, track in tracks.items():
            base = 0
            for m in track["measures"]:
                for e in m["events"]:
                    if any(n["type"] == "normal" for n in e["notes"]):
                        tick = base + e["tick"]
                        if not any(o["start"] <= tick < o["end"] for o in by_track[tid]):
                            error("uncovered_attack", e["id"])
                base += m["length_ticks"]
        for f in families.values():
            if any(
                oid not in occurrences or occurrences[oid]["family_id"] != f["id"]
                for oid in f["occurrences"]
            ):
                error("occurrence_reference", f["id"])
        if a["repeat_warning"]:
            warn("written_order_only", a["repeat_warning"])
        if any(s["evidence"] != "gp_marker" for s in sections):
            warn("estimated_sections", "Structural labels and boundaries need musical review.")
        if any(len(f["occurrences"]) == 1 for f in families.values()):
            warn("singleton_families", "Unmatched material may need boundary review.")
        if a["review"]["status"] != "reviewed":
            warn("review_pending", "Astra musical review has not been completed.")
        return {
            "publishable": not errors and a["review"]["status"] == "reviewed",
            "errors": errors,
            "warnings": warnings,
        }
