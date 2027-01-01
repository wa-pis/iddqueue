"""Isolated native CLI actors; imported only by the spawned lifecycle worker."""

import os

import dramatiq
from psycopg import sql
from psycopg.conninfo import make_conninfo

from iddqueue import PostgresBroker
from iddqueue.utils import transaction

schema = os.environ["IDDQUEUE_LIFECYCLE_SCHEMA"]
broker = PostgresBroker(
    url=make_conninfo(application_name=os.environ["IDDQUEUE_LIFECYCLE_APPLICATION"]),
    schema=schema,
)


@dramatiq.actor(broker=broker, queue_name=os.environ["IDDQUEUE_LIFECYCLE_QUEUE"],
                store_results=True, max_retries=0)
def lifecycle_probe(marker, gate=None):
    pid = os.getpid()
    with transaction(broker.pool) as cursor:
        cursor.execute(sql.SQL("INSERT INTO {} (marker, pid) VALUES (%s, %s)").format(
            sql.Identifier(schema, "lifecycle_started")), (marker, pid))
    if gate is not None:
        with transaction(broker.pool) as cursor:
            cursor.execute("SET LOCAL statement_timeout = '30s'")
            cursor.execute("SELECT pg_advisory_xact_lock(%s, %s)", gate)
    return {"marker": marker, "pid": pid}
