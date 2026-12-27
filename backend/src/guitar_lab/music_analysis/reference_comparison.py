"""Research-only comparison with the existing reviewed Living Loving Maid map."""

import argparse
import json
from pathlib import Path


def compare_reference(analysis, reference):
    new = [s["start_tick"] for s in reference["sections"]][1:]
    candidates = [s["start"] for s in analysis["sections"]][1:]
    return {
        "note": "The reference uses teaching sections; boundaries need not represent song form.",
        "reference_sections": len(reference["sections"]),
        "candidate_sections": len(analysis["sections"]),
        "reference_boundaries_ticks": new,
        "candidate_boundaries_ticks": candidates,
        "exact_shared_boundaries": sorted(set(new) & set(candidates)),
        "reference_nearest_candidate": [
            {
                "reference": t,
                "candidate": min(candidates, key=lambda x: abs(t - x)) if candidates else None,
            }
            for t in new
        ],
        "reference_selected_fragments": len(reference["fragments"]),
        "reference_patterns": len(reference["musical_patterns"]),
        "candidate_families": len(analysis["families"]),
        "candidate_occurrences": len(analysis["occurrences"]),
        "interpretation": (
            "Family counts are not directly comparable with selected lesson fragments."
        ),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--analysis", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    from guitar_lab.analysis.explore import explore_lesson

    result = compare_reference(json.loads(args.analysis.read_text()), explore_lesson())
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
