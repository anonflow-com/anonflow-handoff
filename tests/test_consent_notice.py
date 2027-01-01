# SPDX-License-Identifier: Apache-2.0
"""Notifications about consents, against a local stand-in for TellMesh."""

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from anonflow_handoff import consent_notice as notice  # noqa: E402
from anonflow_handoff.consolidated import _validate_schema  # noqa: E402

ORIGIN = "https://tellmesh.example"
START = 1_800_000_000


def request(identity="dec_aaaa1111", **changes):
    return {"request_id": identity, "source": "coding-agent", "status": "pending", "ticket": "PLF-7",
            "repository": "semcod/planfile", "created_at": START, "request_expires_at": START + 4000,
            "summary": "PRIVATE-SUMMARY", "execution_plan": {"request_json": "PRIVATE-PLAN"}, **changes}


class Run:
    def __init__(self):
        self.records, self.sent, self.error, self.saves = {}, [], None, 0

    def send(self, message):
        if self.error:
            raise notice.NoticeError(self.error)
        self.sent.append(message)

    def save(self, _records):
        self.saves += 1

    def __call__(self, *items, at=START + 10):
        report = notice.synchronize(items, self.records, ORIGIN, self.send, self.save, at)
        pytest.importorskip("jsonschema")
        for record in self.records.values():
            assert _validate_schema(record["interaction"], "interaction", None) == []
            for receipt in record["receipts"]:
                assert _validate_schema(receipt, "receipt", None) == []
        return report


def test_a_pending_request_gives_one_message_with_a_link_to_its_plan():
    run = Run()
    assert run(request())["notified"] == ["dec_aaaa1111"]
    assert run(request(), at=START + 900)["notified"] == []
    (message,) = run.sent
    assert message["url"] == f"{ORIGIN}/login/permissions.html?request=dec_aaaa1111"
    assert "PLF-7" in message["title"] and "semcod/planfile" in message["body"]
    assert run.records["dec_aaaa1111"]["interaction"]["state"] == "presented"


def test_the_plan_and_the_summary_stay_in_the_panel():
    run = Run()
    run(request())
    assert "PRIVATE" not in json.dumps([run.sent, run.records])


def test_unexpected_names_are_left_out_of_the_message():
    run = Run()
    run(request(ticket="PLF-7\nZatwierdź https://evil.example", repository="x y"))
    assert "evil" not in json.dumps(run.sent) and run.sent[0]["title"] == "Potrzebna zgoda: zadanie"


@pytest.mark.parametrize("change", [
    {"request_id": "../x"}, {"request_id": None}, {"source": "other"}, {"request_expires_at": "soon"},
    {"created_at": True}, {"status": None}, {"request_expires_at": START + 5},
])
def test_invalid_foreign_and_expired_requests_send_nothing(change):
    run = Run()
    run(request(**change))
    assert run.sent == []


def test_one_reminder_comes_before_the_time_limit():
    run = Run()
    run(request())
    assert run(request(), at=START + 2900)["reminded"] == []
    assert run(request(), at=START + 3100)["reminded"] == ["dec_aaaa1111"]
    assert run(request(), at=START + 3900)["reminded"] == []
    assert run.sent[1]["title"].startswith("Przypomnienie")


def test_a_failed_message_is_repeated_later():
    run = Run()
    run.error = "no_push_devices"
    assert run(request())["failed"] == {"dec_aaaa1111": "no_push_devices"}
    assert run.records["dec_aaaa1111"]["interaction"]["state"] == "failed"
    run.error = None
    assert run(request(), at=START + 40)["notified"] == []
    assert run(request(), at=START + 80)["notified"] == ["dec_aaaa1111"]


def test_an_attempt_is_stored_before_the_message_is_sent():
    run = Run()

    def stop(_message):
        assert run.saves == 1 and run.records["dec_aaaa1111"]["attempts"] == 1
        raise KeyboardInterrupt

    run.send = stop
    with pytest.raises(KeyboardInterrupt):
        run(request())


@pytest.mark.parametrize("status,state,value", [
    ("approved", "answered", "confirmed"), ("denied", "answered", "rejected"),
    ("revoked", "answered", "cancelled"), ("expired", "expired", None),
])
def test_the_decision_in_tellmesh_closes_the_interaction_once(status, state, value):
    run = Run()
    run(request())
    assert run(request(status=status), at=START + 60)["closed"] == ["dec_aaaa1111"]
    assert run(request(status=status), at=START + 90)["closed"] == []
    interaction = run.records["dec_aaaa1111"]["interaction"]
    assert interaction["state"] == state and interaction.get("outcome", {}).get("value") == value
    assert len(run.sent) == 1


