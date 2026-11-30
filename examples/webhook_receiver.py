"""A local Spitch transcription receiver. Use a separate database for each endpoint."""

from __future__ import annotations

import os
import json
import sqlite3
import argparse
from typing import cast
from pathlib import Path
from contextlib import closing
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

from spitch import verify_webhook_signature

MAX_BODY_BYTES = 1024 * 1024


def event_identity(body: bytes) -> tuple[str, str]:
    envelope: object = json.loads(body.decode("utf-8"))
    if not isinstance(envelope, dict):
        raise ValueError("Expected an event object")
    fields = cast("dict[str, object]", envelope)
    event, data = fields.get("event"), fields.get("data")
    if not isinstance(event, str) or event not in {"transcription.succeeded", "transcription.failed"}:
        raise ValueError("Expected a transcription event")
    if not isinstance(data, dict):
        raise ValueError("Expected event data")
    payload = cast("dict[str, object]", data)
    resource_id = payload.get("id") or payload.get("task_id")
    if not isinstance(resource_id, str) or not resource_id.strip():
        raise ValueError("Expected a resource ID")
    return event, resource_id


def create_server(secret: str, database: Path, port: int) -> ThreadingHTTPServer:
    if not secret:
        raise ValueError("Set SPITCH_WEBHOOK_SECRET to the signing secret for this endpoint")
    with closing(sqlite3.connect(database)) as db, db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS processed_events ("
            "event TEXT NOT NULL, resource_id TEXT NOT NULL, PRIMARY KEY (event, resource_id))"
        )

    class Receiver(BaseHTTPRequestHandler):
        def reply(self, status: int, result: str) -> None:
            content = json.dumps({"status": result}).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)

        def do_POST(self) -> None:
            if self.path != "/webhooks/spitch":
                self.reply(404, "not_found")
                return
            lengths = self.headers.get_all("Content-Length") or []
            if (
                self.headers.get("Transfer-Encoding")
                or len(lengths) != 1
                or not lengths[0].isascii()
                or not lengths[0].isdigit()
            ):
                self.reply(400, "invalid_content_length")
                return
            if len(lengths[0]) > 10 or int(lengths[0]) > MAX_BODY_BYTES:
                self.reply(413, "body_too_large")
                return
            length = int(lengths[0])
            body = self.rfile.read(length)
            headers = self.headers.get_all("Spitch-Signature") or []
            if len(body) != length or len(headers) != 1 or not verify_webhook_signature(body, headers[0], secret):
                self.reply(400, "invalid_signature")
                return
            try:
                event, resource_id = event_identity(body)
            except (ValueError, RecursionError):
                self.reply(400, "invalid_event")
                return

            try:
                with closing(sqlite3.connect(database)) as db, db:
                    # This row is the local effect. Commit it before acknowledging the delivery.
                    inserted = db.execute(
                        "INSERT INTO processed_events (event, resource_id) VALUES (?, ?) "
                        "ON CONFLICT (event, resource_id) DO NOTHING",
                        (event, resource_id),
                    ).rowcount
            except sqlite3.Error:
                self.reply(503, "storage_unavailable")
                return
            self.reply(200, "accepted" if inserted else "duplicate")

    return ThreadingHTTPServer(("127.0.0.1", port), Receiver)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--database", type=Path, default=Path("webhook-effects.sqlite3"))
    args = parser.parse_args()
    secret = os.environ.get("SPITCH_WEBHOOK_SECRET")
    if not secret:
        parser.error("Set SPITCH_WEBHOOK_SECRET to the signing secret for this endpoint")
    with create_server(secret, args.database, args.port) as server:
        print(f"Listening on http://127.0.0.1:{server.server_port}/webhooks/spitch", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
