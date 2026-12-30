## Context

Финальный main 8d3f63e содержит prepared 0.14.0; Tests 52733700864 (9/9),
Documentation 52733700975 и audit 52733739835 успешны именно на этом SHA.
Штатный publish.yml manual-only, environment pypi, OIDC и фиксированные
version/candidate/hashes; исторически он закреплён на 0.13.0.
См. proposal.md. Авторизация публикации дана пользователем отдельно.

## Goals / Non-Goals

**Goals:** связать проверенный candidate, подписанный tag, GitHub assets и
PyPI upload одной парой wheel/sdist, доказать установку из реального index.

**Non-Goals:** новый runtime/API/DDL, dependency upgrades, изменение matrix,
новая архитектура publisher, повторная публикация 0.13.0 или обход OIDC.

## Decisions

- Создать release-facing candidate: убрать prepared-only wording, обновить
  текущие install pins и сохранить исторические release notes. До upload
  доказательства честно отделяют candidate от фактической публикации.
  README входит в metadata artifacts: собрать заново после его правок,
  не переиспользовать hashes подготовки 0.14.0 как новые expected hashes.
- На новом собственном PG19 loopback:55448 и fresh venv 3.15/3.10 повторить
  exact locked Ruff/pytest, полный check_release.sh и audit54+2. Описать
  dirty local candidate точно; clean committed candidate подтверждается CI.
- Подписать и отправить candidate в main, дождаться Tests 9/9 и Docs exact
  SHA и совпадения build hashes. Затем подписать tag v0.14.0 этого SHA.
  Stable GitHub Release получает только exact wheel/sdist и SHA256SUMS.
- Скачать release assets в новый каталог, проверить target/tag и hashes.
  Отдельным commit закрепить штатный publisher на candidate и новых hashes;
  сохранить manual-only, read-only contents и id-token только publish job.
  Дождаться CI publisher commit до единственного dispatch на main.
- Перед upload заново проверить PyPI version/files. При неопределённом
  результате workflow сначала прочитать registry и logs; не запускать
  повторный upload уже существующей immutable версии.
- После OIDC success сверить обе PyPI file digests и скачанные bytes с
  GitHub/local. В fresh environments вне checkout выполнить index install
  0.14.0, pip check, metadata/CLI/import/SQL/license, quickstart и async recipe
  на том же собственном PG. Только затем записать published evidence,
  обновить текущий статус/docs/roadmap/config и архивировать change.
- Публикация исполняет существующие specs: skip_specs=true, без фиктивных
  delta. Final documentation closeout получает отдельный CI, без ретега.

## Risks / Trade-offs

- PyPI version immutable → проверить version до upload, не пересобирать
  файлы между GitHub/PyPI и не повторять upload при неизвестном исходе.
- Tag указывает не на проверенный commit → exact SHA, signed tag verification,
  remote readback и фактический tag CI.
- Dependency/install index drift → реальные fresh installs, без fallback
  на editable/local wheel и без ignore advisories.
- Тесты разрушают storage → отдельный собственный PGDATA, marker/witness,
  свежая проверка role/port/path/clients перед cleanup только своего PG.
- Обновлённая документация не доказывает upload → evidence содержит
  отдельные фактические local/CI/GitHub/OIDC/PyPI результаты.

## Migration Plan

Из 0.13.0 DDL не требуется. Сохранить Results migration notes: UUID string
в exception.message/args[0], положительный blocking timeout и block=False
для snapshot. Согласованно обновить participants и сохранить идемпотентность.
Откат у потребителя — pin 0.13.0 с учётом прежнего поведения Results; tag и
PyPI files опубликованной 0.14.0 не изменяются и не перезаписываются.
