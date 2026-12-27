"""Small, bounded views of a persisted Musical Context."""

import json
from collections.abc import Callable
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from guitar_lab.analysis.fragments import read_fragment


class TutorError(ValueError):
    """Invalid tutor request or exhausted budget."""


class Arguments(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Empty(Arguments):
    pass


class AudioArgs(Arguments):
    include_waveform: bool = False


class TrackArgs(Arguments):
    track_id: str | None = None


class SpanArgs(Arguments):
    track_id: str
    start: int = Field(ge=1)
    end: int = Field(ge=1)


ARGUMENTS = {
    "get_track_overview": Empty,
    "get_audio_analysis": AudioArgs,
    "get_tab_overview": TrackArgs,
    "get_note_distribution": TrackArgs,
    "get_harmonic_context": Empty,
    "get_measures": SpanArgs,
    "get_fragment_reference": SpanArgs,
}
LIMITS = {
    "get_track_overview": 4096,
    "get_audio_analysis": 3072,
    "get_tab_overview": 5120,
    "get_note_distribution": 2048,
    "get_harmonic_context": 3072,
    "get_measures": 6144,
    "get_fragment_reference": 1024,
}


def encode(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


class TutorTools:
    def __init__(
        self,
        context: dict,
        reader: Callable = read_fragment,
        max_calls: int = 12,
        max_bytes: int = 24576,
    ):
        self.context = context
        self.reader = reader
        self.max_calls = min(max_calls, 12)
        self.max_bytes = min(max_bytes, 24576)
        self.calls = 0
        self.bytes = 0
        self.spans: set[tuple[str, int, int]] = set()
        self.references: set[str] = set()

    def definitions(self) -> dict:
        return {name: model.model_json_schema() for name, model in ARGUMENTS.items()}

    def _track(self, track_id: str) -> dict:
        tracks = self.context["facts"]["score"]["tracks"]
        track = next((t for t in tracks if str(t["id"]) == track_id), None)
        if track is None or track.get("percussion"):
            raise TutorError("Unknown or unpitched track")
        return track

    def _span(self, args: SpanArgs) -> tuple[str, int, int]:
        self._track(args.track_id)
        count = self.context["facts"]["score"]["measure_count"]
        if args.end < args.start or args.end - args.start > 1 or args.end > count:
            raise TutorError("Request one or two consecutive written measures within the score")
        if args.start == 1 and args.end == count and count > 1:
            raise TutorError("Whole-score requests are unavailable")
        return args.track_id, args.start, args.end

    def call(self, name: str, arguments: dict) -> dict:
        if self.calls >= self.max_calls:
            raise TutorError("Tool call budget exhausted")
        self.calls += 1
        if name not in ARGUMENTS:
            raise TutorError("Unknown tool")
        try:
            args = ARGUMENTS[name].model_validate(arguments)
        except ValueError as exc:
            raise TutorError("Invalid tool arguments") from exc
        c = self.context
        score = c["facts"]["score"]
        if name == "get_track_overview":
            data = {
                "track_id": c["track_id"],
                "title": score.get("title"),
                "artist": score.get("artist"),
                "sources": [{"id": s["id"], "kind": s["kind"]} for s in c["sources"]],
                "tracks": [
                    {k: t.get(k) for k in ("id", "name", "percussion", "tuning_midi")}
                    for t in score["tracks"]
                ],
                "limitations": c.get("limitations", []),
            }
            provenance, evidence = "source_fact", ["/facts/score", "/sources"]
        elif name == "get_audio_analysis":
            if args.include_waveform:
                raise TutorError("Waveform is excluded from tutor context")
            audio = c["analysis"]["audio"]
            data = {
                "facts": c["facts"].get("audio"),
                "tempo_candidates": audio.get("tempo_candidates"),
                "key_candidates": audio.get("key_candidates"),
                "structure": audio.get("structure"),
                "limitations": c.get("limitations", []),
            }
            provenance, evidence = "algorithm", ["/facts/audio", "/analysis/audio"]
        elif name == "get_tab_overview":
            tracks = score["tracks"]
            if args.track_id is not None:
                tracks = [self._track(args.track_id)]
            data = {
                **{
                    k: score.get(k)
                    for k in ("tempo_bpm", "meter", "measure_count", "repeat_headers", "markers")
                },
                "tracks": [
                    {
                        k: t.get(k)
                        for k in (
                            "id",
                            "name",
                            "percussion",
                            "tuning_midi",
                            "note_count",
                            "technique_counts",
                        )
                    }
                    for t in tracks
                ],
            }
            provenance, evidence = "source_fact", ["/facts/score"]
        elif name == "get_note_distribution":
            counts = (
                self._track(args.track_id).get("pitch_class_counts")
                if args.track_id
                else c["analysis"]["score"].get("pitch_class_counts")
            )
            data = {
                "pitch_class_counts": counts,
                "caveat": "Counts include source tie/ghost events",
            }
            provenance, evidence = "algorithm", ["/analysis/score", "/facts/score/tracks"]
        elif name == "get_harmonic_context":
            data = {
                "interpretations": c.get("interpretations", []),
                "assumptions": c.get("assumptions", []),
            }
            provenance, evidence = "interpretation", ["/interpretations"]
        else:
            span = self._span(args)
            if span not in self.spans and len(self.spans) >= 3:
                raise TutorError("Three distinct fragment limit reached")
            self.spans.add(span)
            track, start, end = span
            ref_id = f"score:{track}:{start}-{end}"
            if name == "get_measures":
                source = next((s for s in c["sources"] if s["kind"] == "score"), None)
                if not source:
                    raise TutorError("Score source unavailable")
                try:
                    data = self.reader(source["path"], track, start, end)
                except (ValueError, OSError, ImportError) as exc:
                    raise TutorError("Cannot read requested score fragment") from exc
                if len(data["notes"]) > 24:
                    data["notes"] = data["notes"][:24]
                    data["truncated"] = True
                tuning = self._track(track).get("tuning_midi") or []
                for note in data["notes"]:
                    string = note.get("string")
                    fret = note.get("fret")
                    if (
                        not isinstance(string, int)
                        or not 1 <= string <= len(tuning)
                        or not isinstance(fret, int)
                        or note.get("midi") != tuning[string - 1] + fret
                    ):
                        raise TutorError("Source fingering and MIDI pitch disagree")
            else:
                found = next(
                    (
                        f
                        for f in c.get("fragments", [])
                        if str(f["track_id"]) == track
                        and f["measure_start"] == start
                        and f["measure_end"] == end
                    ),
                    None,
                )
                data = {
                    "id": found["id"] if found else ref_id,
                    "track_id": track,
                    "measure_start": start,
                    "measure_end": end,
                    "source_id": "score",
                    "audio_start_seconds": found.get("audio_start_seconds") if found else None,
                    "audio_end_seconds": found.get("audio_end_seconds") if found else None,
                    "sync_status": found.get("sync_status", "unmapped") if found else "unmapped",
                }
                self.references.add(data["id"])
            provenance, evidence = "source_fact", [ref_id]
        result = {"data": data, "provenance": provenance, "evidence": evidence}
        size = len(encode(result).encode())
        if size > LIMITS[name]:
            raise TutorError("Tool result exceeds its size limit; request a narrower view")
        if self.bytes + size > self.max_bytes:
            raise TutorError("Cumulative tool output budget exhausted")
        self.bytes += size
        return result

    def validate_evidence(self, evidence: str) -> bool:
        if evidence in self.references:
            return True
        if any(f.get("id") == evidence for f in self.context.get("fragments", [])):
            return True
        if evidence.startswith("score:"):
            return any(evidence == f"score:{t}:{s}-{e}" for t, s, e in self.spans)
        if not evidence.startswith("/"):
            return False
        value: Any = self.context
        try:
            for part in evidence[1:].split("/"):
                if isinstance(value, list):
                    if not part.isdecimal():
                        return False
                    value = value[int(part)]
                else:
                    value = value[part]
        except (KeyError, IndexError, ValueError, TypeError):
            return False
        return True
