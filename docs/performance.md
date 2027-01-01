# Startup scan benchmark

This opt-in experiment compares full-message and ID-only startup scans with
the same consumer, authoritative claim and ACK path. Two complete runs support
the selected ID-only scan projection for Unreleased. Published 0.14.0 still
scans full stored messages. The public consumer continues to return a complete
authoritative `MessageProxy`; only internal scan hints change.

## Reproduce

Use a dedicated, disposable PostgreSQL instance prepared with the explicit
connection variables and `functest.witness` from [Contributing](https://github.com/wa-pis/iddqueue/blob/main/CONTRIBUTING.md).
Set `PGHOST`, `PGPORT`, `PGUSER`, `PGPASSWORD`, `PGDATABASE` and
`IDDQUEUE_TEST_DATABASE=dedicated` only in that test shell. Linux or macOS with
Python's `resource` module and `ps` on `PATH` is required. The role needs schema
creation privileges. The largest case has about 156 MiB of body data before
JSON, database and client overhead; leave room for database storage, WAL and
client buffers.

The [script](https://github.com/wa-pis/iddqueue/blob/main/scripts/benchmark_startup.py)
creates its own marked UUID schema and checks its owner before reset or cleanup.
It requires no other clients on the disposable instance and does not truncate
the default queue. Choose a new output file; an existing path is refused.

```sh
uv run --locked --extra binary --extra monitoring --group fastapi-example --group docs python scripts/benchmark_startup.py --output /tmp/iddqueue-startup-ab.json
```

The default run measures all four cases with five pairs. For a short correctness
and cleanup check, add `--smoke --pairs 1` and use a different output path;
this measures only 1,000 rows with a 256-byte body and is not the full A/B.
Each child has a 120-second default timeout, adjustable with `--sample-timeout`
within 1–300 seconds. Run this separately from the release checks and CI.

## Method and metrics

| Queue rows | ASCII body bytes per message |
| --- | --- |
| 1,000 | 256 |
| 1,000 | 16,384 |
| 10,000 | 256 |
| 10,000 | 16,384 |

Bodies are deterministic and avoid long repeated runs. The JSON report records
actual encoded JSON sizes as well as body size. Each trial restores the same
UUIDs and queued rows, then runs `ANALYZE` outside the measurement child. There
are no competing producers. Autovacuum is disabled only on the owned queue and
its TOAST table for both variants. The two variants differ only in the scan projection:
`message::text` or `jsonb_build_object('message_id', message_id)::text`. Both use
the same queue/state filters, consumer, `prefetch=1`, claim and ACK behavior.
Neither adds an ordering guarantee.

Each variant has one excluded warmup per case, followed by five alternating
AB/BA pairs: five measured samples per variant. Every sample starts a fresh
exec child that contains no seed objects. This is a warm-cache experiment;
operating-system and PostgreSQL caches are not flushed between trials.

- **First claim:** elapsed time from the first `next(consumer)` to a complete
  authoritative `MessageProxy`, including the initial scan. Imports, data
  preparation and process launch are excluded. This is not actor or CLI startup.
- **Memory:** the child's `RUSAGE_SELF.ru_maxrss` before the first claim, after
  it and after the sample is a process high-water mark, including earlier
  imports. It is not current RSS or allocated bytes, and subtracting two peaks
  does not measure allocations. A separate `ps` reading records current RSS.
  Python describes these process resource counters in the
  [resource documentation](https://docs.python.org/3/library/resource.html).
- **Subsequent throughput:** after measuring and ACKing the first claim, time
  the next 499 real claim/ACK operations separately. Verify 500 distinct IDs and
  500 `done` rows. The reported rate is claim/ACK messages per second, not actor
  throughput or a complete drain of the large queue.

Raw RSS units are preserved beside MiB: Linux reports peak RSS in KiB and Darwin
in bytes. A separate 64 MiB allocation probe checks the conversion against
observed growth and current RSS; the parent's peak is not used.
[Linux getrusage](https://man7.org/linux/man-pages/man2/getrusage.2.html) and
[Apple getrusage](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/man/man2/getrusage.2)
define these units. `ps` reports its current `rss` in KiB on both systems; see
[Linux ps](https://man7.org/linux/man-pages/man1/ps.1.html) and
[Apple ps](https://github.com/apple-oss-distributions/adv_cmds/blob/main/ps/ps.1).

The report keeps raw samples, medians and ranges, runtime/server versions and
separate `EXPLAIN (ANALYZE, BUFFERS, TIMING OFF, FORMAT JSON)` diagnostics.
Those SQL measurements do not include delivery of rows to the client and do
not replace client latency or RSS. See [PostgreSQL EXPLAIN](https://www.postgresql.org/docs/19/using-explain.html).

## Decision and limits

Before collecting results, the acceptance threshold was at least 50% lower
median peak RSS after the first claim and at least 20% lower median first-claim
latency for 10,000 rows × 16,384-byte bodies. Other cases must not show a stable
first-claim regression exceeding both 15% and 5 ms, or a subsequent claim/ACK
throughput regression above 15%. A result below these thresholds can leave the
runtime unchanged; the thresholds are not adjusted after measurement.

The scan still materializes all matching hints and remains O(N); existing
`list.pop(0)` hint handling remains unchanged. Cache state, hardware, payloads, PostgreSQL
settings and background load limit extrapolation. This does not establish
cold-disk performance, a cross-host result, a comparison with another broker,
or a performance SLA. Timing thresholds are not CI assertions.

## Results

### Primary run — 2027-01-01

[Raw primary JSON](benchmarks/startup-2027-01-01-primary.json) contains all
samples, the RSS probe, SQL diagnostics and environment. It is the original
report, copied without alteration. The run used 48 fresh consumer children:
40 measured samples and eight excluded warmups, plus a separate RSS probe.
Both projections were selected by the benchmark in one checkout; this is not
a comparison of published releases.

Host: Darwin 27.2.0 arm64, 14 CPUs, 36 GiB RAM. Runtime: Python 3.15.3,
Dramatiq 2.2.1, Psycopg 3.3.11 and local PostgreSQL 19.0 with
`shared_buffers=128MB` and `default_toast_compression=pglz`.
Script SHA256: `041765389d42e53ebc0919bee06f789bd3463e66a6bde6cebcefe88e3f02039b`.

Each value is the median (minimum–maximum) of five measured samples. Peak RSS
is measured after the first claim; the final column times the subsequent 499
claim/ACK operations only. Actual JSON sizes were 434 and 16,562 UTF-8 bytes
for the 256- and 16,384-byte bodies respectively.

| Rows × body bytes | Projection | First claim, ms | Peak RSS, MiB | Subsequent claim/ACK, messages/s |
| --- | --- | --- | --- | --- |
| 1,000 × 256 | Full | 8.03 (7.62–9.34) | 47.53 (47.28–47.73) | 1,846.0 (1,830.2–1,942.1) |
| 1,000 × 256 | ID | 7.43 (7.30–8.03) | 46.80 (46.53–46.94) | 1,851.8 (1,829.5–1,898.4) |
| 1,000 × 16,384 | Full | 24.80 (22.32–27.36) | 88.56 (88.41–88.61) | 1,162.8 (1,074.3–1,221.5) |
| 1,000 × 16,384 | ID | 8.31 (7.53–9.01) | 46.83 (46.67–46.98) | 1,190.5 (1,164.3–1,243.3) |
| 10,000 × 256 | Full | 19.94 (19.23–20.99) | 56.86 (56.50–56.98) | 1,860.6 (1,739.3–1,888.8) |
| 10,000 × 256 | ID | 16.70 (16.32–17.95) | 48.98 (48.95–49.03) | 1,884.8 (1,272.0–1,913.0) |
| 10,000 × 16,384 | Full | 234.04 (222.42–238.34) | 465.91 (465.72–465.95) | 1,106.8 (996.2–1,260.7) |
| 10,000 × 16,384 | ID | 19.81 (17.49–37.06) | 49.05 (48.94–49.36) | 983.3 (960.8–1,187.2) |

For the largest case, median peak RSS was 89.47% lower and first-claim latency
91.54% lower with ID-only hints. The median subsequent claim/ACK rate was
**11.16% lower**, with a lower ID-only rate in all five pairs. These are separate
metrics: the first-claim improvement does not establish a throughput gain.
The primary run meets the thresholds above, including the 15% throughput
rejection threshold. Its raw results and thresholds remain unchanged.

### Confirmation run — 2027-01-01

[Raw confirmation JSON](benchmarks/startup-2027-01-01-confirmation.json) is a
second original report, copied without alteration. It uses the same script
SHA256, host, runtime, database settings, four cases and five AB/BA pairs:
another 48 fresh consumer children with eight excluded warmups and a separate
RSS probe. The values use the same median (minimum–maximum) format.

| Rows × body bytes | Projection | First claim, ms | Peak RSS, MiB | Subsequent claim/ACK, messages/s |
| --- | --- | --- | --- | --- |
| 1,000 × 256 | Full | 8.25 (7.79–14.03) | 47.55 (47.52–47.70) | 1,823.2 (1,720.6–1,862.0) |
| 1,000 × 256 | ID | 7.61 (7.43–7.99) | 46.72 (46.45–46.91) | 1,863.7 (1,724.1–1,933.9) |
| 1,000 × 16,384 | Full | 25.31 (24.18–25.44) | 88.55 (88.45–88.72) | 982.3 (924.6–1,041.5) |
| 1,000 × 16,384 | ID | 8.00 (7.63–8.32) | 46.97 (46.72–47.05) | 951.9 (883.1–1,025.0) |
| 10,000 × 256 | Full | 20.02 (19.35–20.78) | 56.89 (56.84–57.05) | 1,797.4 (1,710.7–1,840.7) |
| 10,000 × 256 | ID | 17.09 (15.83–17.34) | 48.95 (48.61–49.16) | 1,829.8 (1,802.3–1,845.3) |
| 10,000 × 16,384 | Full | 229.45 (220.64–236.48) | 465.91 (465.72–466.06) | 1,246.8 (1,196.3–1,305.3) |
| 10,000 × 16,384 | ID | 17.76 (16.73–18.10) | 48.98 (48.89–49.14) | 1,184.0 (578.2–1,197.1) |

For the largest case, median peak RSS was 89.49% lower and first-claim latency
92.26% lower with ID-only hints. The median subsequent claim/ACK rate was
**5.04% lower**, compared with 11.16% lower in the primary run. All measured samples
remain included: the confirmation ID-only rate reached a low of **578.18
messages/s**, and its paired rates were not uniformly lower or higher.

Both full runs meet the predeclared median thresholds. The accepted change is
the single internal SQL projection, preserving authoritative full-message
claims and the public API. The decision accepts the observed subsequent-rate
trade-off within those thresholds; it does not promise a throughput gain.

Frequent WAL checkpoints were observed during both runs on this instance with
`max_wal_size=1GB`. Background work is a limitation of the experiment, not an
established cause of the rate differences or outliers. The raw reports have no
per-sample wall-clock timestamps to align those samples with server log events.
