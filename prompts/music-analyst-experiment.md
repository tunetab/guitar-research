# Musical analyst experiment

Analyze the complete guitar score independently. The input contains every written
attack, rest, duration, string, fret, tuning and recorded technique. Sections
and cycle matches are optional evidence. Written ticks are the coordinate system.
Do not assume bar lines or section markers are phrase boundaries.

For each guitar identify the main musical ideas, long accompaniment cycles,
melodic phrases, variations and nested motifs. A cycle can contain distinct
successive elements such as ABCD ABCD ABCE. Search across the entire track and
across tracks for related material. Propose new boundaries and families freely.
Reject misleading algorithmic matches and explain why.

Return JSON with families. Each family has an id, description, rationale and
occurrences. Each occurrence has track_id, start, end, differences and evidence
(source event IDs). Include nested motifs with parent_family_id where relevant.
Distinguish source evidence from interpretation. Do not invent techniques or
audio alignment. List unresolved decisions. Explain why boundaries matter.
