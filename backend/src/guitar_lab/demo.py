"""Synthetic examples only; these do not describe the research recording."""

from .models import AgentEvent, AnalysisRun, Lesson, Track

STAMP = "2026-01-01T12:00:00Z"
TRACK = Track(id="demo-track", title="Studio Study (Demo)", artist="Guitar Lab", createdAt=STAMP)
RUN = AnalysisRun(
    id="demo-run",
    trackId=TRACK.id,
    status="COMPLETED",
    createdAt=STAMP,
    startedAt=STAMP,
    finishedAt=STAMP,
    configuration={"mode": "synthetic demo"},
)
EVENTS = [
    AgentEvent(id=f"demo-event-{i}", runId=RUN.id, timestamp=STAMP, type=kind, payload=payload)
    for i, (kind, payload) in enumerate(
        [
            ("RUN_STARTED", {"message": "Synthetic demonstration started"}),
            ("STAGE_STARTED", {"stage": "Example lesson"}),
            ("ARTIFACT_CREATED", {"artifact": "demo-lesson"}),
            ("RUN_COMPLETED", {"message": "Synthetic demonstration completed"}),
        ]
    )
]
LESSON = Lesson(
    id="demo-lesson",
    trackId=TRACK.id,
    analysisRunId=RUN.id,
    title="Studio Study",
    description="Synthetic lesson interface demonstration.",
    sections=[
        {
            "id": "overview",
            "title": "Overview",
            "blocks": [
                {
                    "type": "THEORY",
                    "title": "Practice with intention",
                    "text": "Listen for the pulse, then describe what you hear.",
                },
                {
                    "type": "HINT",
                    "title": "Start slowly",
                    "text": "Keep the pulse steady before increasing speed.",
                },
            ],
        },
        {
            "id": "rhythm",
            "title": "Rhythm",
            "blocks": [
                {
                    "type": "EXERCISE",
                    "title": "Count the pulse",
                    "text": "Tap a steady pulse and count aloud.",
                },
                {
                    "type": "AUDIO_FRAGMENT",
                    "title": "Audio placeholder",
                    "text": "No audio fragment is attached to this demo.",
                },
            ],
        },
        {
            "id": "harmony",
            "title": "Harmony",
            "blocks": [
                {
                    "type": "CHORD_DIAGRAM",
                    "title": "Chord diagram placeholder",
                    "text": "A chord diagram can appear here.",
                },
                {
                    "type": "FRETBOARD",
                    "title": "Fretboard placeholder",
                    "text": "Fretboard data can appear here.",
                },
            ],
        },
        {
            "id": "solo",
            "title": "Solo",
            "blocks": [
                {
                    "type": "TAB_FRAGMENT",
                    "title": "Tab placeholder",
                    "text": "A selected phrase can appear here.",
                },
            ],
        },
        {
            "id": "jam",
            "title": "Jam",
            "blocks": [
                {
                    "type": "JAM",
                    "title": "Creative practice",
                    "text": "Create a short rhythmic idea and vary its ending.",
                },
            ],
        },
    ],
)
