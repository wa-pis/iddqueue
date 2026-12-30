# IDDQueue 0.14.0 — prepared, not published

Prepared on **2026-12-30** from the reviewed main branch. This date records
preparation, not publication. The published release remains
[0.13.0](https://pypi.org/project/iddqueue/0.13.0/); no 0.14.0 tag, GitHub Release
or PyPI package is created by these checks.

0.14.0 collects delivery/recovery fixes, safer Results diagnostics, reviewed
dependency fixes and modern Python/PostgreSQL compatibility. The minor version
marks the Results behavior changes below. This preparation adds no runtime
feature or storage migration.

## Upgrade from 0.13.0

**Review these two Results changes before upgrading:**

- `ResultMissing.message`, `ResultTimeout.message` and the first exception
  argument (`args[0]`) now contain the canonical UUID string instead of the
  original Dramatiq `Message`. Keep the original
  message at the call site when handling an exception. `ResultCancelled` also
  reports only the UUID; task arguments stay out of these diagnostics.
- Blocking reads with `timeout <= 0` immediately raise `ResultTimeout`, even
  when a result is stored. Use `block=False` for a snapshot read. For blocking
  reads, supply a positive timeout in milliseconds.

Blocking `get_result` uses one monotonic deadline for pool acquisition,
reconnect backoff and LISTEN/NOTIFY waits. A reconnect does not restart the
budget. The existing ten-attempt retry limit remains. The deadline bounds those
waits; it does not forcibly interrupt arbitrary SQL execution, custom pool
callbacks or connection cleanup. See [Results API](api.md).

No DDL migration is needed from 0.13.0. Keep the same storage schema/prefix and
review dependency pins. Update producers, workers, result readers and schedulers
consistently. Delivery remains **at least once**; actors and callbacks must be
idempotent. Existing cancellation, deduplication and scheduling limits remain.

## Delivery and recovery fixes

- `recover` skips active tasks protected by session advisory locks, recovers
  abandoned tasks and notifies their queues.
- A manual retry resets the start state while preserving a cancellation request,
  allowing cancellation before that retry starts.
- Equivalent UUID spellings share one Results/notification identity.

## Dependencies and compatibility

- Psycopg requires **3.3.11+**; optional SQLAlchemy requires **2.0.59+** on the
  2.0 branch or **2.1.10+** on the 2.1 branch. Reviewed lock updates include
  Tenacity 9.2.1, Prometheus Client 0.27.0 and optional/example/development tools.
- The FastAPI example requires **Python 3.11+** and avoids logging potentially
  sensitive exception details on publication failure. The broker retains
  **Python 3.10+**. Optional HTTP/telemetry dependencies do not become broker
  runtime requirements.
- Compatibility checks retain Python 3.10/3.13/3.14 × PostgreSQL 14/18 and add
  3.15/14, 3.10/19 and 3.15/19: nine exact combinations. See the
  [support matrix](https://github.com/wa-pis/iddqueue/blob/main/SUPPORT.md).
- The docs group uses PyYAML 6.0.5+ for its parser fix and Python 3.15 wheels.

The preparation preserves the reviewed dependency versions and security fixes;
it does not perform another dependency upgrade. The
[dependency review](https://github.com/wa-pis/iddqueue/blob/main/openspec/changes/archive/2026-12-29-review-dependabot-python-updates/review.md)
records remaining AnyIO/HTTPX/Platformdirs reports and their applicability.
A successful audit does not replace that review; no ignores are added.

## Validate the source candidate

Use a dedicated PostgreSQL instance: functional tests crash workers and terminate
their own sessions. Follow [release checks](release.md) to prepare the database
and run the full locked gate. Source artifacts are named
`dist/0.14.0/iddqueue-0.14.0-py3-none-any.whl` and
`dist/0.14.0/iddqueue-0.14.0.tar.gz`; clean wheel acceptance checks metadata/CLI
version, SQL resources, license and optional profiles.

The selected OpenSpec change records actual local and CI results with commit
and artifact hashes. Queued runs are not acceptance evidence. Tagging, GitHub
Release and uploading exact verified artifacts to PyPI require a separate
explicit request. The historical publisher remains pinned to 0.13.0 assets.

The original PostgreSQL [license](https://github.com/wa-pis/iddqueue/blob/main/LICENSE)
and DALIBO/upstream attribution are preserved.
