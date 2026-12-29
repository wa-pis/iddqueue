# Независимое ревью устаревшего PR #5 — 2026-12-29 UTC

Исходный PR `29bc0a317a887ac10c9240f8fc624606ef21fca5` предлагает
opentelemetry-api 1.45.0 → 1.45.2. При исследовании main@6d9f2da уже содержит
1.46.2. **Решение: сохранить 1.46.2 и весь актуальный main lock.** После
успешного PR #4 и main CI кандидат обновлён до main@4d120f1; конфликт старого
lock разрешён сохранением main. Весь lock/manifest/runtime/tests/workflows
сравнены и совпадают с base. Фактическая приёмка записывается отдельно в evidence.

## Решение по версиям

| Версия | Что проверено и почему сохраняется 1.46.2 |
| --- | --- |
| 1.45.0 | Старый baseline затронут двумя Moderate parsing advisories; возвращать его нельзя. |
| 1.45.1 | Устранён quadratic parsing tracestate и ограничена длина, исправлены type aliases. [Notes](https://github.com/open-telemetry/opentelemetry-python/releases/tag/v1.45.1). |
| 1.45.2 | Ограничен traceparent, устранена вторая parsing-проблема. Это исходная цель PR, уже перекрытая main. [Notes](https://github.com/open-telemetry/opentelemetry-python/releases/tag/v1.45.2). |
| 1.45.3 | В официальных release notes отдельные изменения API не перечислены. [Notes](https://github.com/open-telemetry/opentelemetry-python/releases/tag/v1.45.3). |
| 1.46.0 | Добавлен Python 3.15; стабилизирован публичный opentelemetry.logs, изменены экспериментальные Logs signatures/private internals. FastAPI 0.168.1 использует совместимый public bridge. [Notes](https://github.com/open-telemetry/opentelemetry-python/releases/tag/v1.46.0). |
| 1.46.1 | Восстановлены позиционные optional logger arguments. [Notes](https://github.com/open-telemetry/opentelemetry-python/releases/tag/v1.46.1). |
| 1.46.2 | Ограничено raw baggage scanning, уменьшены повторные warnings; восстановлены старые keyword arguments deprecated logger shim. [Notes](https://github.com/open-telemetry/opentelemetry-python/releases/tag/v1.46.2). |

Через настоящий PyPI проверены все семь точных releases: у каждой
Requires-Python >=3.10 и единственная dependency typing-extensions>=4.5.0.
Зафиксированная 4.16.0 удовлетворяет ограничению. Новых зависимостей нет,
releases и перечисленные artifacts не yanked. Python minimum проекта не меняется.
[Metadata 1.45.2](https://pypi.org/pypi/opentelemetry-api/1.45.2/json),
[metadata 1.46.2](https://pypi.org/pypi/opentelemetry-api/1.46.2/json).

Обе записи сохранённой 1.46.2 в main совпадают с PyPI filename/SHA256/size:

- opentelemetry_api-1.46.2-py3-none-any.whl: 66146 bytes,
  `fabde235081afc2c5a5203d5df75e15297720295c423a6258ac729b60d6ac15e`;
- opentelemetry_api-1.46.2.tar.gz: 86882 bytes,
  `8d740299afccbd592fce4e3b37cb48f5f4719ed1ace5415b6e5db9654725ad16`.

Это точечная проверка источников, не замена повторной сверки всего universal
lock/fresh resolver и audit нового кандидата. Фактические counts/hashes/commands кандидата
записаны в [evidence](evidence.md).

## Advisories и применимость

| Finding | Диапазон и решение |
| --- | --- |
| Moderate GHSA-xcq7-p3pf-p88h | Affected <=1.45.0, fixed 1.45.1; unbounded tracestate parsing. Сохранённая 1.46.2 содержит исправление. [Advisory](https://github.com/open-telemetry/opentelemetry-python/security/advisories/GHSA-xcq7-p3pf-p88h). |
| Moderate GHSA-mf5v-w3w3-f6cg / CVE-2026-126360 | Affected <=1.45.1, fixed 1.45.2; quadratic traceparent parsing. Сохранённая 1.46.2 содержит исправление. [Advisory](https://github.com/open-telemetry/opentelemetry-python/security/advisories/GHSA-mf5v-w3w3-f6cg). |
| GHSA-f5m9-jfrj-jjj7 | Относится к отдельному opentelemetry-propagator-jaeger <=1.44.0, fixed 1.45.0. Этого distribution в lock нет. Не приписывать API package исправление чужого Jaeger advisory. [Advisory](https://github.com/open-telemetry/opentelemetry-python/security/advisories/GHSA-f5m9-jfrj-jjj7). |

На проверенной [официальной странице](https://github.com/open-telemetry/opentelemetry-python/security/advisories)
опубликованы эти три advisories. Пустой vulnerabilities array PyPI для
1.45.2/1.46.2 не доказывает отсутствие всех уязвимостей. Baggage hardening
1.46.2 полезен сам по себе; ему не присваивается отсутствующий API CVE.

Проверка reverse dependency edge и кода показала: **Dramatiq 2.2.1 и ядро
IDDQueue OpenTelemetry не используют.** Пакет приходит от FastAPI 0.168.1
в conditional группе fastapi-example на Python >=3.11. SDK/exporters и
Jaeger propagator не устанавливаются. На Python 3.10 сохраняется профиль
брокера/SQLAlchemy без HTTP example, а не требование запуска OTel smoke.

FastAPI 0.168.1 уже имеет native telemetry. В examples/fastapi/app.py создан
FastAPI(lifespan=lifespan), без собственных providers/OTEL configuration.
Установленные исходники FastAPI подтверждают: native handler обходит telemetry
при unconfigured/no-op providers, tracing extraction включается при configured
provider. Auto-configure по умолчанию выключен, но может включиться через
FASTAPI_OTEL_AUTO_CONFIGURE или явную конфигурацию. Поэтому прежнее утверждение
«нет отдельной ASGI instrumentation» не распространяется на любое deployment
окружение и не заменяет сохранение patched API. Добавление telemetry/SDK требует
повторной оценки конфигурации и совместимых SDK/exporter версий.

Остаточные AnyIO/HTTPX/Platformdirs reports не изменяются этим PR; их разбор
сохранён в [неизменяемом ревью PR #7](https://github.com/wa-pis/iddqueue/blob/6d9f2dac1a15af354479d18384ba1476ee51e179/openspec/changes/archive/2026-12-29-review-dependabot-python-updates/review.md).
Новые ignores, исключения групп и подавление warnings не добавляются.

## Дополнительный API smoke

На новом venv315-pr5 кандидата (Python 3.15.3 / API 1.46.2) прошли valid W3C
extract/inject, rejection traceparent >512, attach/detach и asyncio context
isolation, no-op histogram/up-down-counter, public logs и legacy keyword shim.
DeprecationWarning shim и warning длинного header видимы, без suppression.
На Python 3.10 HTTP profile по-прежнему отсутствует; smoke ему не приписывается.

Команда одноразовой проверки:

```sh
PYTHONWARNINGS=default /path/to/venv315-pr5/bin/python \
  /private/tmp/iddqueue-pr45.WrFmh3/otel_smoke.py
```

Скрипт не использует БД, сеть, SDK или exporter. Это supplementary API smoke;
реальные endpoints/lifespan/cleanup проверяются существующими unit/func ASGI
tests. Полные gates и прочие фактические результаты — в [evidence](evidence.md).
Новая публичная поддержка произвольных telemetry providers не объявляется.
