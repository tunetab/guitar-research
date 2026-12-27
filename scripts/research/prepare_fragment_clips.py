"""Cut provisional audition clips from a supplied local audio file.

The synchronization fit is an estimate. Clips are not verified score alignment.
"""
import argparse
import hashlib
import json
from pathlib import Path

import soundfile as sf


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audio", type=Path, required=True)
    parser.add_argument("--candidates", type=Path, required=True)
    parser.add_argument("--catalog", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    with args.audio.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    candidates = json.loads(args.candidates.read_text())
    source = next(s for s in candidates["sources"] if s["sha256"] == digest)
    catalog_bytes = args.catalog.read_bytes()
    catalog = json.loads(catalog_bytes)
    audio, rate = sf.read(args.audio, always_2d=True)
    args.output.mkdir(parents=True, exist_ok=True)
    manifest = {
        "source_sha256": digest,
        "catalog_sha256": hashlib.sha256(catalog_bytes).hexdigest(),
        "status": "unverified_candidate",
        "clips": {},
    }
    for fragment in catalog["fragments"]:
        # A written measure can repeat. Use the first unfolded occurrence.
        mapping = next(m for m in source["mapping"] if m["measure"] == fragment["measure_start"])
        start, end = mapping["start_seconds"], mapping["end_seconds"]
        if not 0 <= start < end <= len(audio) / rate:
            raise ValueError(f"Invalid candidate bounds for {fragment['id']}")
        name = fragment["id"] + ".wav"
        sf.write(args.output / name, audio[round(start * rate):round(end * rate)], rate, subtype="PCM_16")
        manifest["clips"][fragment["id"]] = {
            "file": name, "start_seconds": start, "end_seconds": end,
            "occurrence": mapping["occurrence"], "status": "unverified_candidate",
        }
    (args.output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    main()
