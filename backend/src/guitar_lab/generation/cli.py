"""Generate or resume a private lesson. Model calls require an explicit flag."""

import argparse
from pathlib import Path

from ..storage import ROOT, safe_id
from .config import AstraConfig
from .context import guitar_tracks
from .orchestrator import LessonGenerationOrchestrator
from .provider import AstraProvider


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audio", type=Path, required=True)
    parser.add_argument("--score", type=Path, required=True)
    parser.add_argument("--artist", required=True)
    parser.add_argument("--title", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument(
        "--guitar-track",
        action="append",
        default=[],
        help="GP track number, repeat for each guitar",
    )
    parser.add_argument(
        "--rerun", choices=["selection", "explore", "ear", "practice", "improvisation"]
    )
    parser.add_argument("--allow-model-calls", action="store_true")
    args = parser.parse_args()
    if not args.allow_model_calls:
        parser.error("No requests made. Explicit --allow-model-calls is required.")
    try:
        run_id = safe_id(args.run_id)
        config = AstraConfig.from_env()
        from ..analysis.score_context import parse_score

        parsed_score = None if args.guitar_track else parse_score(args.score)
        tracks = args.guitar_track or guitar_tracks(parsed_score)
        if not tracks:
            raise ValueError("No guitar tracks detected; supply --guitar-track")
        destination = ROOT / "workspace/generated" / run_id
        orchestrator = LessonGenerationOrchestrator(
            AstraProvider(config), ROOT / "prompts/generation"
        )
        orchestrator.run(
            args.audio,
            args.score,
            {"title": args.title, "artist": args.artist},
            destination,
            tracks,
            args.rerun,
        )
    except (ValueError, RuntimeError, OSError) as exc:
        parser.exit(
            1, f"Generation failed ({type(exc).__name__}). Check configuration and manifest.\n"
        )
    print(f"Lesson: /generated/{run_id}")


if __name__ == "__main__":
    main()
