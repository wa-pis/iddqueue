from unittest.mock import Mock, patch
from uuid import UUID

import pytest
from dramatiq import Message
from dramatiq.results import ResultMissing, ResultTimeout

from iddqueue import PostgresBackend, ResultCancelled
from iddqueue.cancellation import notify_cancelled

KEY = "bb88f7c8-9236-4494-840a-c787293b5c83"


def test_result_channels_share_the_same_uuid():
    backend = PostgresBackend(pool=Mock(), schema="billing", prefix="jobs_")
    channel = backend.queries.channel(KEY, "results")
    for value in (KEY.upper(), UUID(KEY), KEY.replace("-", "")):
        message = Message("queue", "actor", (), {}, {}, message_id=value)
        assert backend.build_message_key(message) == KEY
        cursor = Mock()
        notify_cancelled(cursor, value, "billing", "jobs_")
        assert cursor.execute.call_args.args[1] == (channel, KEY)


@pytest.mark.parametrize("error", [ResultMissing, ResultTimeout, ResultCancelled])
def test_result_errors_omit_task_arguments(error):
    backend = PostgresBackend(pool=Mock())
    message = Message("jobs", "actor", ("private",), {"token": "private"}, {}, message_id=KEY)
    with patch("iddqueue.results.transaction") as transaction:
        cursor = transaction.return_value.__enter__.return_value
        cursor.fetchone.return_value = (None, "cancelled") if error is ResultCancelled else None
        with pytest.raises(error) as caught:
            backend.get_result(message, block=error is ResultTimeout, timeout=0)
    assert str(caught.value) == KEY
    assert caught.value.message == KEY
    assert caught.value.args == (KEY,)
    assert "private" not in repr(caught.value)
