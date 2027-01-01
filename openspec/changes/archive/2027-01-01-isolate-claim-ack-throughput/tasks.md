## 1. Контроль причинности

- [x] 1.1 Добавить bounded dedicated control benchmark с reuse старых helpers, фазовыми timestamps/statistics и order digest; unit guards/paired calculation/phase controls и smoke подтверждают корректность/cleanup.
- [x] 1.2 Выполнить raw/raw-warm/checkpoint/warm непрерывные серии по5AB/BA pairs с excluded warmups и counterbalanced повторением, отдельно phase diagnostics; raw JSON/counters/paired medians/ranges позволяют проверить механизм без отбора samples.
- [x] 1.3 Независимо сопоставить intervention и counters с заранее заданным causal критерием; зафиксировать подтверждённый источник либо пределы вывода и выполнить дополнительные заранее описанные контроли при неразрешённом механизме.

## 2. Исправление и совместимость

- [x] 2.1 Устранить подтверждённую runtime регрессию минимальным совместимым изменением с RED/GREEN и повтором A/B; если дефект в методе, закрепить исправленный контроль unit регрессиями и явно подтвердить неизменность runtime.
- [x] 2.2 Обновить performance docs/roadmap/CHANGELOG при runtime изменении и OpenSpec evidence по actual results; независимое review/сверка raw/docs links/MkDocs strict исключают устаревшие pending и необоснованную причинность.

## 3. Проверки и завершение

- [x] 3.1 Пройти точные AGENTS lock/Ruff/pytest и оба full release gates315/310 на своём PG19, build/LICENSE/шесть wheel profiles; recorded reports exit0, audit/OpenSpec strict passed.
- [x] 3.2 Создать отдельный signed feature commit и обычный push main; дождаться actual9/9CI/Docs/audit exact SHA с проверкой полных logs/counts/hashes.
- [x] 3.3 Guard-cleanup только собственного PG, проверить published0.14.0 unchanged, зафиксировать evidence и подготовить archive/docs closeout без нового release/tag/upload; выполнение подтверждено guard/report.

После восьми фактически выполненных tasks — archive и docs closeout с relevant
checks; его final actualCI проверяется после push, не отмечается заранее.
