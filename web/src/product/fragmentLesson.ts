import type {ScoreEvent, ScoreFragment} from './fragmentTypes';
/** Teaching text derived only from the selected, user-supplied score events.
 * Pitch/rhythm facts describe the score; suggestions are explicitly educational.
 */
export interface TeachingNote { string: number; fret: number; midi: number; techniques?: string[]; dead?: boolean }
export interface TeachingEvent { notes: TeachingNote[]; durationBeats?: number; startBeats?: number }
export interface TeachingFragment { events: TeachingEvent[]; title?: string }
export interface FragmentLesson {
  summary: string;
  hints: { label: string; text: string }[];
  solution: string;
  fingering: string;
  techniques: { name: string; sourceFact: string; practice: string }[];
  practice: { goal: string; steps: string[]; completeWhen: string };
  improvisation: { constraint: string; prompt: string; success: string };
  sourceFacts: string[];
  limitations: string[];
}
const pitchNames = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'];
export function teachingPitch(midi: number): string {
  return `${pitchNames[((midi % 12) + 12) % 12]}${Math.floor(midi / 12) - 1}`;
}
const position = (n: TeachingNote) => `${teachingPitch(n.midi)}: струна ${n.string}, ${n.fret === 0 ? 'открытая' : `лад ${n.fret}`}`;
const intervalNames = ['повтор высоты', 'малая секунда', 'большая секунда', 'малая терция', 'большая терция', 'чистая кварта', 'тритон', 'чистая квинта', 'малая секста', 'большая секста', 'малая септима', 'большая септима', 'октава'];
function distance(a: number, b: number): string {
  const semitones = Math.abs(b - a);
  return `${intervalNames[semitones] ?? `${semitones} полутонов`}${b === a ? '' : b > a ? ' вверх' : ' вниз'}`;
}
const techniqueAdvice: Record<string, string> = {
  ghostNote: 'Сначала извлеки ясную основную высоту, затем сравни более мягкую атаку. Пометка сама по себе не определяет способ приглушения.',
  bend: 'Сначала сыграй основную высоту без подтяжки. Исследуй движение отдельно, без боли; эта подсказка не устанавливает целевую высоту bend.',
  slides: 'Сначала проверь исходный лад. Выполняй скольжение только к указанной в источнике цели; если цель не показана, разучи исходную ноту отдельно.',
  hammer: 'Сравни две ясные атаки с легато. Связь между нотами проверяй по исходным событиям, а не по одному наличию пометки.',
  palmMute: 'Положи край ладони у бриджа и сравни короткий и открытый звук; начни с лёгкого контакта.',
  vibrato: 'Сначала удержи высоту ровно. Добавляй небольшое свободное движение без ускорения пульса.',
  staccato: 'После атаки останови звук, сохранив счёт до следующего события.',
  letRing: 'Дай ноте продолжиться и отдельно проверь, какие соседние струны должны молчать.',
};
export function deriveFragmentTeaching(fragment: TeachingFragment): FragmentLesson {
  const sounding = fragment.events.map(e => ({...e, notes: e.notes.filter(n => !n.dead)})).filter(e => e.notes.length > 0);
  const allNotes = sounding.flatMap(e => e.notes);
  if (!allNotes.length) return {
    summary: 'В выбранном фрагменте нет звучащих нот.', hints: [], solution: 'Выбери фрагмент со звучащими нотами.', fingering: 'Аппликатура для пауз не требуется.', techniques: [],
    practice: { goal: 'Сохранить пульс в паузе.', steps: ['Считай доли выбранного фрагмента без игры.'], completeWhen: 'Счёт продолжается без остановки.' },
    improvisation: { constraint: 'Сохрани длительность паузы.', prompt: 'Сначала услышь тишину и её границы.', success: 'Ты входишь после паузы в выбранный счёт.' }, sourceFacts: ['В выбранных событиях нет нот.'], limitations: ['Самооценка: приложение не анализирует твоё исполнение.'],
  };
  const first = sounding[0];
  const firstLow = [...first.notes].sort((a, b) => a.midi - b.midi)[0];
  const next = sounding[1];
  const nextLow = next ? [...next.notes].sort((a, b) => a.midi - b.midi)[0] : undefined;
  const unique = [...new Map(allNotes.map(n => [`${n.string}:${n.fret}`, n])).values()];
  const fretted = unique.filter(n => n.fret > 0).map(n => n.fret);
  const range = fretted.length ? `${Math.min(...fretted)}–${Math.max(...fretted)} ладов` : 'открытые струны';
  const firstDescription = first.notes.length > 1 ? `Первое созвучие: нот ${first.notes.length}. Нижняя — ${teachingPitch(firstLow.midi)}.` : `Первая звучащая высота — ${teachingPitch(firstLow.midi)}.`;
  const motion = nextLow ? `Между нижними нотами первых двух звучащих событий: ${distance(firstLow.midi, nextLow.midi)}. Это сравнение нижнего голоса, а не всех нот созвучия.` : 'Здесь одно звучащее событие. Сравни его ноты одновременно и по отдельности.';
  const techniqueNames = [...new Set(allNotes.flatMap(n => n.techniques ?? []))];
  return {
    summary: `${sounding.length} звучащих событий; ${unique.length} позиций на струнах. ${firstDescription}`,
    hints: [
      { label: 'Начало', text: firstDescription },
      { label: 'Движение', text: motion },
      { label: 'Область грифа', text: `Используются струны ${[...new Set(allNotes.map(n => n.string))].sort().join(', ')}; ${range}.` },
      { label: 'Ритм', text: 'Следи за курсором событий: ноты одного события звучат вместе, пустое событие — пауза. Проговори счёт до игры.' },
    ],
    solution: fragment.events.map((e, i) => `${i + 1}: ${e.notes.length ? e.notes.map(n => n.dead ? `×: приглушённая атака, струна ${n.string}; высота не задана` : position(n)).join(' + ') : 'пауза / без новой атаки'}`).join('; '),
    fingering: `Учебный совет: сначала найди ${range}, затем проверь каждый переход отдельно. Открытые струны не зажимай; при широкой растяжке смести руку. Пальцы исполнителя по этим данным не установлены.`,
    techniques: techniqueNames.map(name => ({ name, sourceFact: `Пометка ${name} присутствует у выбранных нот GP3.`, practice: techniqueAdvice[name] ?? 'Разучи основные высоты отдельно. Эта пометка не заменяет подробную проверку артикуляции в источнике.' })),
    practice: {
      goal: 'Сохранить последовательность событий, одновременность нот и паузы выбранного фрагмента.',
      steps: ['Прослушай выбранный фрагмент и проговори счёт, не играя.', `Найди первое событие: ${first.notes.map(position).join(' + ')}. Извлеки его без лишнего звона.`, 'Замедли воспроизведение и сыграй события по порядку. Созвучия не превращай в перебор; паузы считай.', 'Сделай два свободных прохода в одном удобном темпе, затем немного увеличь скорость. При напряжении вернись к предыдущей.'],
      completeWhen: 'Два прохода сохраняют порядок, паузы и чистоту. Проверка слухом и самостоятельно; микрофон не оценивает ответ.',
    },
    improvisation: {
      constraint: `Используй только высоты выбранного фрагмента: ${[...new Set(allNotes.map(n => teachingPitch(n.midi)))].join(', ')}.`,
      prompt: 'Сначала повтори исходный фрагмент. Затем замени последнее звучащее событие первым, сохранив его место и длительность; остальной ритм и паузы оставь прежними. Сравни исходное и новое окончание. Это учебная вариация, а не исходная запись.',
      success: 'Ты повторяешь свой вариант дважды и называешь конкретное изменение; остальные детали остаются узнаваемыми.',
    },
    sourceFacts: [firstDescription, motion, `Пометки выбранных нот: ${techniqueNames.join(', ') || 'нет'}.`],
    limitations: ['Факты относятся к выбранным событиям GP3. Пальцы, упражнения и критерии — учебные рекомендации.', 'Нотная синтезированная модель не подтверждает тембр и манеру исполнения в аудиозаписи.'],
  };
}


