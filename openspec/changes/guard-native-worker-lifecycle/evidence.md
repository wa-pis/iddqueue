# Native worker lifecycle — проверка 2026-12-31

## Исходное состояние

Чистый main `7a4d84083e2553efe1da145c8f02b17edfa28a44`; fetch подтвердил тот же
origin/main. Пользователь запросил регрессии SIGTERM/SIGHUP, проверки/CI и
отдельный commit/push main, без нового релиза.

Прочитаны AGENTS/config/roadmap, postgres-broker и maintenance/middleware
specs, архив document-graceful-worker-lifecycle, текущие worker fixtures,
actor/middleware tests и установленный Dramatiq cli/worker source.
Существующий native lifecycle не меняется: `skip_specs: true`, новых deltas
нет. Старый PG14 probe остаётся историей, а не новым test execution.

Независимый scope review подтвердил пробел покрытия: shutdown_probe использует
notify_shutdown, а обычная активная задача и полная смена worker не закреплены
совместным regression check. WorkerManager.stop допускает SIGKILL fallback;
в новых tests graceful result требует самостоятельного wait/exit0.

## Изолированная среда

Новый taskroot `/private/tmp/iddqueue-lifecycle.nwju6r8j`, fresh PostgreSQL 19.0
на loopback `127.0.0.1:55450`, новый PGDATA и уникальная роль. Перед initdb порт
проверен bind; guard сверяет точные path/host/port/role, own marker/token,
dramatiq.queue/functest.witness и отсутствие чужих клиентов. Чужие экземпляры
и старые PGDATA не использовались.

Fresh venv Python3.15.3/3.10.19, uv0.14.0; initial locked sync offline из кеша,
не fresh dependency resolution. Private env очищен от внешних PG/UV/PIP/
IDDQUEUE/PYTEST/application overrides. Fresh guard до тестов прошёл: 0 других
клиентов. Native signal tests будут выполняться последовательно.

## Совместимость и приёмка

55 version-controlled source/spec/workflow/package files побайтово сохранены
от base, включая runtime, SQL, manifest/lock, LICENSE/credits, версию0.14.0,
publisher и девять CI сочетаний. Lock SHA256:
`ed672200e57ea950c5f79e0abed115a1c13cf0257cb15f37daf27750998c5ce5`.
Existing test helper defaults 4 processes / 2 threads сохранены.

## Реализация и независимое review

Добавлены child-only lifecycle_actors и два tests в test_worker_lifecycle;
WorkerManager получил только opt-in processes/threads/logfilename с прежними
4/2 defaults. Parent использует raw Message и отдельный backend, не импортирует
child module и не меняет global broker. Child создаёт owned pool из PG* с
уникальным application_name; actor commits started/PID перед двух-int gate.

Первый targeted315: **2 passed за 10.31s**. SQL/log/process predicates проверяют
started → processed signal старого PID → release; фиксированного actor sleep
нет. HUP доказывает настоящий prefetch через consumed backlog, сохраняет его
результат и проверяет новый PID отдельной задачей после нового ready. Backlog
не обязан исполниться новым worker: signal и остановка threads не атомарны.

Независимый read-only review: findings нет. Успех требует result marker/PID,
done, exit0, отсутствия own sessions/process group и доступных message locks
до аварийного cleanup. Gate отпускается первым в finally, bounded SIGKILL
убирает только own process group при ошибке, включая умерший supervisor с
живыми детьми. Ruff iddqueue/tests и новых файлов, docs links/MkDocs strict и
diff check прошли; полная приёмка отдельно ниже.

## Повторяемость и отрицательный контроль

Все шесть targeted runs green, по два tests в каждом:

| Python | Повтор 1 | Повтор 2 | Повтор 3 |
| --- | --- | --- | --- |
| 3.15.3 | 10.31s | 10.20s | 9.91s |
| 3.10.19 | 10.55s | 9.87s | 9.95s |

Private parent-only pytest plugin сначала вызвал настоящий get_result, затем
только для lifecycle_probe поднял ResultMissing. Negative run ожидаемо:
1 failed за0.37s, в result() при чтении результата. Locals содержали настоящий
правильный marker/PID до инъекции; это проверка чувствительности regression,
не найденный runtime-дефект. Repository tests/runtime не менялись. Fresh
postguard прошёл: 0 других клиентов. Logs/reports и negative plugin сохранены
в taskroot; аварийная уборка не засчитывалась за successful graceful path.

Proposal/design/tasks подготовлены, strict change validation и all20/0 прошли.
## Полная локальная приёмка

| Проверка | Python3.15.3 / PG19 | Python3.10.19 / PG19 |
| --- | --- | --- |
| uv lock --check и exact locked Ruff | exit0 | exit0 |
| Exact locked pytest AGENTS | 268 passed, 76.32s | 264 passed, 68.82s |
| Полный release gate | 268 passed, 72.39s; gate86.37s | 264 passed, 69.26s; gate83.63s |
| Чистые wheel profiles | base/monitoring/sqlalchemy | base/monitoring/sqlalchemy |

Команды последовательно выполнены на каждом fresh venv с own PostgreSQL:

```sh
uv lock --check
uv run --locked --extra binary --extra monitoring --group fastapi-example --group docs ruff check iddqueue tests/unit tests/func
uv run --locked --extra binary --extra monitoring --group fastapi-example --group docs pytest tests/unit tests/func
uv run --no-sync sh scripts/check_release.sh
```

Оба gates включали locked sync, pip check, расширенный Ruff, async transaction/
actor recipe, docs links/MkDocs strict, OpenSpec20/0, uv build, LICENSE,
семь SQL resources, metadata/CLI0.14.0 и installed quickstart result5.
`python scripts/audit_dependencies.py` на315 выполнил native
`uv audit --locked --output-format json` для54 registry records и отдельный
audit uv/uv_build для2 tools; vulnerabilities/adverse statuses 0/0 в обоих
scopes. Native warnings сохранены; ignores нет.

`verification-summary.json` фиксирует девять commands/reports exit0,
initial/final tracked snapshots и lock SHA, а также одинаковые SHA256 всех
трёх test files до/после проверок, включая новые untracked files. Copies
artifacts315/310 побайтово совпадают. Fresh post-all guard: 0 других клиентов;
собственный PostgreSQL пока оставлен для контролируемого cleanup.

| Source artifact | SHA256 |
| --- | --- |
| iddqueue-0.14.0-py3-none-any.whl | `9d96dcb767c693133f6b925a27fbaf62cab579f04f325b5395a493a266e44161` |
| iddqueue-0.14.0.tar.gz | `09c8c8cdaa54e3bed9e4cdf772698eef2c6bbcc81b523a8cb695df8b1d636977` |

Это прежние Unreleased source bytes на main после listener fix, а не
published0.14.0 artifacts. Runtime/package files не менялись. Read-only
GitHub/PyPI JSON и remote peeled tag отдельно подтвердили published0.14.0
на ab5ed15 и прежние hashes e65822b6…/4a196508…; yanked=false.

## Remote CI и завершение

Exact-SHA feature CI ещё не выполнен; фактические результаты будут записаны
после push. Очередь или подготовленный workflow не считаются success.
Новый tag, GitHub Release, PyPI upload и publisher dispatch не выполняются.
