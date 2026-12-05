from __future__ import annotations

import hmac
import json
import time
import sqlite3
from typing import Iterator
from pathlib import Path
from threading import Thread
from contextlib import closing, contextmanager
from concurrent.futures import ThreadPoolExecutor

import httpx
import pytest

from spitch import verify_webhook_signature
from examples.webhook_receiver import create_server

STAMP = 1700000000
SECRET = "whsec_test_current"
BODY = b'{"event":"transcription.succeeded","data":{"id":"job_demo_01","status":"succeeded"}}'
# Fixed outputs of the Spitch API sender's sign_all([current, previous], STAMP, BODY).
HEADER = (
    "t=1700000000,"
    "v1=fa70fbacbf614addf6477bde84dda5165abb0798e13717812d0b1eff1842f434,"
    "v1=4404acc389bd6f21ca79d7aaddadb5e98f4a14d11bc1f72c02b64f6dbbf44c10"
)


def sign(body: bytes, timestamp: int) -> str:
    digest = hmac.digest(SECRET.encode(), str(timestamp).encode() + b"." + body, "sha256").hex()
    return f"t={timestamp},v1={digest}"


@pytest.mark.parametrize(("offset", "valid"), [(-301, False), (-300, True), (0, True), (300, True), (301, False)])
def test_sender_vectors_and_rotation(offset: int, valid: bool, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(time, "time", lambda: STAMP + offset)
    assert verify_webhook_signature(BODY, HEADER, SECRET) is valid
    assert verify_webhook_signature(BODY, HEADER, "whsec_test_previous") is valid
    assert not verify_webhook_signature(BODY, HEADER, "whsec_other_endpoint")


def test_authenticates_verbatim_bytes_and_timestamp(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(time, "time", lambda: STAMP)
    assert verify_webhook_signature(BODY, HEADER, SECRET, tolerance_seconds=0)
    assert not verify_webhook_signature(json.dumps(json.loads(BODY)).encode(), HEADER, SECRET)
    assert not verify_webhook_signature(BODY, HEADER.replace(str(STAMP), str(STAMP + 1)), SECRET)
    with pytest.raises(ValueError):
        verify_webhook_signature(BODY, HEADER, SECRET, tolerance_seconds=-1)
    assert not verify_webhook_signature(BODY, HEADER, "")


@pytest.mark.parametrize(
    "header",
    [None, "", "t=1", "t=x,v1=x", HEADER + ",t=1700000000", "t=1700000000,v1=ø", "t=1700000000,v2=x", "bad"],
)
def test_malformed_header(header: str | None, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(time, "time", lambda: STAMP)
    assert not verify_webhook_signature(BODY, header, SECRET)


def test_noncanonical_fields_fail_closed_even_with_a_valid_digest(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(time, "time", lambda: STAMP)
    assert verify_webhook_signature(BODY, HEADER + ",v2=future-version", SECRET)
    for extra in ["v1=x", "v1=" + "A" * 64, "v2=", "=x", ""]:
        assert not verify_webhook_signature(BODY, HEADER + "," + extra, SECRET)
    for stamp in ["0" + str(STAMP), "9007199254740992"]:
        digest = hmac.digest(SECRET.encode(), stamp.encode() + b"." + BODY, "sha256").hex()
        assert not verify_webhook_signature(BODY, f"t={stamp},v1={digest}", SECRET, tolerance_seconds=(1 << 53) - 1)


@contextmanager
def receiver(database: Path) -> Iterator[httpx.Client]:
    with create_server(SECRET, database, 0) as server:
        thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.03})
        thread.start()
        try:
            with httpx.Client(base_url=f"http://127.0.0.1:{server.server_port}", trust_env=False) as client:
                yield client
        finally:
            server.shutdown()
            thread.join()


def test_receipt_survives_concurrent_redelivery_and_restart(tmp_path: Path) -> None:
    database = tmp_path / "receipts.sqlite3"
    now = int(time.time())

    def post(client: httpx.Client, body: bytes, stamp: int, delivery_id: str) -> httpx.Response:
        return client.post(
            "/webhooks/spitch",
            content=body,
            headers={
                "Spitch-Signature": sign(body, stamp),
                "Spitch-Delivery-ID": delivery_id,
                "Spitch-Event": "unsigned-header-is-ignored",
            },
        )

    with receiver(database) as client:
        with ThreadPoolExecutor(max_workers=2) as pool:
            calls = [pool.submit(post, client, BODY, now, label) for label in ["first", "second"]]
            responses = [call.result() for call in calls]
        assert [r.status_code for r in responses] == [200, 200]
        assert sorted(r.json()["status"] for r in responses) == ["accepted", "duplicate"]

    with receiver(database) as client:
        assert post(client, BODY, now + 1, "again").json() == {"status": "duplicate"}
        task = b'{"event":"transcription.failed","data":{"task_id":"job_demo_01"}}'
        assert post(client, task, now, "first").json() == {"status": "accepted"}
        assert post(client, BODY, now - 3600, "stale").status_code == 400
        whitespace = b'{"event":"transcription.succeeded","data":{"id":"   "}}'
        assert post(client, whitespace, now, "blank-id").status_code == 400
        assert client.post("/webhooks/spitch", content=b" " * (1024 * 1024 + 1)).status_code == 413
        assert post(client, b'{"event":"transcription.succeeded","data":{}}', now, "missing-id").status_code == 400
        assert client.post("/webhooks/spitch", content=BODY).status_code == 400
        assert (
            client.post(
                "/webhooks/spitch", content=BODY + b" ", headers={"Spitch-Signature": sign(BODY, now)}
            ).status_code
            == 400
        )
        with closing(sqlite3.connect(database)) as db, db:
            assert db.execute("SELECT * FROM processed_events ORDER BY event").fetchall() == [
                ("transcription.failed", "job_demo_01"),
                ("transcription.succeeded", "job_demo_01"),
            ]
            db.execute("DROP TABLE processed_events")
        assert post(client, BODY, now, "storage-failed").status_code == 503
