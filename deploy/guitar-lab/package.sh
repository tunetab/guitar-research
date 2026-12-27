#!/bin/sh
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
OUT=${1:?Usage: package.sh OUTPUT_DIRECTORY}
mkdir -p "$OUT"
OUT=$(CDPATH= cd -- "$OUT" && pwd)
STAGE=$(mktemp -d)
trap 'rm -rf "$STAGE"' EXIT HUP INT TERM
mkdir -p "$STAGE/app/backend" "$STAGE/app/web" "$STAGE/workspace/sources" "$STAGE/workspace/analysis" "$STAGE/workspace/lessons"
cp "$ROOT/compose.guitar-lab.yaml" "$STAGE/app/"
cp "$ROOT/backend/Dockerfile" "$ROOT/backend/.dockerignore" "$ROOT/backend/pyproject.toml" "$STAGE/app/backend/"
cp -R "$ROOT/backend/src" "$STAGE/app/backend/"
find "$STAGE/app/backend/src" -type d -name __pycache__ -prune -exec rm -r {} +
cp "$ROOT/web/Dockerfile" "$ROOT/web/.dockerignore" "$ROOT/web/nginx.conf" "$ROOT/web/package.json" "$ROOT/web/package-lock.json" "$ROOT/web/index.html" "$ROOT/web/tsconfig.json" "$ROOT/web/vite.config.ts" "$STAGE/app/web/"
cp -R "$ROOT/web/src" "$STAGE/app/web/"
DATA="$ROOT/workspace/living-loving-maid"
cp "$DATA/track.json" "$STAGE/workspace/"
cp "$DATA/sources/guitar.gp3" "$DATA/sources/original.mp3" "$STAGE/workspace/sources/"
if [ -f "$DATA/sources/drum-backing.mp3" ]; then
  cp "$DATA/sources/drum-backing.mp3" "$STAGE/workspace/sources/"
fi
for name in drum-backing.json musical-context.json fragment-catalog.json improvisation-context.json improvisation-lesson.json improvisation-lesson-manifest.json sync-assessment.json; do
  cp "$DATA/analysis/$name" "$STAGE/workspace/analysis/"
done
if [ -f "$DATA/analysis/improvisation-family-teaching.json" ]; then
  cp "$DATA/analysis/improvisation-family-teaching.json" "$STAGE/workspace/analysis/"
fi
if [ -f "$DATA/clips/manifest.json" ]; then
  mkdir -p "$STAGE/workspace/clips"
  cp "$DATA/clips/manifest.json" "$STAGE/workspace/clips/"
  find "$DATA/clips" -type f -name '*.wav' -exec cp {} "$STAGE/workspace/clips/" \;
fi
mkdir -p "$STAGE/workspace/prompts"
cp "$ROOT/prompts/improvisation-mentor.md" "$STAGE/workspace/prompts/"
cp "$ROOT/web/src/product/pedagogy.ts" "$ROOT/web/src/product/lesson.ts" "$STAGE/workspace/lessons/"
# Generated lessons are private runtime data, mounted separately from the images.
mkdir -p "$STAGE/workspace/generated"
for manifest in "$ROOT"/workspace/*/manifest.json "$ROOT"/workspace/generated/*/manifest.json; do
  [ -f "$manifest" ] || continue
  python3 -c 'import json,sys; sys.exit(0 if json.load(open(sys.argv[1])).get("status") == "completed" else 1)' "$manifest" || continue
  lesson_dir=$(dirname "$manifest")
  lesson_id=$(basename "$lesson_dir")
  target="$STAGE/workspace/generated/$lesson_id"
  mkdir -p "$target/sources"
  for name in manifest.json lesson.json analysis.json previews.json musical-analysis.json; do
    cp "$lesson_dir/$name" "$target/"
  done
  cp "$lesson_dir"/sources/original.* "$target/sources/"
  if [ -f "$lesson_dir/curated-music-analysis.json" ]; then
    cp "$lesson_dir/curated-music-analysis.json" "$target/"
  fi
  if [ -d "$lesson_dir/previews" ]; then cp -R "$lesson_dir/previews" "$target/"; fi
done
chmod -R u+rwX,go+rX "$STAGE/workspace"
umask 077
COPYFILE_DISABLE=1 tar -czf "$OUT/guitar-lab-release.tar.gz" -C "$STAGE" app
COPYFILE_DISABLE=1 tar -czf "$OUT/guitar-lab-workspace.tar.gz" -C "$STAGE" workspace
printf 'Created archives in %s\n' "$OUT"
