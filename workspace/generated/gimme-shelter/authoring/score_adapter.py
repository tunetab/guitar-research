"""Written-coordinate study mode for this local run. Both source files remain exact."""
from collections import defaultdict
from unittest.mock import patch

import guitarpro
from guitar_lab.analysis import score_context
from guitar_lab.analysis.improvisation import material_kind
from guitar_lab.generation.music import analyze_fragments
from guitar_lab.generation.orchestrator import digest


def written_score(path):
    song = guitarpro.parse(str(path))
    changes = []
    for track in song.tracks:
        for measure in track.measures:
            for voice in measure.voices:
                for beat in voice.beats:
                    mix = beat.effect.mixTableChange
                    if mix and mix.tempo:
                        changes.append(dict(track=track.number, measure=measure.number,
                                            tick=beat.start-measure.start, bpm=mix.tempo.value,
                                            transition_duration=mix.tempo.duration,
                                            all_tracks=mix.tempo.allTracks))
                        # This in-memory score supplies note events at a fixed study tempo.
                        mix.tempo = None
    with patch.object(score_context.guitarpro, 'parse', return_value=song), \
         patch.object(score_context, 'unfold_measures', return_value=[]):
        data = score_context.parse_score(path)
    data['tempo_changes'] = changes
    data['playback_mode'] = 'isolated_written_measures_at_initial_practice_tempo'
    data['markers'] = [{'measure': h.number, 'title': h.marker.title}
                       for h in song.measureHeaders if h.marker]
    return data


def measure_key(measure):
    # Compare local timing, rests, effects and their parameters (including bends),
    # attack type, dynamics, sounding pitch, duration and fingering.
    return digest([measure['length_ticks'], [
        [event['voice'], event['tick'], event['duration_ticks'], event['notes']]
        for event in measure['events']]])


def offline_coverage(score, selection, guitar_ids):
    workshop, coverage = [], []
    selected = {(f['track_id'], number): f['id'] for f in selection
                for number in range(f['start_measure'], f['end_measure'] + 1)}
    tracks = {str(t['id']): t for t in score['tracks']}
    for index, tid in enumerate(guitar_ids):
        track = tracks[tid]
        known = {}
        for m in track['measures']:
            fid = selected.get((tid, m['measure']))
            if fid:
                known.setdefault(measure_key(m), fid)
        for m in track['measures']:
            number = m['measure']
            key = measure_key(m)
            fid = selected.get((tid, number))
            if fid:
                kind = 'selected'
            elif not any(e['notes'] for e in m['events']):
                kind = 'rest'
            elif key in known:
                fid, kind = known[key], 'repeat'
            else:
                fid, kind = f'workshop-{tid}-{number}', 'new'
                role = material_kind(m, score['ticks_per_quarter'], index)
                workshop.append(dict(id=fid, track_id=tid, start_measure=number,
                                     end_measure=number, title=f"{track['name']} · такт {number}",
                                     role=role if role in ('chords','melody','riff') else 'phrase'))
                known[key] = fid
            coverage.append(dict(track_id=tid, measure=number, kind=kind, fragment_id=fid))
    return workshop, coverage


def written_analysis(score, fragments):
    results = analyze_fragments(score, fragments)
    tracks = {str(t['id']): t for t in score['tracks']}
    for f in fragments:
        result = results[f['id']]
        measures = tracks[f['track_id']]['measures'][f['start_measure']-1:f['end_measure']]
        events = [e for m in measures for e in m['events']]
        for row, event in zip(result['rhythm'], events, strict=True):
            if event['notes'] and all(n['type'] == 'tie' for n in event['notes']):
                row.update(attack=False, syncopation=False, tie_continuation=True)
    return results
