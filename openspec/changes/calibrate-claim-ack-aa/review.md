# Независимое ревью до больших замеров

## Метод

До данных отдельно проверены prospective protocol и критерий. Приняты
raw/warm, соседние arms и перемежение сравнений внутри blocks,144 primary
и72 diagnostics. Block499 — primary; повторные данные одного host не названы
независимой популяционной выборкой. A/A envelope — только наблюдавшийся finite
разброс; отрицательный результат не доказывает эквивалентность.

## Реализация

Frozen wrapper SHA256:
`b81f72c762de1bd8021e0de6870411012be95b0d3684d9aae0360f879b2dba2a`.
Root прочитал весь wrapper и unit cases; второй reviewer независимо подтвердил
actual SQL mapping, сохранение B/A при reverse, отсутствие новых операций
внутри существующего primary timer, разделение relation/WAL/generation,
owner/marker/alone cleanup и сохранение attempted/failed samples. Blockers нет.

До данных исправлено доверие offline сводки к status/pairs: теперь проверяются
полный declared schedule, full fixture, durable counts, source/runtime/settings,
включая per-child provenance и cross-run ordered traces. Некорректная schema
отклоняется controlled ValueError. Это дефекты нового инструмента измерения,
не подтверждённая регрессия брокера. Замечания Ruff устранены без ignores.

76 независимых unit cases passed на315(0.20s) и310(0.26s); Ruff нового script
и tests passed. Fixture запрещает настоящий connect; semantic expectations
не строятся scheduler инструмента. SHA unit:
`e8d44ec56d329c832e7cff0dcc961527f5ec8d67731f1c88689ddcf38f0113c6`.
Проверены schedule/mapping/delegation, opt-in/bounds/no-overwrite/broken symlink,
pairing/order/warmups, оба envelope и threshold±5%, primary endpoint и strict
full reports/provenance negatives. Старые helpers/runtime остаются неизменными.

## Ограничения

Никакая корреляция wall с WAL time не объявляется causal mediation. Cumulative
stats имеют lag и observation overhead. Большие серии, общий release gate и
actual CI оцениваются отдельно по фактическим результатам в evidence.md.
