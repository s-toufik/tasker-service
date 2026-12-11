import json

from pycraftcore.outbox.adapter import PostgresOutbox

from tasker_service.adapter.constant.limits import NOTIFICATION_EVENT_TYPE
from tasker_service.adapter.outbound.notification.outbox_notification_outbox import (
    OutboxNotificationOutbox,
)
from tasker_service.domain.model.card.card_work import NotificationRequest
from tests.adapter.recording_repository import RecordingRepository
from tests.fakes import FixedClock

NOTIFICATION = NotificationRequest(
    id="0b5c0d6e-1111-5222-8333-444455556666",
    channel="slack",
    to="#ops",
    subject="Digest",
    body="2 new items",
    format="markdown",
    owner="you",
    correlation={"run_id": "run-1", "card_path": "n"},
)


async def test_a_notification_becomes_an_outbox_event_keyed_by_its_id() -> None:
    database = RecordingRepository()
    outbox = OutboxNotificationOutbox(
        database,
        PostgresOutbox(database, "tasker.outbox"),
        "notifications",
        "tasker-service",
        FixedClock(),
    )

    await outbox.request(NOTIFICATION)

    statement, (event_id, topic, key, event, _trace) = database.statements[0]
    body = json.loads(event)
    assert database.transactions == 1
    assert statement.startswith("INSERT INTO tasker.outbox")
    assert (event_id, topic, key) == (NOTIFICATION.id, "notifications", NOTIFICATION.id)
    assert body["type"] == NOTIFICATION_EVENT_TYPE
    assert body["subject"] == NOTIFICATION.id
    assert body["data"] == {
        "channel": "slack",
        "to": "#ops",
        "subject": "Digest",
        "body": "2 new items",
        "format": "markdown",
        "owner": "you",
        "correlation": {"run_id": "run-1", "card_path": "n"},
    }