export interface RawCatalogFragment {
  id: string; label: string; role?: string;
  source_track_id: string; source_track_name: string;
  measure_start: number; measure_end: number;
  tempo_bpm: number; ticks_per_quarter: number; duration_ticks?: number; measure_duration_ticks?: number;
  selection_evidence: string;
  events_truncated: boolean; event_limit?: number;
  events: { measure: number; voice: number; beat_index: number; start_tick: number; duration_ticks: number; string: number; fret: number; midi: number; type?: string; techniques: string[] }[];
  accompaniment?: {source_track_id: string; percussion: boolean; events: RawCatalogFragment['events']}[];
  audio_bounds?: {start_seconds: number; end_seconds: number} | null;
  measure_bounds?: {measure:number;start:number;end:number}[];
}
/** Convert private GP3-derived catalog facts into the shared interactive lesson. */
export function buildFragmentLesson(raw: RawCatalogFragment): ScoreFragment {
  const warnings: string[] = [];
  function convert(notes: RawCatalogFragment['events'], sourceEnd?: number, percussion = false, voice:'rhythm'|'lead'|'bass'='rhythm'): ScoreEvent[] {
    const groups = new Map<string, ScoreEvent>();
    const previous = new Map<string, ScoreEvent['notes'][number] & {onset: number}>();
    for (const n of [...notes].sort((a, b) => a.start_tick - b.start_tick)) {
      if (![n.start_tick, n.duration_ticks, n.midi, n.string, n.fret].every(Number.isFinite) || n.start_tick < 0 || n.duration_ticks <= 0) {
        throw new Error('Invalid source score event');
      }
      const stringKey = `${n.voice}:${n.string}`;
      if (n.type === 'tie') {
        const prior = previous.get(stringKey);
        if (prior && !prior.dead && prior.midi === n.midi) prior.durationTicks = Math.max(prior.durationTicks ?? 0, n.start_tick + n.duration_ticks - prior.onset);
        else warnings.push('Входящая лига без исходной ноты в выдержке пропущена; её высота не переатакуется.');
        continue;
      }
      const key = `${n.measure}:${n.voice}:${n.beat_index}`;
      if (!groups.has(key)) groups.set(key, { tick: n.start_tick, duration: n.duration_ticks, notes: [] });
      const note = { string: n.string, fret: n.fret, midi: percussion ? n.fret : n.midi, note: n.type === 'dead' ? '×' : percussion ? `GM ${n.fret}` : teachingPitch(n.midi), techniques: n.techniques, dead: n.type === 'dead', percussion, voice, durationTicks: n.duration_ticks, onset: n.start_tick };
      groups.get(key)!.notes.push(note);
      previous.set(stringKey, note);
    }
    const result: ScoreEvent[] = [];
    let end = 0;
    for (const event of [...groups.values()].sort((a, b) => a.tick - b.tick)) {
      if (event.tick > end) result.push({ tick: end, duration: event.tick - end, notes: [] });
      result.push(event);
      end = Math.max(end, event.tick + event.duration, ...event.notes.map(n => event.tick + (n.durationTicks ?? event.duration)));
    }
    if (sourceEnd !== undefined && sourceEnd > end) result.push({ tick: end, duration: sourceEnd - end, notes: [] });
    return result;
  }
  const sourceEnd = raw.duration_ticks ?? raw.measure_duration_ticks;
  const withRests = convert(raw.events, sourceEnd, false, raw.source_track_id==='3'?'lead':'rhythm');
  const events = withRests.filter(e => e.notes.length > 0);
  const accompanimentEvents = (raw.accompaniment ?? [])
    .filter(t => !t.percussion && t.source_track_id !== raw.source_track_id)
    .flatMap(t => convert(t.events, undefined, false, t.source_track_id==='3'?'lead':t.source_track_id==='1'?'bass':'rhythm'));
  const deadCount = raw.events.filter(n => n.type === 'dead').length;
  const teaching = deriveFragmentTeaching({ events: withRests });
  const titles: Record<string, string> = { riff: 'Рифф · ритм-гитара', rhythm: 'Ритм-гитара · аккорды', 'solo-a': 'Соло-гитара · фраза A', 'solo-b': 'Соло-гитара · фраза B' };
  const title = titles[raw.id] ?? raw.label;
  return {
    id: raw.id, title,
    source: `Предоставленный GP3 · ${raw.source_track_name} · записанный такт ${raw.measure_start}${raw.measure_end === raw.measure_start ? '' : `–${raw.measure_end}`}`,
    description: `${teaching.summary} ${deadCount ? `Знак × обозначает приглушённую атаку без заданной высоты (${deadCount}).` : ''} ${raw.events_truncated ? `Выдержка ограничена ${raw.event_limit ?? raw.events.length} нотами и может закончиться внутри созвучия или фразы.` : 'События извлечены из выбранного участка партитуры.'} Роль фрагмента — учебная интерпретация; разделы записи не подтверждены.`,
    notes: events.flatMap(e => e.notes).filter(n => !n.dead),
    hints: teaching.hints, solution: withRests.map((e, i) => `${i + 1}: ${e.notes.length ? e.notes.map(n => n.dead ? `×: приглушённая атака, струна ${n.string}; высота не задана` : position(n)).join(' + ') : 'пауза / без новой атаки'}`).join('; '), fingering: teaching.fingering,
    techniques: teaching.techniques, practice: teaching.practice, improvisation: teaching.improvisation,
    jamPromptId: 'space-dialogue', events: withRests, accompanimentEvents, durationTicks: sourceEnd,
    bpm: raw.tempo_bpm, ticksPerQuarter: raw.ticks_per_quarter,
    trackId: raw.source_track_id, measureStart: raw.measure_start, measureEnd: raw.measure_end,
    audioStart: raw.audio_bounds?.start_seconds ?? null, audioEnd: raw.audio_bounds?.end_seconds ?? null,
    evidence: `${raw.selection_evidence} ${deadCount ? `Приглушённых атак: ${deadCount}; высота у них не устанавливается.` : ''} ${[...new Set(warnings)].join(' ')} Привязка событий к секундам аудио не подтверждена.`,
  };
}