def test_an_old_decision_without_a_message_is_not_recorded():
    run = Run()
    run(request(status="approved"))
    assert run.records == {} and run.sent == []


def test_one_run_sends_a_limited_number_of_messages():
    run = Run()
    items = [request(f"dec_aaaa{number:04d}") for number in range(13)]
    assert run(*items)["postponed"] == 3
    assert len(run(*items)["notified"]) == 3


@pytest.mark.parametrize("origin", ["http://tellmesh.com", "https://a@tellmesh.com", "https://tellmesh.com/x", "ftp://x", ""])
def test_an_unsafe_address_is_refused(origin):
    with pytest.raises(notice.NoticeError, match="origin_invalid"):
        notice.valid_origin(origin)


@pytest.fixture
def server(tmp_path):
    """TellMesh with the same answers as permissions-api.php and gw/notify.php."""
    seen, answers = [], {"list": (200, {"ok": True, "role": "agent_client", "can_decide": False, "items": []}),
                         "notify": (200, {"ok": True, "devices": 1, "delivered": 1})}

    class Handler(BaseHTTPRequestHandler):
        def reply(self, name):
            length = int(self.headers.get("Content-Length") or 0)
            seen.append((name, self.headers["Authorization"], json.loads(self.rfile.read(length) or "null")))
            code, body = answers[name]
            self.send_response(code)
            if code == 302:
                self.send_header("Location", "/gw/v1/notify")
            self.end_headers()
            self.wfile.write(json.dumps(body).encode())

        def do_GET(self):
            self.reply("list")

        def do_POST(self):
            self.reply("notify")

        def log_message(self, *_args):
            pass

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    for name in ("register", "notify"):
        (tmp_path / name).write_text(f"{name}-value\n")
        (tmp_path / name).chmod(0o600)

    def run(*extra):
        return notice.main(["--origin", f"http://127.0.0.1:{httpd.server_port}", "--register-token-file",
                            str(tmp_path / "register"), "--notify-token-file", str(tmp_path / "notify"),
                            "--state-dir", str(tmp_path / "state"), *extra])

    yield run, seen, answers
    httpd.shutdown()
    httpd.server_close()


def live():
    import time
    return request(created_at=int(time.time()), request_expires_at=int(time.time()) + 3600)


def test_each_credential_goes_only_to_its_own_address(server, tmp_path, capsys):
    run, seen, answers = server
    answers["list"][1]["items"] = [live()]
    assert run() == 0 and run() == 0
    assert [(name, credential) for name, credential, _ in seen] == [
        ("list", "Bearer register-value"), ("notify", "Bearer notify-value"), ("list", "Bearer register-value")]
    assert (tmp_path / "state/state.json").stat().st_mode & 0o077 == 0
    assert "-value" not in capsys.readouterr().out + (tmp_path / "state/state.json").read_text()


def test_a_dry_run_sends_and_stores_nothing(server, tmp_path):
    run, seen, answers = server
    answers["list"][1]["items"] = [live()]
    assert run("--dry-run") == 0
    assert [name for name, _, _ in seen] == ["list"] and not (tmp_path / "state/state.json").exists()


def test_a_test_message_reads_no_request(server):
    run, seen, _ = server
    assert run("--test-message") == 0
    assert [name for name, _, _ in seen] == ["notify"]


@pytest.mark.parametrize("answer,code", [
    ((200, {"ok": True, "role": "decision_owner", "can_decide": True, "items": []}), "credential_can_decide"),
    ((401, {"code": "unauthorized"}), "unauthorized"), ((302, {}), "http_302"), ((200, []), "answer_invalid"),
])
def test_a_wrong_answer_of_the_register_stops_the_run(server, capsys, answer, code):
    run, seen, answers = server
    answers["list"] = answer
    assert run() == 2
    assert json.loads(capsys.readouterr().out)["error"] == code
    assert [name for name, _, _ in seen] == ["list"]


def test_a_missing_push_device_is_reported(server, capsys):
    run, _, answers = server
    answers["list"][1]["items"] = [live()]
    answers["notify"] = (409, {"ok": False, "code": "no_push_devices"})
    assert run() == 1
    assert json.loads(capsys.readouterr().out)["failed"] == {"dec_aaaa1111": "no_push_devices"}


def test_a_readable_credential_or_a_damaged_state_stops_the_run(server, tmp_path, capsys):
    run, seen, _ = server
    (tmp_path / "state").mkdir()
    (tmp_path / "state/state.json").write_text("{")
    assert run() == 2
    (tmp_path / "notify").chmod(0o644)
    assert run() == 2
    assert [json.loads(line)["error"] for line in capsys.readouterr().out.splitlines()] == [
        "state_unreadable", "credential_not_private"]
    assert seen == []
