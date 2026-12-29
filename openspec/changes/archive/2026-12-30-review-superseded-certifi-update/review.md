# Независимое ревью Certifi / PR #4 — 2026-12-29

**Решение: исходное обновление уже поглощено main; сохранить Certifi 2026.11.20.**
PR e61070b1 предлагал 2026.7.22 → 2026.10.18. Main 6d9f2da содержит более
новую 2026.11.20. Конфликт uv.lock разрешён сохранением всего lock main.
Version/revision/edges/markers не откатываются. Diff к main содержит только
review/docs; это не новый dependency bump.

## Версии и источники

| Версия | Изменение и решение |
| --- | --- |
| 2026.7.22 | Уязвима к Critical CVE-2026-144304 / GHSA-6q48-6c7w-9gw2: скомпрометированные intermediate keys emSign ECC Root CA G3 создают риск MITM при наличии сетевой позиции. Не возвращать. |
| 2026.10.18 | Удалены четыре emSign roots, bundle 121 → 117; исходное исправление advisory, заменённое последующими версиями. |
| 2026.10.19 | Восстановлены три незатронутых emSign roots, 117 → 120. Upstream рекомендует 10.19+; фиксация ровно 10.18 ухудшит TLS compatibility. |
| 2026.10.23 | Удалены emSign ECC Root CA C3 и emSign Root CA C1, 120 → 118. |
| **2026.11.20** | Удалены Buypass Class 2/3, Certigna, QuoVadis 1 G3/3 G3, 118 → 113. Security fix и последующие trust decisions сохранены. Оставить main version. |

[Upstream advisory](https://github.com/certifi/python-certifi/security/advisories/GHSA-6q48-6c7w-9gw2),
[reviewed range и рекомендация 10.19+](https://github.com/advisories/GHSA-6q48-6c7w-9gw2),
[восстановление roots](https://github.com/certifi/python-certifi/commit/662df63d7906df66f1f07c0751a3dfe9da14d914),
[изменения 11.20](https://github.com/certifi/python-certifi/commit/bf6a4859116b0cba96673893e394298bbe529b1f),
[полный diff](https://github.com/certifi/python-certifi/compare/2026.07.22...2026.11.20).
Старый Git tag — 2026.07.22, PyPI нормализует его в 2026.7.22.

Все пять точных PyPI metadata требуют Python >=3.7, без Requires-Dist:
[10.18](https://pypi.org/pypi/certifi/2026.10.18/json),
[11.20](https://pypi.org/pypi/certifi/2026.11.20/json).
Wheel/sdist обеих версий сверены с respective lock по URL, SHA256 и size;
не yanked. Для 11.20 wheel:
`7422df25243767b9877031a2248cb14d09ddac9beee846f4cef3d5c9191d488f`,
sdist: `af1cb240a8133f105aa52684a3a3258339d7f2fd0bd4e2812698ff5cf5588c4e`.
certifi/core.py одинаков во всех пяти tags, SHA256
`5c55f2727746e697f7edac9e17c377d8752e0da7ecca191531b3b80403d61dad`;
where()/contents() совместимы. Меняются CA data/version, не Python API.

## Security и применимость

Три прежних upstream advisories исправлены до исходной 2026.7.22:
[GLOBALTRUST / CVE-2024-39689](https://github.com/certifi/python-certifi/security/advisories/GHSA-248v-346w-9cwc),
[e-Tugra / CVE-2023-37920](https://github.com/certifi/python-certifi/security/advisories/GHSA-xqr8-7jwr-rhp7),
[TrustCor / CVE-2022-23491](https://github.com/certifi/python-certifi/security/advisories/GHSA-43fp-rhv2-5gv8).
Critical emSign исправлен до сохранённой 11.20. Это существующее исправление
main, а не новый security fix данного review-коммита.

Certifi не импортируется ядром IDDQueue; приходит через optional HTTPX/HTTPcore.
Два HTTPX tests используют локальный ASGITransport с http://test, без TLS
handshake; для этих путей MITM не подтверждён. При внешнем HTTPS клиенте
[HTTPX использует Certifi](https://www.python-httpx.org/advanced/ssl/),
поэтому удалённые roots не восстанавливаются, verify не отключается.
PostgreSQL/libpq TLS не получает trust store из Certifi. Относительно текущего
main нового изменения TLS trust нет.

Python minimum 3.10, profiles, bounds, API/SQL и девять CI сочетаний сохранены.
Фактические PyPI/audit/SSLContext/gate результаты записываются в evidence.
Остаточные reports других пакетов описаны в
[ревью PR #7](https://github.com/wa-pis/iddqueue/blob/6d9f2dac1a15af354479d18384ba1476ee51e179/openspec/changes/archive/2026-12-29-review-dependabot-python-updates/review.md).
Игноров, исключений из audit и подавления предупреждений нет.
