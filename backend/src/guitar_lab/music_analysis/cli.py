"""Run only music analysis; model interpretation requires explicit opt-in."""

import argparse
from pathlib import Path

from .pipeline import analyze
from .report import write_report
from .review import review_analysis


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--score", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--audio", type=Path, help="Optional unaligned source audio evidence")
    parser.add_argument("--allow-model-calls", action="store_true")
    args = parser.parse_args()
    result = analyze(args.score, audio=args.audio)
    if args.allow_model_calls:
        result = review_analysis(result)
    quality = write_report(result, args.output)
    print(f"{args.output}: {len(quality['errors'])} errors; publishable={quality['publishable']}")


if __name__ == "__main__":
    main()
