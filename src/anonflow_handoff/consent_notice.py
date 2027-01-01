# SPDX-License-Identifier: Apache-2.0
"""Tell the owner that TellMesh waits for a consent.

TellMesh owns the consent. This module reads the pending requests, keeps one
``anonflow.interaction/v1`` for each of them and sends a push notification with a link
to the plan. An answer is possible only in the TellMesh panel: nothing here can approve.

The notification names the ticket, the repository and the time limit. The plan and the
text of the request stay in the panel, because a phone shows notifications on a locked screen.
"""

from __future__ import annotations

import argparse
import fcntl
import json
import os
import re
import stat
import sys
import tempfile
import time
import uuid
from collections.abc import Callable, Mapping, Sequence
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

SOURCE = "coding-agent"
CHANNEL, MODALITY = "gui", "urn:anonflow:modality:web_push"
INTERACTION_NAMESPACE = uuid.UUID("0c6f2b52-8d0e-4a0b-9a3e-5d1c2f7b6e41")
MAX_PER_RUN = 10  # TellMesh accepts 30 notifications an hour from one service.
MAX_ANSWER_BYTES = 4 * 1024 * 1024
RETRY_SECONDS = (60, 300, 900, 3600)
_REQUEST_ID = re.compile(r"dec_[A-Za-z0-9_-]{4,36}")
_TICKET = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,63}")
_REPOSITORY = re.compile(r"[A-Za-z0-9_.-]{1,64}/[A-Za-z0-9_.-]{1,100}")
_ERROR_CODE = re.compile(r"[a-z0-9_]{1,64}")
_DECISIONS = {"approved": "confirmed", "denied": "rejected", "revoked": "cancelled"}


class NoticeError(RuntimeError):
    """A fault with a short code. It never contains a credential or an answer of the server."""


class _NoRedirect(HTTPRedirectHandler):
    """A redirect would send the credential to another address."""

    def redirect_request(self, *_args: Any, **_kwargs: Any) -> None:
        return None


