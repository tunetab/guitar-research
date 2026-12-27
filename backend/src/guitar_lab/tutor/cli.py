"""Run a prepared local lesson through the bounded tutor interface."""

import argparse
import json
from pathlib import Path

from .runner import PreparedProvider, run_tutor


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--context", type=Path, required=True)
    parser.add_argument("--lesson", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--run-id", help="Defaults to the output directory name")
    args = parser.parse_args()
    context = json.loads(args.context.read_text(encoding="utf-8"))
    lesson = json.loads(args.lesson.read_text(encoding="utf-8"))
    for source in context.get("sources", []):
        path = Path(source["path"]).expanduser()
        if not path.is_absolute():
            path = args.context.resolve().parent / path
        source["path"] = str(path.resolve())
        if not path.is_file():
            parser.error(f"Source file does not exist: {path}")
    run = run_tutor(
        context, PreparedProvider(lesson), args.run_id or args.output_dir.name, args.output_dir
    )
    print(f"{run.id}: {run.status}" + (f" ({run.error})" if run.error else ""))
    return 0 if run.status == "COMPLETED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
