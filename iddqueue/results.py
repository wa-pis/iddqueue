#
#       R E S U L T S
#
# Implements a result backend using Postgres. See
# https://dramatiq.io/cookbook.html#results.
#

import logging
import time
from textwrap import dedent
from uuid import UUID

from dramatiq.results import ResultBackend, ResultMissing, ResultTimeout
from psycopg.types.json import Jsonb
from psycopg_pool import PoolTimeout

from .cancellation import ResultCancelled
from .utils import (
    QueryManager,
    make_pool,
    retry_pg,
    tidy4json,
    transaction,
    wait_for_notifies,
)

logger = logging.getLogger(__name__)


class PostgresBackend(ResultBackend):
    def __init__(self, *, url=None, pool=None, schema=None, prefix=None, **kw):
        if kw.get("use_namespace_prefix_keys"):
            raise ValueError("use_namespace_prefix_keys is unsupported for UUID results; use schema/prefix isolation")
        super().__init__(**kw)

        if pool is not None and url:
            raise ValueError("You can't set both pool and URL!")
        self._owns_pool = pool is None
        self.pool = make_pool(url or "") if pool is None else pool

        self.queries = QueryManager(QUERIES.queries, schema or "dramatiq", prefix or "")

    def close(self):
        if self._owns_pool:
            self.pool.close()

    def build_message_key(self, message):
        # Match PostgreSQL's UUID spelling even for alternate input forms.
        return str(UUID(str(message.message_id)))

    def get_result(self, message, *, block=False, timeout=None):
        key = self.build_message_key(message)
        if not block:
            return self._get_result(key)

        timeout = 300_000 if timeout is None else timeout
        deadline = time.monotonic() + timeout / 1000

        def remaining():
            budget = deadline - time.monotonic()
            if budget <= 0:
                raise ResultTimeout(key) from None
            return budget

        policy = self._get_result.retry
        retries = policy.copy(
            wait=lambda state: min(policy.wait(state), remaining()),
            sleep=lambda delay: time.sleep(min(delay, remaining())),
        )
        channel = self.queries.channel(key, "results")
        for attempt in retries:
            with attempt:
                remaining()
                if self.pool.closed:
                    self.pool.open()
                try:
                    # Avoid transaction(pool)'s independent acquisition/retry budget.
                    conn = self.pool.getconn(timeout=remaining())
                except PoolTimeout:
                    raise ResultTimeout(key) from None
                try:
                    remaining()
                    with transaction(conn, listen=channel) as curs:
                        while True:
                            remaining()
                            curs.execute(self.queries.GET, (key,))
                            row = curs.fetchone()
                            remaining()
                            if row is not None:
                                return self._unwrap_result(row, key)
                            wait_for_notifies(conn, timeout=remaining())
                finally:
                    self.pool.putconn(conn)

    @retry_pg
    def _get_result(self, key):
        channel = self.queries.channel(key, "results")
        with transaction(self.pool, listen=channel) as curs:
            curs.execute(self.queries.GET, (key,))
            row = curs.fetchone()
            if row is None:
                raise ResultMissing(key)
            return self._unwrap_result(row, key)

    def _unwrap_result(self, row, key):
        if row[1] == "cancelled":
            raise ResultCancelled(key)
        return self.unwrap_result(row[0])

    @retry_pg
    def _store(self, key, result, ttl):
        with transaction(self.pool) as curs:
            logger.debug("Storing result for %s.", key)
            curs.execute(
                self.queries.STORE,
                (
                    key,
                    Jsonb(tidy4json(result)),
                    f"{ttl} ms",
                    self.queries.channel(key, "results"),
                ),
            )
            if 0 == curs.rowcount:
                raise Exception(f"Can't store result of message {key}.")


QUERIES = QueryManager(
    dict(
        GET=dedent(
            """\
    SELECT result, state::text
        FROM {schema}.{tablename}
        WHERE message_id = %s AND (state::text = 'cancelled' OR
          (result IS NOT NULL AND result_ttl > NOW()));
    """
        ),
        STORE=dedent(
            """\
    WITH stored AS (
        INSERT INTO {schema}.{tablename}
                    (queue_name, message_id, "state", result, result_ttl)
            VALUES ('__RQ__', %s, 'done',
                    %s, NOW() + %s::interval)
        ON CONFLICT (message_id)
        DO UPDATE SET mtime = NOW(),
                        result = EXCLUDED.result,
                        result_ttl = EXCLUDED.result_ttl
        WHERE {schema}.{tablename}.state <> 'cancelled'
        RETURNING queue_name, message_id, result
    )
    SELECT
        pg_notify(%s, message_id::text)
    FROM stored;
    """
        ),
    )
)
