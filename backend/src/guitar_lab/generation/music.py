"""Reuse deterministic musical tools for each selected score range."""

from ..analysis.improvisation import make_analysis


def analyze_fragments(score, selection):
    tracks = {str(t["id"]): t for t in score["tracks"]}
    results = {}
    for fragment in selection:
        track = tracks[fragment["track_id"]]
        analysis = make_analysis(
            tracks,
            fragment["track_id"],
            list(range(fragment["start_measure"], fragment["end_measure"] + 1)),
            score["ticks_per_quarter"],
            score["tempo"],
            fragment["role"],
            score["headers"],
        )
        for board in analysis["boards"]:
            for position in board["positions"]:
                string = position["string"]
                if not 1 <= string <= len(track["tuning"]):
                    raise ValueError("Invalid scale position string")
                if track["tuning"][string - 1] + position["fret"] != position["midi"]:
                    raise ValueError("Scale position pitch mismatch")
        for event in analysis["rhythm"]:
            if event["duration"] <= 0 or event["tick"] < 0:
                raise ValueError("Invalid rhythm duration")
        analysis["tuning"] = track["tuning"]
        for shape in analysis["shapes"]:
            shape["positions"] = [
                {**p, "midi": track["tuning"][p["string"] - 1] + p["fret"]}
                for p in shape["strings"]
            ]
        results[fragment["id"]] = {k: v for k, v in analysis.items() if k != "preview"}
    return results


def teaching_view(analysis):
    """Keep model context bounded while retaining factual evidence and hypotheses."""
    return {
        "bars": analysis["bars"],
        "scale_hypotheses": analysis["scales"],
        "shapes": analysis["shapes"],
        "rhythm": analysis["rhythm"],
        "techniques": analysis["techniques"],
        "center_hypothesis": analysis["center"],
        "theory": analysis["theory"],
    }
