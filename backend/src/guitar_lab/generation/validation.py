"""Cross-stage checks. Pedagogical quality still requires human review."""

from .contracts import SelectionResponse, StageResponse


def validate_score(context):
    for track in context["tracks"]:
        if track["percussion"]:
            continue
        tuning = track["tuning"]
        for measure in track["measures"]:
            for event in measure["events"]:
                if not 0 <= event["tick"] < measure["length_ticks"]:
                    raise ValueError("Event outside measure")
                for note in event["notes"]:
                    string = note["string"]
                    if not 1 <= string <= len(tuning) or note["fret"] < 0:
                        raise ValueError("Invalid string or fret")
                    if tuning[string - 1] + note["fret"] != note["midi"]:
                        raise ValueError("Pitch does not match tuning and fret")
                    if note["duration_ticks"] <= 0:
                        raise ValueError("Invalid note duration")


def validate_selection(data, score, guitar_ids):
    selection = SelectionResponse.model_validate(data)
    ids = set()
    occupied = set()
    for f in selection.fragments:
        if f.id in ids or f.track_id not in guitar_ids:
            raise ValueError("Duplicate fragment or invalid guitar track")
        ids.add(f.id)
        track = next(t for t in score["tracks"] if str(t["id"]) == f.track_id)
        if not 1 <= f.start_measure <= f.end_measure <= len(track["measures"]):
            raise ValueError("Invalid fragment measures")
        if f.end_measure - f.start_measure > 1:
            raise ValueError("Fragments must span at most two measures")
        for measure in range(f.start_measure, f.end_measure + 1):
            key = (f.track_id, measure)
            if key in occupied:
                raise ValueError("Selected fragments overlap on the same track")
            occupied.add(key)
        if not any(
            e["notes"]
            for m in track["measures"][f.start_measure - 1 : f.end_measure]
            for e in m["events"]
        ):
            raise ValueError("Fragment has no notes")
    return selection


def validate_stage(data, selection, stage_name=None, workshop=()):
    stage = StageResponse.model_validate(data)
    expected = {f.id for f in selection.fragments}
    if stage_name == "improvisation":
        expected.update(f["id"] for f in workshop)
    actual = [a.fragment_id for a in stage.activities]
    if len(actual) != len(set(actual)) or set(actual) != expected:
        raise ValueError("Stage must reference every selected fragment exactly once")
    if stage_name == "ear" and any(len(a.hints) < 2 for a in stage.activities):
        raise ValueError("Ear activities need at least two progressive hints")
    return stage


def validate_lesson(lesson):
    if set(lesson.stages) != {"explore", "ear", "practice", "improvisation"}:
        raise ValueError("Missing lesson stages")
    for name, stage in lesson.stages.items():
        validate_stage(
            stage.model_dump(), lesson.selection, name, [f.model_dump() for f in lesson.workshop]
        )
    ids = {f.id for f in [*lesson.selection.fragments, *lesson.workshop]}
    if len(ids) != len(lesson.selection.fragments) + len(lesson.workshop):
        raise ValueError("Duplicate lesson material")
    if any(c.fragment_id is not None and c.fragment_id not in ids for c in lesson.coverage):
        raise ValueError("Unresolved coverage reference")
