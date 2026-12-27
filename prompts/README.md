# Промпты генерации

- [Guitar Tutor](guitar-tutor.md) — существующий промпт преподавателя.
- [Improvisation Tutor](improvisation-tutor.md) — исходный промпт музыкального агента для экспериментального анализа всей композиции и подготовки педагогических рекомендаций.

Для прогона Improvisation передавайте полный GP3, доступный MP3 или результаты его инструментального анализа, музыкальный контекст и каталог выбранных фрагментов Ear/Practice. Проверяйте фактическую доступность источников и отмечайте неподтверждённые выводы. Промпт пока не подключён к production-пайплайну.

Пример результата — [экспериментальный отчёт](../research/experiments/living-loving-maid-improvisation.md).

## Ear и спецификации интерфейса

- [Ear Teacher](ear-teacher.md) — исходные инструкции из разделов 15–16 спецификации.
- [explore-composition-map-curriculum](specifications/explore-composition-map-curriculum.md) — оригинал вложения.
- [explore-complete-guitar-map](specifications/explore-complete-guitar-map.md) — оригинал вложения.
- [explore-timeline-audio-polish](specifications/explore-timeline-audio-polish.md) — оригинал вложения.
- [ear-guided-learning](specifications/ear-guided-learning.md) — оригинал вложения.
- [ear-fretboard-theory](specifications/ear-fretboard-theory.md) — оригинал вложения.
- [ear-ux-redesign](specifications/ear-ux-redesign.md) — оригинал вложения.
- [practice-ux-redesign](specifications/practice-ux-redesign.md) — оригинал вложения.
- [ear-right-hand-and-local-fretboard](specifications/ear-right-hand-and-local-fretboard.md) — оригинал вложения.

## Эксперименты Improvisation

- [Разбор и вариации риффа](specifications/improvisation-riff-experiment.md) — исходное задание на эксперимент.
- [Генератор артефактов](../research/experiments/generate_riff_experiment.py) — локальное извлечение событий, редактирование и синтез. Результаты сохраняются в `workspace/living-loving-maid/runs/improvisation-riff-experiment/`.
- [Improvisation Mentor](improvisation-mentor.md) — актуальный системный промпт для экспериментального анализа. [Предыдущая версия](archive/improvisation-mentor-v1.md).
- [Творческая мастерская Improvisation](specifications/improvisation-workshop.md) — спецификация интерфейса и подготовки анализа.
- [Самостоятельное освоение материала](specifications/improvisation-unlearned-material.md) — актуальная спецификация Improvisation с приоритетом непроработанных блоков.

Эксперимент с новым промптом — [полный разбор Living Loving Maid](../research/experiments/living-loving-maid-improvisation-mentor-v2.md). Результат ожидает педагогического ревью.
