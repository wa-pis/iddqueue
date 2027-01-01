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

## Claim and ACK controls

The separate [control tool](https://github.com/wa-pis/iddqueue/blob/main/scripts/benchmark_claim_ack.py)
investigates the subsequent-rate difference without replacing the startup
benchmark or its recorded results. The main controls, time-only follow-up,
original-protocol repeat and separate diagnostics below are complete.

### Requirements and commands

Use PostgreSQL 19 on a wholly disposable instance, with no other clients.
The explicit connection variables, dedicated opt-in, witness and owned-schema
guards described above still apply. The test role needs schema creation,
`pg_read_all_stats` and `pg_checkpoint` privileges, or superuser privileges,
plus access to the required statistics views and functions. The tool checks
the statistics and durability prerequisites before creating its schema.
This PostgreSQL 19 requirement
belongs to the opt-in tool; it does not change library compatibility.

**CHECKPOINT affects the PostgreSQL instance, beyond the benchmark schema.**
Run these controls only on the disposable instance. The command forces data
files to be flushed and is not intended for ordinary operation; see
[PostgreSQL CHECKPOINT](https://www.postgresql.org/docs/19/sql-checkpoint.html).
The experiment keeps `fsync`, `full_page_writes` and `synchronous_commit` on.
Server settings and I/O timing flags are recorded, not tuned for production.
CHECKPOINT also starts a new full-page-image epoch: subsequent first page
modifications can produce additional full-page WAL. Its effect therefore
includes more than flushing dirty buffers. Relation I/O, WAL and flush activity
must be considered separately before attributing a rate change to dirty eviction.

Use new output paths for the primary and counterbalanced confirmation runs:

```sh
uv run --locked --extra binary --extra monitoring --group fastapi-example --group docs python scripts/benchmark_claim_ack.py --output /tmp/iddqueue-claim-ack-primary.json
uv run --locked --extra binary --extra monitoring --group fastapi-example --group docs python scripts/benchmark_claim_ack.py --reverse-order --output /tmp/iddqueue-claim-ack-confirmation.json
```

The default case is 10,000 rows with 16,384-byte bodies, using the startup
benchmark's deterministic data and full/ID-only projections. Each sample
resets, seeds and analyzes its owned table outside the child. Autovacuum is
disabled only for that queue and its TOAST table. A `--smoke --pairs 1` run
uses 1,000 rows with 256-byte bodies to check correctness and cleanup; it is
not the full control series. Child timeouts remain bounded at 1–300 seconds.

### Preparation and measurement windows

The four default preparation conditions form a projection × checkpoint ×
target-warm factorial:

| Condition | Completed CHECKPOINT after seed | Target payload warmup after first ACK |
| --- | --- | --- |
| `raw` | No | No |
| `raw-warm` | No | Yes |
| `checkpoint` | Yes | No |
| `warm` | Yes | Yes |

Target warmup reads the next 999 pending payloads on the server and returns
only count and byte totals to Python. It does not update rows. Each condition
uses one excluded warmup per projection and five AB/BA pairs: 48 fresh consumer
children per full run, containing 40 measured samples and eight warmups.
`--reverse-order` reverses both condition order and pair polarity, balancing
the ten pairs across the two runs. Ordered scan and claim traces must match;
a comparison with different order is rejected while retaining its raw data.

Each child claims and ACKs 1,000 distinct messages: the first separately,
then blocks of 499 and 500. The block rates time only their real consumer,
validation and ACK operations. The total rate covers the first `next` through
the 1,000th ACK, including the initial scan, first ACK and explicit preparation.
It excludes seed, CHECKPOINT before the child, imports and process launch.
Preparation duration is also reported separately.

By default, there are no intermediate statistics queries, flush requests or
`ps` subprocesses inside this total window; target warmup is the explicit
SQL intervention. Parent statistics snapshots occur outside it. Wall and
monotonic phase clocks are recorded in nanoseconds, elapsed durations in
seconds, first-claim latency in milliseconds and rates in messages/second.
RSS remains a process high-water mark with the units described above.

Use `--diagnostics` in a separate run and output file for intrusive snapshots
after first ACK, preparation and each block, plus current RSS. These rates are
diagnostic, not the primary result. Each own measurement connection must be
idle before and after its local statistics-flush request; the observer clears
its snapshot. Background counters may still lag, and cumulative checkpoint
time is not exact busy time inside a short block. See
[PostgreSQL cumulative statistics](https://www.postgresql.org/docs/19/monitoring-stats.html).

The optional `--condition idle` control requests a one-second sleep after first
ACK, without preparation SQL, before the blocks. It uses five pairs and a
counterbalanced repeat as a coarse time-only intervention. The delay is fixed
before measurement; it is not matched to measured preparation duration or to
the different scan durations. Its result alone cannot rule out elapsed-time
effects.

### Interpretation fixed before measurement

The primary comparison is the median of paired ID/FULL rates. The report also
keeps every paired ratio, ranges and the earlier ratio-of-medians statistic;
these statistics answer different questions. A pair/run is the statistical
unit, not 499 or 1,000 independent observations. All samples and outliers are
retained. Five pairs and two repeats do not establish universal equivalence
or a narrow confidence interval.

A runtime regression requires at least 5% median paired slowdown in both
independent repeats after checkpoint and target-cache alignment, together
with a concrete, reproducible difference in the executed path. Without that
evidence, the result is "not confirmed under these conditions".

A specific causal attribution additionally requires a reproduced raw penalty
of at least 5%, an intervention changing the paired effect in the same
direction by at least five percentage points in both repeats, and the expected
phase change in direct counters. For example, dirty-eviction transfer predicts
writes moving between scan/preparation and the first block; target-cache
warming predicts changed read misses. Removing a penalty after preparation
alone does not identify its cause. Further CPU/parser, buffer-residency or A/A
controls must have their protocol stated before collecting another series.
No throughput gain, actor performance or SLA follows from this control method.

### Recorded main control results

On 2027-01-01, all 200 measurement children completed: 152 new control children
and 48 using the unchanged startup tool, plus its separate RSS calibration
probe. The primary and counterbalanced confirmation each completed
48 fresh children: 40 measured samples and eight excluded warmups. The separate
diagnostic series completed 16 children, with eight measured samples and eight
warmups. These 112 children passed the fixture and ordering checks; the complete
ordered traces matched across projections and conditions.

The table gives the median paired ID/FULL rate change, with the minimum and
maximum of all five paired changes in brackets. Positive values mean a higher
ID-only rate. These are sample ranges, not confidence intervals. The separate
ratio-of-medians statistic, every paired value, ranges and SHA256 hashes are in
the [public summary](benchmarks/claim-ack-2027-01-01-summary.json).

| Run | Condition | Following 499 rate change | Following 500 rate change | Total 1,000 rate change |
| --- | --- | ---: | ---: | ---: |
| Primary | `raw` | −2.34% [−18.86%, +163.59%] | −0.24% [−8.06%, +258.59%] | +25.98% [+8.01%, +197.48%] |
| Confirmation | `raw` | −16.14% [−57.52%, +11.92%] | −1.62% [−70.33%, +198.21%] | +2.84% [−56.60%, +126.48%] |
| Primary | `raw-warm` | −16.13% [−53.66%, +24.24%] | +5.89% [−0.09%, +72.51%] | +14.19% [−18.85%, +49.16%] |
| Confirmation | `raw-warm` | −7.63% [−64.25%, +60.55%] | −2.86% [−58.26%, +118.51%] | +17.87% [−49.87%, +104.96%] |
| Primary | `checkpoint` | +16.21% [−35.87%, +118.05%] | +39.58% [−27.52%, +314.29%] | +43.19% [−16.16%, +218.48%] |
| Confirmation | `checkpoint` | +9.86% [−64.65%, +70.28%] | +24.68% [−88.75%, +164.80%] | +40.04% [−78.81%, +132.74%] |
| Primary | `warm` | −8.27% [−10.22%, +3.53%] | +5.17% [−7.94%, +319.29%] | +28.25% [+13.73%, +166.64%] |
| Confirmation | `warm` | +2.04% [−45.72%, +16.02%] | −4.33% [−57.02%, +4.52%] | +19.53% [−40.37%, +33.15%] |
| Primary | `idle` | +15.29% [−7.81%, +103.87%] | +32.59% [+9.63%, +722.78%] | +22.83% [+11.26%, +221.00%] |
| Confirmation | `idle` | −1.96% [−25.07%, +66.12%] | −7.54% [−12.49%, +59.14%] | +7.94% [−0.09%, +42.21%] |

The raw following-499 penalty did not reach 5% in both repeats, and neither
did the penalty after checkpoint and target warming. The preregistered numeric
runtime-regression and specific-cause criteria therefore were not met. The
total-window paired medians were positive in every condition and repeat,
including scan and preparation; individual pairs still included large negative
and positive changes. Neither these medians nor the broad ranges establish
universal equivalence or a general throughput gain.

### What the separate diagnostics establish

In the diagnostic `raw` samples, the listener backend's counters through first
ACK recorded 8,497 relation writes (66.38 MiB) for FULL and 96 (0.75 MiB) for ID.
This boundary includes listener setup and the scan, rather than isolating one
SQL statement. In the following-499 block, own-backend relation writes were
0 for FULL and 1,629 (12.73 MiB) for ID; in the following-500 block they were
0 and 1,633 (12.76 MiB). The data establish a redistribution of relation write
operations recorded by PostgreSQL across measurement phases in this synthetic
dataset. They do not measure physical device latency or establish when data
reached durable storage.

Target warming removed almost all block read misses, but did not remove the
dirty-write difference: `raw-warm` ID still recorded 756 and 857 relation writes
in the two blocks. CHECKPOINT removed block relation writes for both
projections, while changing another cost: following-499 WAL generation rose
from about 9.079 MiB in `raw` FULL to 17.260 MiB after checkpoint, with 1,052
full-page images. A completed checkpoint is therefore not a control that changes
only dirty-buffer eviction. Relation writes, generated WAL and WAL-file I/O
must be interpreted separately.

These are intrusive diagnostic observations, not the primary timing samples.
They demonstrate that phase boundaries can assign different database work to
the following-499 timer. They do not quantify how much of the earlier 5–11%
ratio-of-medians decrease came from that work, identify a single historical
cause, or confirm a runtime defect. The original samples lack the required
phase counters.

### Completed follow-ups and limits of attribution

The time-only series added 24 children, using five pairs and one excluded
warmup per projection in each direction. Its following-499 paired change was
+15.29% in the primary and −1.96% in confirmation, with the full ranges above.
The fixed sleep changes elapsed time but is not matched to either projection's
scan or preparation duration; these outcomes do not isolate an elapsed-time
cause.

The unchanged startup tool repeated all four original cases in 48 fresh
children. In the largest case, the following-499 ratio-of-medians change was
−0.837%, while the median paired change was −9.392%. First-claim medians were
213.410 → 17.337 ms and first-claim peak RSS was 465.750 → 48.938 MiB for
FULL → ID. This is a concrete example of the two rate estimators answering
different questions. The legacy tool records the sorted claimed-ID set, not
the ordered trace; the new controls' order checks cannot be applied
retroactively to it.

After the main data, a separate 16-child, one-pair-per-condition diagnostic
enabled `track_io_timing` and `track_wal_io_timing` for its sessions only.
This additional measurement followed the design's protocol for unresolved
mechanisms; it is intrusive, post-data evidence and does not change the
acceptance criteria or replace the continuous timings. No server-wide setting
was altered. The following values are FULL → ID milliseconds:

| Condition and block | Block elapsed | WAL write time | Relation write time |
| --- | ---: | ---: | ---: |
| `raw`, 499 | 789.831 → 885.939 | 343.258 → 396.708 | 0 → 3.564 |
| `raw`, 500 | 881.449 → 1,241.671 | 321.281 → 729.720 | 0 → 3.169 |
| `warm`, 499 | 638.205 → 736.846 | 276.600 → 232.827 | 0 → 0 |

The `raw` ID following-499 relation-write time was about 0.40% of its elapsed
block time. The warmed block still differed with zero recorded relation writes
in both projections. Write counts therefore do not quantify the historical
rate difference. This server used `wal_sync_method=open_datasync`: with
`O_DSYNC`, WAL write timing includes synchronization and a separate fsync timer
does not capture that cost. See
[PostgreSQL WAL sync methods](https://www.postgresql.org/docs/19/runtime-config-wal.html#GUC-WAL-SYNC-METHOD).
Backend and cumulative counters, timing overhead and residual background
activity still limit attribution; these figures are not a decomposition of
the old samples' elapsed time.

The established result is a phase-allocation confound in this dataset and a
material difference between paired and ratio-of-medians estimators. The
quantitative cause of the historical 5–11% decrease was not identified. A
runtime regression was not confirmed, and universal equivalence was not
proved. These results justify no core fix; the engine's compatibility and
execution contracts remain unchanged.

### Reproducing and verifying the recorded data

The compressed files preserve each original JSON byte for byte after
decompression:

- [Primary controls](benchmarks/claim-ack-2027-01-01-primary.json.gz)
- [Counterbalanced controls](benchmarks/claim-ack-2027-01-01-confirmation.json.gz)
- [Phase diagnostics](benchmarks/claim-ack-2027-01-01-diagnostics.json.gz)
- [Primary idle controls](benchmarks/claim-ack-2027-01-01-idle-primary.json.gz)
- [Counterbalanced idle controls](benchmarks/claim-ack-2027-01-01-idle-confirmation.json.gz)
- [Unchanged startup-tool repeat](benchmarks/claim-ack-2027-01-01-original-repeat.json.gz)
- [Session I/O timing diagnostics](benchmarks/claim-ack-2027-01-01-timing-diagnostics.json.gz)

The [summary JSON](benchmarks/claim-ack-2027-01-01-summary.json) retains all
paired values and ranges, the separate ratio-of-medians values, source hashes
and measurement limits. To inspect an archive without changing it, use
`gzip -dc FILE.json.gz` and compare the SHA256 of the decompressed bytes with
the matching `artifacts[].raw_sha256` in the summary; `compressed_sha256`
checks the archive itself. The commands above reproduce the continuous control
protocol; `--condition idle --pairs 5` and its `--reverse-order` repeat select
the time-only follow-up. Use a separate output with `--diagnostics --pairs 1`
for intrusive phase counters. The timing diagnostic additionally used the
session-only setting
`PGOPTIONS='-c track_io_timing=on -c track_wal_io_timing=on'`. Re-running any of
these commands still requires the wholly disposable instance and guards above.

## A/A calibration of claim and ACK {#claim-and-ack-aa-controls}

This follow-up compares contemporaneous UUID/UUID (`aa-id`), full/full
(`aa-full`) and full/UUID (`ab`). Arm labels are separate from the actual SQL
projection: A/B means full/id only for `ab`; reversing execution never changes
the B/A orientation. It calibrates variability of the same path, including
WAL/I/O, ordering and background activity. It does not isolate WAL as the only
source of noise or derive a causal UUID effect by subtracting WAL time.

The protocol was recorded before measurement. Each fresh child follows a new
seed of 10,000 rows with a 16,384-byte body, scans the complete queue, records its order and
performs 1,000 real claims and ACKs. `raw` starts after dirty seed; `warm` uses
a completed parent CHECKPOINT and warms the next 999 payloads after the first
ACK. Both retain durable commits and warm OS caches. This is not a cold-start
or whole-worker benchmark.

Matching recorded traces are an experimental comparability check, not a FIFO
delivery guarantee; the scan has no ORDER BY contract.

Each primary run has five measured blocks per condition. Every block contains
all three comparison pairs, with adjacent arms; comparison positions rotate.
The confirmation changes condition order, rotation and the first arm. Each
comparison/condition also has one excluded warmup pair. The two primary runs
therefore contain 144 children, including 24 warmups. Two separate diagnostics
have two blocks and warmups, totalling 72 children, including 24 warmups.
The complete fixed protocol has 216 children: 168 measured and 48 warmups.
The analysis unit is a pair/run, not 216 independent observations.

The primary endpoint is the following block of 499 claim/ACK operations.
The next 500 and total first-next-to-1,000th-ACK remain separate secondary
windows. For each run, condition and window, let `r = rate_B / rate_A`,
`L = median(log(r_ab))`, and `N` be the largest absolute log ratio of either
A/A comparison. A projection difference exceeds the **observed** A/A spread
only if `abs(L) > N`, `abs(expm1(L)) >= 0.05` and the sign agrees in both
primary runs. The finite envelope is not a confidence interval, significance
test or population bound. Not meeting the criterion does not prove equivalence.
All paired values/ranges and the separate ratio of medians are retained.

Primary sessions keep both timing flags off and reuse the unchanged
claim/ACK child, without intermediate snapshots or `ps` subprocesses. HWM probes
using `resource.getrusage` remain the same. Separate
diagnostic sessions turn timing on and record wall, generated WAL/FPI,
WAL-object write time and relation read/write/extend independently. Flush
windows are wider than statement timers and include observation overhead;
these counters cannot be added or subtracted as a causal decomposition.
See [PG19 statistics](https://www.postgresql.org/docs/19/monitoring-stats.html).
The recorded WAL sync method must be used to interpret synchronization cost;
with `open_datasync` it is included in write time. See
[PG19 WAL settings](https://www.postgresql.org/docs/19/runtime-config-wal.html#GUC-WAL-SYNC-METHOD).

### Reproducing the A/A protocol

Use a completely disposable PG19 instance with `functest.witness`, the
explicit dedicated opt-in above, the required statistics/checkpoint privileges
and no other clients. Keep fsync, full_page_writes and synchronous_commit on.
Use new output paths; existing files are refused. No statistics reset or
server-wide timing configuration is needed.

```sh
uv run --locked --extra binary python scripts/benchmark_claim_ack_aa.py --output /tmp/aa-primary.json
uv run --locked --extra binary python scripts/benchmark_claim_ack_aa.py --output /tmp/aa-confirmation.json --reverse-order
PGOPTIONS='-c track_io_timing=on -c track_wal_io_timing=on' \
  uv run --locked --extra binary python scripts/benchmark_claim_ack_aa.py --output /tmp/aa-diagnostics.json --diagnostics
PGOPTIONS='-c track_io_timing=on -c track_wal_io_timing=on' \
  uv run --locked --extra binary python scripts/benchmark_claim_ack_aa.py --output /tmp/aa-diagnostics-confirmation.json --diagnostics --reverse-order
uv run --locked --extra binary python scripts/benchmark_claim_ack_aa.py \
  --calibrate /tmp/aa-primary.json /tmp/aa-confirmation.json --output /tmp/aa-calibration.json
```

`--smoke --pairs 1` is a bounded preflight using 1,000 small rows, not acceptance
data. `--calibrate` is offline and revalidates the full primary protocol,
settings, source hashes and traces before recomputing its criterion. Diagnostic
raw reports retain per-pair profiles and original snapshots. Their per-backend
deltas use the same PID and object/context row identities, reject resets and
keep relation and WAL objects separate; they are descriptive observations.

### Recorded A/A results, 2027-01-01

All 216 full-size children completed. Independent recomputation verified the
schedule, actual projections, source hashes, settings, phase timestamps,
identical recorded scan/claim order and 1,000 done/9,000 queued rows after
every sample. The host used Python 3.15.3/PostgreSQL 19.0, shared_buffers 128MB,
wal_buffers 4MB, max_wal_size 1GB and `wal_sync_method=open_datasync`, with all
durability settings on. The 72 additional small preflight children are separate
from these acceptance data.

The following values are **median paired percent [minimum, maximum]** for the
primary block499, five measured pairs per cell. Positive means B is faster.
Only A/B compares different projections; both A/A cells compare identical SQL.

| Condition / run | A/B, UUID/full | A/A-id, UUID/UUID | A/A-full, full/full |
| --- | ---: | ---: | ---: |
| raw / primary | −2.09 [−6.13, +5.51] | +2.78 [−33.34, +26.57] | −4.03 [−38.07, +8.12] |
| raw / confirmation | +5.97 [−4.94, +76.51] | +7.19 [−1.17, +69.81] | −0.23 [−5.60, +7.57] |
| warm / primary | −3.76 [−9.96, +4.34] | −4.14 [−31.02, +0.36] | −2.14 [−18.84, +20.79] |
| warm / confirmation | −23.59 [−63.11, +3.13] | −0.54 [−12.31, +6.05] | +0.18 [−16.67, +2.44] |

The predeclared two-run criterion is **not met** for either condition. Raw
changes sign. Warm confirmation individually exceeds its observed A/A envelope
and the 5% threshold; warm primary does neither. That −23.59% observation is
retained, not dismissed as automatically explained by A/A. The data do not
resolve a repeatable UUID penalty, prove equivalence or quantitatively explain
the historical 5–11% figures. No runtime correction follows from this control.

Secondary windows, median paired rate changes (%), remain separate:

| Condition | block500 primary / confirmation | total1000 primary / confirmation |
| --- | ---: | ---: |
| raw | −1.55 / +2.85 | +25.48 / +33.25 |
| warm | +0.52 / +1.33 | +21.08 / −0.81 |

The diagnostic A/A data directly show variable WAL latency without changing
projection. Two illustrative equal-work pairs from diagnostics-confirmation
are below. WAL time and work sum the distinct consume and ACK backends;
relation writes are zero for both arms in these windows. These intrusive
timings do not replace the primary criterion.

| Same-projection pair | wall A / B (ms) | WAL write A / B (ms) | generated WAL A = B | FPI A = B |
| --- | ---: | ---: | ---: | ---: |
| warm, full/full, block0, 499 | 566.745 / 356.517 | 233.872 / 32.183 | 18,098,624 bytes | 1,052 |
| raw, full/full, block1, 500 | 657.886 / 998.926 | 230.264 / 472.536 | 9,539,564 bytes | 0 |

Other A/A pairs also change WAL volume/FPI, so not every latency difference is
fixed-work noise. All 32 measured A/A pair/window observations are retained,
including counterexamples. These records establish WAL latency variability
without a projection change; they do not assign a causal fraction of wall time
or identify the cause of the old rate difference. Scheduler, background I/O,
checkpoint state and observation overhead remain limitations.

The lossless archives preserve all samples, warmups and outliers:

- [Primary A/A and A/B](benchmarks/claim-ack-aa-2027-01-01-primary.json.gz)
- [Counterbalanced confirmation](benchmarks/claim-ack-aa-2027-01-01-confirmation.json.gz)
- [Timing diagnostics](benchmarks/claim-ack-aa-2027-01-01-diagnostics.json.gz)
- [Counterbalanced timing diagnostics](benchmarks/claim-ack-aa-2027-01-01-diagnostics-confirmation.json.gz)

The [independent summary and manifest](benchmarks/claim-ack-aa-2027-01-01-summary.json)
contains every paired value/range, ratio of medians, observed log envelope,
criterion and diagnostic pair. Its `artifacts` record raw/compressed SHA256:
decompress with `gzip -dc FILE.json.gz` and hash those bytes to verify the raw.
32,211,757 raw bytes are preserved in 1,945,127 gzip bytes (`mtime=0`); the plain
summary is 1,321,673 bytes. Previous scripts, raw datasets and documented results
remain unchanged. This bounded study introduces no performance CI gate or
dependency; its regression tests check protocol correctness rather than rates.
