"""Destructive test setup shared by pytest and the standalone benchmark."""

import os

import psycopg


def reset_test_queue():
    if os.getenv("IDDQUEUE_TEST_DATABASE") != "dedicated":
        raise RuntimeError("Set IDDQUEUE_TEST_DATABASE=dedicated only for an isolated test instance")
    for variable in ("PGHOST", "PGDATABASE"):
        if not os.getenv(variable, "").strip():
            raise RuntimeError(f"Set {variable} for the dedicated test database")
    with psycopg.connect("") as connection:
        if connection.execute("SELECT to_regclass('functest.witness')").fetchone()[0] is None:
            raise RuntimeError("Missing functest.witness. Prepare the test database per CONTRIBUTING.md")
        connection.execute("TRUNCATE dramatiq.queue")
