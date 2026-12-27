# R1 — supplied GP3 research

Status: READY_FOR_REVIEW.

Parsed the actual user-provided file with PyGuitarPro 0.11, SHA-256 `dc31a60ee57c6638e8bb544231d6195d04c67037566b4a7bb7307d54731adf99`. Format string: `FICHIER GUITAR PRO v3.00`; title Living Loving Maid; artist Led Zeppelin; album blank. Initial tempo is **72 BPM**, no beat-level tempo changes found. There are **19 written measures**, four tracks, and no section markers.

| Track | GM program (zero based) | Tuning MIDI, high to low | Source note events |
|---|---:|---|---:|
| Bass | 33 | 43,38,33,28 (G2,D2,A1,E1) | 436 |
| Guitar I | 30 | 64,59,55,50,45,40 (E4,B3,G3,D3,A2,E2) | 1040 |
| Guitar II | 30 | same standard guitar tuning | 370 |
| Drums | 0, percussion flag true | non-pitched | 1130 |

These are source events including ties/ghost notes, not counts of distinct performed attacks. Guitar I contains 198 ghost-note flags. Guitar II contains 42 slide flags, six bends, 18 ghost-note flags. Guitar II has lead-like techniques; the source has no authoritative “solo” marker, so naming every passage a solo requires review.

The unusual written meter sequence is 6/2 at measures 1–2, 1/4 at 3, 6/2 at 4, 4/2 at 5, 6/2 at 6, 1/4 at 7, 6/2 at 8–10, 4/4 at 11, 6/2 at 12, 4/2 at 13, 6/2 at 14, 1/4 at 15, 6/2 at 16, 4/2 at 17, and 1/32 at 18–19. It is unsafe to call each written measure one standard rock bar. Initial-tempo header duration before repeat expansion is **126.0417 seconds**. Repeats open and close on the same written measures: 1,5,13,17 have raw close 1; 3,7,15 have raw close 2; no alternative-ending flags. Raw flags are preserved in evidence. Expansion needs tested GP semantics rather than inference from the audio duration.

Deterministic extraction supports beat start ticks, duration values/dots/tuplets, string and fret, tie/dead status, effects, chord diagrams if present, markers and repeat headers. Aggregate rhythm counts are dominated by source sixteenth-note beats. They do not prove a sixteenth-note groove because the unusual meter/tempo notation may encode a different perceived subdivision.

Pitch classes across pitched tracks: A 826, D 283, E 226, G 170, C# 105, F# 96, C 72, B 49, G# 9, D# 8, F 1, A# 1. Frequent simultaneous Guitar I sets include A/E and D/F#/A. Guitar II includes A/C#/E and D/F#/A. These support A and D harmony but are aggregate co-occurrences, not a complete chord progression.

Represent written measures and performed occurrences separately; represent notes using 960 quarter-note ticks plus explicit fingering; represent phrase references as bounded source spans, not inferred section labels. Retain source note types. Harmonic function, phrasing, solo role, stylistic scale choices and actual recording alignment require interpretation. No claim has been made that this third-party tab is authoritative or complete; unusual final 1/32 measures and meter encoding warrant verification.

Machine evidence: `workspace/living-loving-maid/analysis/research-evidence.json`. Reproduce using the command in R2; original files and derived full note sequences are not committed.
