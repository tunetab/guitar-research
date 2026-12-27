import {describe, expect, it, vi} from 'vitest';
import {renderToStaticMarkup} from 'react-dom/server';
import {PlaybackControls, formatPlaybackTime} from './PlaybackControls';
import {FragmentAudioPlayer} from './FragmentAudioPlayer';
import {buildFragmentLesson} from './fragmentLesson';

describe('shared playback controls', () => {
  it('formats finite times and handles invalid values', () => {
    expect(formatPlaybackTime(125.9)).toBe('2:05');
    expect(formatPlaybackTime(-1)).toBe('0:00');
    expect(formatPlaybackTime(Infinity)).toBe('0:00');
  });

  it('clamps progress and exposes accessible transport options', () => {
    const html = renderToStaticMarkup(<PlaybackControls playing position={80} duration={60}
      onToggle={vi.fn()} onSeek={vi.fn()} loop onLoop={vi.fn()} speed={1.5} onSpeed={vi.fn()}/>);
    expect(html).toContain('aria-label="Пауза"');
    expect(html).toContain('aria-valuetext="1:00"');
    expect(html).toContain('value="60"');
    expect(html).toContain('aria-pressed="true"');
    expect(html).toContain('value="1.5" selected=""');
  });

  it('disables seeking without a duration or callback', () => {
    const html = renderToStaticMarkup(<PlaybackControls playing={false} position={NaN} duration={0} onToggle={vi.fn()}/>);
    expect(html).toContain('aria-label="Воспроизвести"');
    expect(html).toMatch(/<input[^>]*disabled=""/);
    expect(html).not.toContain('Скорость воспроизведения');
  });
});

describe('fragment audio player', () => {
  it('starts in synth mode and explains unavailable original audio', () => {
    const fragment = buildFragmentLesson({
      id:'test', label:'Test', source_track_id:'2', source_track_name:'Guitar',
      measure_start:1, measure_end:1, tempo_bpm:80, ticks_per_quarter:960,
      selection_evidence:'Demo', events_truncated:false, events:[]
    });
    const html = renderToStaticMarkup(<FragmentAudioPlayer fragment={fragment} originalAvailable={false}/>);
    expect(html).toMatch(/<button[^>]*aria-pressed="false"[^>]*disabled=""[^>]*>Оригинал/);
    expect(html).toContain('aria-pressed="true">Синтез по табам');
    expect(html).toContain('Оригинал пока недоступен');
    expect(html).toMatch(/<button(?=[^>]*aria-label="Воспроизвести")(?=[^>]*disabled="")[^>]*>/);
  });
});
