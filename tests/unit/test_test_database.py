from unittest.mock import call, patch

import pytest

from tests.disposable import reset_test_queue


@pytest.fixture
def connect(monkeypatch):
    monkeypatch.setenv("IDDQUEUE_TEST_DATABASE", "dedicated")
    monkeypatch.setenv("PGHOST", "test.invalid")
    monkeypatch.setenv("PGDATABASE", "test")
    with patch("tests.disposable.psycopg.connect") as mocked:
        yield mocked


@pytest.mark.parametrize("variable", ["IDDQUEUE_TEST_DATABASE", "PGHOST", "PGDATABASE"])
def test_missing_setting_prevents_connection(connect, monkeypatch, variable):
    monkeypatch.delenv(variable)
    with pytest.raises(RuntimeError, match=variable):
        reset_test_queue()
    connect.assert_not_called()


def test_wrong_confirmation_prevents_connection(connect, monkeypatch):
    monkeypatch.setenv("IDDQUEUE_TEST_DATABASE", "yes")
    with pytest.raises(RuntimeError, match="dedicated"):
        reset_test_queue()
    connect.assert_not_called()


@pytest.mark.parametrize("witness", [None, "functest.witness"])
def test_only_prepared_database_is_cleared(connect, witness):
    connection = connect.return_value.__enter__.return_value
    connection.execute.return_value.fetchone.return_value = (witness,)
    expected = [call("SELECT to_regclass('functest.witness')")]
    if witness is None:
        with pytest.raises(RuntimeError, match="functest.witness"):
            reset_test_queue()
    else:
        reset_test_queue()
        expected.append(call("TRUNCATE dramatiq.queue"))
    connect.assert_called_once_with("")
    assert connection.execute.call_args_list == expected
