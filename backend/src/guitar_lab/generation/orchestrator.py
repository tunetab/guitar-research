"""Single offline entry point. Checkpoints are private and keyed by inputs and prompts."""

import hashlib
import json
import shutil
import time
from pathlib import Path
from uuid import uuid4

from pydantic import ValidationError

from .context import build_coverage, fragment_preview, overview
from .contracts import GeneratedLesson, Metadata, SelectionResponse, StageResponse
from .music import analyze_fragments, teaching_view
from .validation import validate_lesson, validate_score, validate_selection, validate_stage

VERSION = "generation-1"
STAGES = ("selection", "explore", "ear", "practice", "improvisation")
REFERENCE_PROMPTS = {
    "selection": "guitar-tutor.md",
    "explore": "guitar-tutor.md",
    "ear": "ear-teacher.md",
    "practice": "guitar-tutor.md",
    "improvisation": "improvisation-mentor.md",
}


def hash_file(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(path)


def digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()


def compose_prompt(directory, stage, common):
    prompt = common + "\n" + (directory / f"{stage}.md").read_text(encoding="utf-8")
    if stage in REFERENCE_PROMPTS:
        reference = (directory.parent / REFERENCE_PROMPTS[stage]).read_text(encoding="utf-8")
        prompt += "\nПедагогические инструкции этапа\n" + reference
    return prompt + (
        "\nФормат ответа определяет переданная JSON Schema. Используй только её поля "
        "и ID из selection и workshop, если они переданы. "
        "Инструкции старых форматов вывода не применяются. "
        "Инструменты недоступны. Используй только переданные данные и явно "
        "отмечай неподтверждённые выводы."
    )


class LessonGenerationOrchestrator:
    def __init__(
        self,
        provider,
        prompt_dir,
        score_parser=None,
        audio_analyzer=None,
        music_analyzer=analyze_fragments,
    ):
        self.provider = provider
        self.prompts = Path(prompt_dir)
        self.score_parser = score_parser
        self.audio_analyzer = audio_analyzer
        self.music_analyzer = music_analyzer

    def run(self, audio, score, metadata, destination, guitar_ids, rerun=None):
        audio, score, destination = Path(audio), Path(score), Path(destination)
        metadata = Metadata.model_validate(metadata)
        if not audio.is_file() or not score.is_file() or not guitar_ids:
            raise ValueError("Audio, score and explicit guitar track IDs are required")
        if audio.suffix.lower() != ".mp3" or score.suffix.lower() != ".gp3":
            raise ValueError("Expected MP3 and GP3 inputs")
        if rerun is not None and rerun not in STAGES:
            raise ValueError("Unknown stage")
        if self.score_parser is None:
            from ..analysis.score_context import parse_score

            self.score_parser = parse_score
        if self.audio_analyzer is None:
            from ..analysis.extract import audio_analysis

            self.audio_analyzer = audio_analysis
        destination.mkdir(parents=True, exist_ok=True)
        manifest_path = destination / "manifest.json"
        previous = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
        manifest = {
            "version": VERSION,
            "run_id": previous.get("run_id", str(uuid4())),
            "metadata": metadata.model_dump(),
            "status": "running",
            "sources": {
                "score": {"name": score.name, "sha256": hash_file(score)},
                "audio": {"name": audio.name, "sha256": hash_file(audio)},
            },
            "alignment": "unverified",
            "stages": {},
            "warnings": [
                "Audio/score alignment is unverified. Only score previews are synchronized."
            ],
            "validation": {},
            "model": getattr(self.provider, "model", None),
            "contract_version": "generated-lesson-1",
            "prompt_versions": {},
        }

        def save():
            write(manifest_path, manifest)

        save()
        stage_name = "analysis"
        active_stage = stage_name
        calls = 0
        usage = []
        started = time.perf_counter()
        try:
            # Cache deterministic work by source hashes and implementation version.
            analysis_key = digest([VERSION, manifest["sources"]])
            checkpoint = destination / "analysis.json"
            cached = json.loads(checkpoint.read_text()) if checkpoint.exists() else {}
            if cached.get("fingerprint") == analysis_key:
                context = cached["context"]
            else:
                context = {"score": self.score_parser(score), "audio": self.audio_analyzer(audio)}
                json.dumps(context, allow_nan=False)
                validate_score(context["score"])
                write(checkpoint, {"fingerprint": analysis_key, "context": context})
            score_data = context["score"]
            validate_score(score_data)
            tracks = {str(t["id"]): t for t in score_data["tracks"]}
            if len(set(guitar_ids)) != len(guitar_ids) or any(
                tid not in tracks or tracks[tid]["percussion"] or len(tracks[tid]["tuning"]) != 6
                for tid in guitar_ids
            ):
                raise ValueError("Select distinct six-string pitched guitar tracks")
            manifest["stages"]["analysis"] = {
                "status": "completed",
                "fingerprint": analysis_key,
                "duration_ms": round((time.perf_counter() - started) * 1000),
            }
            save()
            source_dir = destination / "sources"
            source_dir.mkdir(exist_ok=True)
            for src, name in (
                (audio, "original" + audio.suffix.lower()),
                (score, "score" + score.suffix.lower()),
            ):
                target = source_dir / name
                if src.resolve() != target.resolve():
                    shutil.copyfile(src, target)
            prompt_common = (self.prompts / "pedagogy.md").read_text(encoding="utf-8")
            parent = digest([analysis_key, metadata.model_dump(), guitar_ids, self.provider.model])
            results = {}
            music = {}
            workshop, coverage = [], []
            forcing = False
            for stage_name in STAGES:
                active_stage = stage_name
                calls, usage = 0, []
                forcing |= stage_name == rerun
                started = time.perf_counter()
                prompt = compose_prompt(self.prompts, stage_name, prompt_common)
                schema = SelectionResponse if stage_name == "selection" else StageResponse
                manifest["prompt_versions"][stage_name] = hashlib.sha256(
                    prompt.encode()
                ).hexdigest()
                fingerprint = digest([VERSION, parent, prompt, schema.model_json_schema()])
                path = destination / "stages" / f"{stage_name}.json"
                saved = json.loads(path.read_text()) if path.exists() else {}

                def validate(data, stage_name=stage_name, workshop=workshop):
                    if stage_name == "selection":
                        return validate_selection(data, score_data, guitar_ids)
                    return validate_stage(data, results["selection"], stage_name, workshop)

                if not forcing and saved.get("fingerprint") == fingerprint:
                    parsed = validate(saved["result"])
                    usage, attempts, calls = saved["usage"], 0, 0
                    reused = True
                else:
                    reused = False
                    view = {"metadata": metadata.model_dump(), "alignment": "unverified"}
                    if stage_name == "selection":
                        view["score"] = overview(score_data, guitar_ids)
                        view["audio"] = {
                            k: context["audio"].get(k)
                            for k in (
                                "duration_seconds",
                                "tempo_candidates",
                                "key_candidates",
                                "chroma",
                            )
                        }
                    else:
                        selection = results["selection"].model_dump()
                        view["selection"] = selection
                        if stage_name == "improvisation":
                            view["score_overview"] = overview(score_data, guitar_ids)
                            view["workshop"] = workshop
                            view["coverage"] = coverage
                        material = selection["fragments"] + (
                            workshop if stage_name == "improvisation" else []
                        )
                        view["fragments"] = [
                            fragment_preview(score_data, f, False) for f in material
                        ]
                        view["musical_analysis"] = {
                            fid: teaching_view(analysis) for fid, analysis in music.items()
                        }
                    attempts, calls = 0, 0
                    usage = []
                    for attempt in range(2):
                        attempts += 1
                        calls += 1
                        raw, metric = self.provider.respond(
                            prompt, view, schema.model_json_schema()
                        )
                        usage.append(metric)
                        try:
                            parsed = validate(raw)
                            break
                        except ValueError as exc:
                            if attempt:
                                raise
                            view["validation_error"] = str(exc)[:1500]
                    write(
                        path,
                        {"fingerprint": fingerprint, "result": parsed.model_dump(), "usage": usage},
                    )
                results[stage_name] = parsed
                if stage_name == "selection":
                    active_stage = "musical_analysis"
                    music_started = time.perf_counter()
                    selected = parsed.model_dump()["fragments"]
                    workshop, coverage = build_coverage(score_data, selected, guitar_ids)
                    music = self.music_analyzer(score_data, selected + workshop)
                    write(destination / "musical-analysis.json", music)
                    manifest["stages"]["musical_analysis"] = {
                        "status": "completed",
                        "duration_ms": round((time.perf_counter() - music_started) * 1000),
                    }
                    active_stage = stage_name
                manifest["stages"][stage_name] = {
                    "status": "completed",
                    "fingerprint": fingerprint,
                    "reused": reused,
                    "calls_this_run": calls,
                    "attempts_this_run": attempts,
                    "usage": usage,
                    "duration_ms": round((time.perf_counter() - started) * 1000),
                }
                save()
                parent = digest([fingerprint, parsed.model_dump()])
            stage_name = "cross_validation"
            active_stage = stage_name
            started = time.perf_counter()
            lesson = GeneratedLesson(
                id=destination.name,
                metadata=metadata,
                selection=results["selection"],
                workshop=workshop,
                coverage=coverage,
                stages={s: results[s] for s in STAGES if s != "selection"},
            )
            validate_lesson(lesson)
            previews = {
                f.id: fragment_preview(score_data, f.model_dump())
                for f in [*lesson.selection.fragments, *lesson.workshop]
            }
            stage_name = "audio_assets"
            active_stage = stage_name
            started = time.perf_counter()
            from .audio_assets import render_preview

            for fid, preview in previews.items():
                render_preview(preview, destination / "previews" / f"{fid}.wav")
            manifest["stages"][stage_name] = {
                "status": "completed",
                "duration_ms": round((time.perf_counter() - started) * 1000),
            }
            stage_name = "cross_validation"
            active_stage = stage_name
            write(destination / "previews.json", previews)
            write(destination / "lesson.json", lesson.model_dump())
            manifest["validation"] = {
                "structural": "passed",
                "score_coordinates": "passed",
                "pedagogical": "not_reviewed",
                "audio_alignment": "unverified",
            }
            manifest["stages"][stage_name] = {
                "status": "completed",
                "duration_ms": round((time.perf_counter() - started) * 1000),
            }
            manifest["status"] = "completed"
            save()
            return lesson
        except Exception as exc:
            manifest["status"] = "failed"
            failure = {
                "status": "failed",
                "error_type": type(exc).__name__,
                "calls_this_run": calls,
                "usage": usage,
            }
            if isinstance(exc, ValidationError):
                failure["validation_errors"] = [
                    {"location": list(e["loc"]), "type": e["type"]}
                    for e in exc.errors(include_input=False, include_url=False)
                ]
            manifest["stages"][active_stage] = failure
            save()
            raise
