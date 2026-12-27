# Промпты Guitar Lab

## Актуальные инструкции генератора

Короткие файлы в [generation](generation/) — дополнения к полным педагогическим инструкциям. Оркестратор соединяет общую часть, инструкцию этапа, соответствующий полный промпт и схему ответа. Формат JSON Schema имеет приоритет над старыми форматами вывода.

| Этап | Общая часть | Педагогический источник |
| --- | --- | --- |
| Выбор, Explore, Practice | [pedagogy](generation/pedagogy.md) | [Guitar Tutor](guitar-tutor.md) |
| Ear | [pedagogy](generation/pedagogy.md) | [Ear Teacher](ear-teacher.md) |
| Improvisation | [pedagogy](generation/pedagogy.md) | [Improvisation Mentor](improvisation-mentor.md) |

Точные дополнения этапов находятся в `generation/selection.md`, `explore.md`, `ear.md`, `practice.md` и `improvisation.md`. Составление выполняет `backend/src/guitar_lab/generation/orchestrator.py`. Изменение любого подключённого текста инвалидирует соответствующие checkpoints.

Ear Teacher содержит извлечённые без сокращения разделы 15–16 исходной спецификации. Отдельный более длинный самостоятельный system prompt в доступных вложениях не найден. Полный текст исходной спецификации сохранён ниже. Guitar Tutor и Improvisation Mentor сохранены отдельными файлами. [Improvisation Tutor](../archive/prompts/improvisation-tutor.md) — более ранний полный промпт эксперимента, сохранённый для сравнения. Новый генератор использует Mentor.

## Исходные спецификации интерфейса

Полные документы сохранены в [specifications](specifications/). Это задания на разработку интерфейса, они не передаются модели целиком.

- [Explore — Composition Map & Curriculum](specifications/explore-composition-map-curriculum.md)
- [Explore — Complete Guitar Arrangement Map](specifications/explore-complete-guitar-map.md)
- [Explore — Timeline & Audio Player Visual Polish](specifications/explore-timeline-audio-polish.md)
- [Ear — Guided Learning by Ear](specifications/ear-guided-learning.md)
- [Ear — Fretboard Snapshots & Gentle Music Theory](specifications/ear-fretboard-theory.md)
- [Ear — UX Redesign](specifications/ear-ux-redesign.md)
- [Ear — Right Hand and Local Fretboard](specifications/ear-right-hand-and-local-fretboard.md)
- [Practice — UX Redesign](specifications/practice-ux-redesign.md)
- [Improvisation — Workshop](specifications/improvisation-workshop.md)
- [Improvisation — Unlearned Material](specifications/improvisation-unlearned-material.md)
- [Improvisation — Riff Experiment](specifications/improvisation-riff-experiment.md)

Предыдущие версии и результаты находятся в [архиве](../archive/README.md).