def _iso(moment: float) -> str:
    return datetime.fromtimestamp(int(moment), timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def valid_origin(origin: str) -> str:
    """Return the address of TellMesh. Plain HTTP is allowed only on this computer."""
    parts = urlsplit(origin.strip())
    local = parts.scheme == "http" and parts.hostname in {"127.0.0.1", "::1", "localhost"}
    if (not (parts.scheme == "https" or local) or not parts.hostname or parts.username or parts.password
            or parts.path not in ("", "/") or parts.query or parts.fragment):
        raise NoticeError("origin_invalid")
    return f"{parts.scheme}://{parts.netloc}"


def read_credential(path: Path) -> str:
    """Read a credential that only the owner of this process can read."""
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    except OSError as error:
        raise NoticeError("credential_unreadable") from error
    with os.fdopen(descriptor, encoding="utf-8") as handle:
        info = os.fstat(handle.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise NoticeError("credential_not_private")
        value = handle.read(4097).strip()
    if not value or len(value) > 4096 or not value.isascii() or any(c.isspace() for c in value):
        raise NoticeError("credential_invalid")
    return value


def call(url: str, credential: str, body: Mapping[str, Any] | None = None, *, timeout: float = 10.0) -> dict[str, Any]:
    """Send one request. A refusal raises ``NoticeError`` with the code of the server."""
    request = Request(url, data=None if body is None else json.dumps(body).encode("utf-8"), headers={
        "Accept": "application/json", "Content-Type": "application/json", "Authorization": f"Bearer {credential}"})
    handlers: list[Any] = [_NoRedirect()]
    if url.startswith("http://"):
        handlers.append(ProxyHandler({}))
    try:
        with build_opener(*handlers).open(request, timeout=timeout) as response:
            raw = response.read(MAX_ANSWER_BYTES + 1)
        answer = json.loads(raw) if len(raw) <= MAX_ANSWER_BYTES else None
    except HTTPError as error:
        try:
            code = json.loads(error.read(65536)).get("code")
        except (OSError, ValueError, AttributeError):
            code = None
        finally:
            error.close()
        known = isinstance(code, str) and _ERROR_CODE.fullmatch(code)
        raise NoticeError(code if known else f"http_{error.code}") from None
    except (URLError, OSError, ValueError, RecursionError):
        raise NoticeError("tellmesh_unreachable") from None
    if not isinstance(answer, dict) or answer.get("ok") is not True:
        raise NoticeError("answer_invalid")
    return answer


def read_requests(origin: str, credential: str) -> list[dict[str, Any]]:
    """Read the requests of the worker. A credential sees only the requests that it made."""
    query = urlencode({"action": "list", "status": "all", "source": SOURCE, "limit": 200})
    answer = call(f"{origin}/login/permissions-api.php?{query}", credential)
    # A credential that can decide must not be kept for reading.
    if answer.get("role") != "agent_client" or answer.get("can_decide") is not False:
        raise NoticeError("credential_can_decide")
    items = answer.get("items")
    if not isinstance(items, list):
        raise NoticeError("answer_invalid")
    return [item for item in items if isinstance(item, dict)]


def _valid_request(item: Mapping[str, Any]) -> bool:
    identity = item.get("request_id")
    return (item.get("source") == SOURCE and isinstance(identity, str) and bool(_REQUEST_ID.fullmatch(identity))
            and isinstance(item.get("status"), str)
            and all(type(item.get(key)) is int and 0 < item[key] < 1 << 33
                    for key in ("created_at", "request_expires_at")))


def _matching(pattern: re.Pattern[str], value: Any) -> str:
    return value if isinstance(value, str) and pattern.fullmatch(value) else ""


def build_interaction(item: Mapping[str, Any], now: float) -> dict[str, Any]:
    """Describe one pending request. It refers to the plan and never repeats it."""
    identity = item["request_id"]
    ticket = _matching(_TICKET, item.get("ticket"))
    interaction: dict[str, Any] = {
        "schema": "anonflow.interaction/v1",
        "interaction_id": f"urn:anonflow:session:{uuid.uuid5(INTERACTION_NAMESPACE, identity)}",
        "initiator": {"system": "tellmesh", "principal": SOURCE, "transport": "rest"},
        "subject": {"subject_id": "owner", "kind": "human", "locale": "pl-PL"},
        "channel": CHANNEL,
        "verb": "present",  # The answer belongs to TellMesh, so Anonflow does not ask for it.
        "prompt": {"payload_ref": f"plan:{identity}", "modality_id": MODALITY, "locale": "pl-PL"},
        "validity": {"deadline": _iso(item["request_expires_at"])},
        "state": "created",
        "created_at": _iso(now),
        "updated_at": _iso(now),
    }
    if ticket:
        interaction["authorization"] = {"ticket_ref": ticket}
    return interaction


def build_message(item: Mapping[str, Any], origin: str, *, reminder: bool = False) -> dict[str, str]:
    identity = item["request_id"]
    ticket = _matching(_TICKET, item.get("ticket")) or "zadanie"
    repository = _matching(_REPOSITORY, item.get("repository"))
    limit = datetime.fromtimestamp(item["request_expires_at"]).astimezone().strftime("%d.%m %H:%M")
    return {
        "title": f"{'Przypomnienie: potrzebna' if reminder else 'Potrzebna'} zgoda: {ticket}"[:80],
        "body": (f"{repository}. " if repository else "") + f"Zdecyduj do {limit}. Plan zobaczysz w TellMesh.",
        "url": f"{origin}/login/permissions.html?request={quote(identity, safe='')}",
        "tag": identity,
    }


def _receipt(record: Mapping[str, Any], kind: str, now: float, delivery: Mapping[str, Any], **extra: Any) -> dict[str, Any]:
    interaction = record["interaction"]
    suffix = interaction["interaction_id"].rsplit(":", 1)[1]
    return {
        "schema": "anonflow.receipt/v1", "receipt_id": f"urn:anonflow:receipt:{suffix}.{kind}",
        "interaction_id": interaction["interaction_id"], "channel": CHANNEL, "modality_id": MODALITY,
        "delivery": {"at": _iso(now), **delivery}, "created_at": _iso(now), **extra,
    }


def _due(record: Mapping[str, Any], item: Mapping[str, Any], now: float) -> str:
    """Return ``first``, ``reminder`` or nothing."""
    if record["attempts"] and now < record["last_attempt"] + RETRY_SECONDS[min(record["attempts"], len(RETRY_SECONDS)) - 1]:
        return ""
    if not record["notified"]:
        return "first"
    left, whole = item["request_expires_at"] - now, item["request_expires_at"] - item["created_at"]
    return "reminder" if not record["reminded"] and left * 4 <= whole else ""


def _close(record: dict[str, Any], item: Mapping[str, Any], now: float) -> None:
    """Record the end of a request as TellMesh reports it."""
    interaction, status = record["interaction"], item["status"]
    interaction["updated_at"] = _iso(now)
    value = _DECISIONS.get(status)
    if value is None:
        interaction["state"] = "expired"
        return
    kind = {"confirmed": "affirmation", "rejected": "rejection", "cancelled": "cancellation"}[value]
    response = {"kind": kind, "source": "observed", "value": f"tellmesh:{status}"}
    if kind == "rejection":
        response["reason_code"] = "denied_in_tellmesh"
    receipt = _receipt(record, "decision", now, {"state": "read", "transport_ref": item["request_id"]}, response=response)
    record["receipts"].append(receipt)
    interaction["state"] = "answered"
    interaction["outcome"] = {"receipt_ref": receipt["receipt_id"], "value": value}


def synchronize(
    items: Sequence[Mapping[str, Any]], records: dict[str, Any], origin: str,
    send: Callable[[dict[str, str]], Any], save: Callable[[dict[str, Any]], None], now: float,
) -> dict[str, Any]:
    """Notify about new pending requests and close the decided ones. ``records`` is changed."""
    report: dict[str, Any] = {"pending": 0, "notified": [], "reminded": [], "failed": {}, "closed": [], "postponed": 0}
    sent = 0
    for item in sorted(filter(_valid_request, items), key=lambda row: (row["created_at"], row["request_id"])):
        identity, record = item["request_id"], records.get(item["request_id"])
        if item["status"] != "pending" or item["request_expires_at"] <= now:
            if record is not None and record["interaction"]["state"] in {"created", "presented", "failed"}:
                _close(record, item, now)
                save(records)
                report["closed"].append(identity)
            continue
        report["pending"] += 1
        if record is None:
            record = records[identity] = {"interaction": build_interaction(item, now), "receipts": [],
                                          "attempts": 0, "last_attempt": 0, "notified": False, "reminded": False}
        kind = _due(record, item, now)
        if not kind:
            continue
        if sent >= MAX_PER_RUN:
            report["postponed"] += 1
            continue
        sent += 1
        # Count the attempt first: a stopped run must not send the same message again at once.
        record["attempts"], record["last_attempt"] = record["attempts"] + 1, int(now)
        save(records)
        interaction = record["interaction"]
        interaction["updated_at"] = _iso(now)
        try:
            send(build_message(item, origin, reminder=kind == "reminder"))
        except NoticeError as error:
            report["failed"][identity] = str(error)
            if kind == "first":
                interaction["state"] = "failed"
            failed = _receipt(record, f"{kind}-failed", now, {"state": "failed", "error_code": str(error)})
            record["receipts"] = [r for r in record["receipts"] if r["receipt_id"] != failed["receipt_id"]] + [failed]
        else:
            # "sent" is all we know. A push service does not say that a person saw the message.
            record["receipts"].append(_receipt(record, kind, now, {"state": "sent", "transport_ref": identity}))
            record["attempts"] = 0
            interaction["state"] = "presented"
            record["notified" if kind == "first" else "reminded"] = True
            report["notified" if kind == "first" else "reminded"].append(identity)
        save(records)
    return report


def load_records(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as error:
        raise NoticeError("state_unreadable") from error  # Starting again would repeat every message.
    if not isinstance(value, dict) or value.get("schema") != "anonflow.consent-notice-state/v1":
        raise NoticeError("state_invalid")
    return value["records"]


def save_records(path: Path, records: Mapping[str, Any]) -> None:
    descriptor, name = tempfile.mkstemp(dir=path.parent, prefix=".state-")
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            json.dump({"schema": "anonflow.consent-notice-state/v1", "records": records}, handle, ensure_ascii=False)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(name, path)
    except BaseException:
        Path(name).unlink(missing_ok=True)
        raise


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Notify the owner about requests that wait for a consent in TellMesh.")
    parser.add_argument("--origin", default="https://tellmesh.com")
    parser.add_argument("--register-token-file", type=Path, required=True,
                        help="the credential with which the Coding Agent asks for a consent")
    parser.add_argument("--notify-token-file", type=Path, help="a credential with the notify scope")
    parser.add_argument("--state-dir", type=Path, required=True)
    parser.add_argument("--dry-run", action="store_true", help="show what would be sent; send and store nothing")
    parser.add_argument("--test-message", action="store_true", help="send one test notification and stop")
    args = parser.parse_args(argv)
    try:
        if args.notify_token_file is None and not args.dry_run:
            raise NoticeError("notify_credential_missing")
        origin = valid_origin(args.origin)
        notify = "" if args.dry_run else read_credential(args.notify_token_file)

        def send(message: dict[str, str]) -> None:
            if args.dry_run:
                print(json.dumps({"would_send": message}, ensure_ascii=False))
            else:
                call(f"{origin}/gw/v1/notify", notify, message)

        if args.test_message:
            send({"title": "Test powiadomień o zgodach", "body": "To tylko próba. Nic nie trzeba zatwierdzać.",
                  "url": f"{origin}/login/permissions.html", "tag": "consent-test"})
            print(json.dumps({"ok": True, "test_message": not args.dry_run}))
            return 0
        args.state_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        state = args.state_dir / "state.json"
        with (args.state_dir / "lock").open("a") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                print(json.dumps({"ok": True, "reason": "already_running"}))
                return 0
            records = load_records(state)
            items = read_requests(origin, read_credential(args.register_token_file))
            report = synchronize(items, records, origin, send,
                                 (lambda _records: None) if args.dry_run else (lambda value: save_records(state, value)),
                                 time.time())
    except NoticeError as error:
        print(json.dumps({"ok": False, "error": str(error)}))
        return 2
    print(json.dumps({"ok": not report["failed"], "dry_run": args.dry_run, **report}, ensure_ascii=False))
    return 1 if report["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
