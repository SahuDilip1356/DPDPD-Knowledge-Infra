"""The privacy notice says a question is deleted within 30 days. Hold the log to that."""
import json
import time
from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from src.api import api_service


def _entry(days_old, query):
    stamp = (datetime.utcnow() - timedelta(days=days_old)).isoformat() + "Z"
    return json.dumps({"timestamp": stamp, "query": query, "grounded": True,
                       "cited_urns": [], "duration_ms": 1.0}) + "\n"


def _queries(path):
    return [json.loads(line)["query"] for line in path.read_text().splitlines()]


def test_questions_are_gone_before_30_days(tmp_path, monkeypatch):
    log = tmp_path / "search_audit.log"
    log.write_text(_entry(45, "old") + _entry(29.5, "nearly 30") + _entry(2, "recent"))
    monkeypatch.setattr(api_service, "AUDIT_LOG_PATH", str(log))
    api_service.prune_search_log()
    assert _queries(log) == ["recent"]


def test_an_unreadable_line_is_dropped_not_kept_for_ever(tmp_path, monkeypatch):
    log = tmp_path / "search_audit.log"
    log.write_text("half a li\n" + _entry(1, "recent"))
    monkeypatch.setattr(api_service, "AUDIT_LOG_PATH", str(log))
    api_service.prune_search_log()
    assert _queries(log) == ["recent"]


def test_what_the_logger_writes_the_pruner_can_read(tmp_path, monkeypatch):
    log = tmp_path / "staging" / "search_audit.log"
    monkeypatch.setattr(api_service, "AUDIT_LOG_PATH", str(log))
    api_service.prune_search_log()  # no file yet: nothing to do
    api_service.log_search_query("What is a notice?")
    api_service.prune_search_log()
    assert _queries(log) == ["What is a notice?"]


def test_a_running_server_prunes_without_waiting_for_a_question(tmp_path, monkeypatch):
    log = tmp_path / "search_audit.log"
    log.write_text(_entry(45, "old"))
    monkeypatch.setattr(api_service, "AUDIT_LOG_PATH", str(log))
    with TestClient(api_service.app):
        pass
    assert _queries(log) == []


def _wait_until(check, seconds=5):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if check():
            return True
        time.sleep(0.02)
    return False


def test_a_server_that_stays_up_keeps_pruning(tmp_path, monkeypatch):
    log = tmp_path / "search_audit.log"
    monkeypatch.setattr(api_service, "AUDIT_LOG_PATH", str(log))
    monkeypatch.setattr(api_service, "PRUNE_EVERY_SECONDS", 0.05)
    with TestClient(api_service.app):
        log.write_text(_entry(45, "aged after start-up"))
        assert _wait_until(lambda: log.read_text() == "")


def test_a_damaged_log_neither_stops_the_server_nor_survives(tmp_path, monkeypatch):
    log = tmp_path / "search_audit.log"
    log.write_bytes(b"\xff\xfe broken\n" + _entry(1, "recent").encode())
    monkeypatch.setattr(api_service, "AUDIT_LOG_PATH", str(log))
    with TestClient(api_service.app) as client:
        assert client.get("/health").status_code == 200
    assert _queries(log) == ["recent"]


def test_a_log_that_cannot_be_read_does_not_stop_the_server(tmp_path, monkeypatch):
    log = tmp_path / "search_audit.log"
    log.mkdir()
    monkeypatch.setattr(api_service, "AUDIT_LOG_PATH", str(log))
    with TestClient(api_service.app) as client:
        assert client.get("/health").status_code == 200


def test_a_failed_rewrite_keeps_the_log(tmp_path, monkeypatch):
    log = tmp_path / "search_audit.log"
    log.write_text(_entry(45, "old") + _entry(1, "recent"))
    monkeypatch.setattr(api_service, "AUDIT_LOG_PATH", str(log))

    def full_disk(*_args):
        raise OSError("No space left on device")

    monkeypatch.setattr(api_service.os, "replace", full_disk)
    with pytest.raises(OSError):
        api_service.prune_search_log()
    assert _queries(log) == ["old", "recent"]


def test_one_question_can_be_found_by_day_and_deleted_on_request(tmp_path, monkeypatch):
    log = tmp_path / "search_audit.log"
    log.write_text(_entry(5, "delete me") + "".join(_entry(1, f"q{i}") for i in range(150)))
    monkeypatch.setattr(api_service, "AUDIT_LOG_PATH", str(log))
    monkeypatch.setenv("ADMIN_API_KEY", "correct-key")
    client, key = TestClient(api_service.app), {"X-Admin-Key": "correct-key"}
    day = (datetime.utcnow() - timedelta(days=5)).date().isoformat()

    found = client.get(f"/admin/search-audit?day={day}", headers=key).json()["logs"]
    assert [entry["query"] for entry in found] == ["delete me"]

    url = f"/admin/search-audit/{found[0]['timestamp']}"
    assert client.delete(url).status_code == 401
    assert client.delete(url, headers=key).json() == {"deleted": 1}
    assert "delete me" not in _queries(log)
    assert len(_queries(log)) == 150
    assert client.delete(url, headers=key).status_code == 404


def test_a_server_that_stays_up_forgets_old_addresses(tmp_path, monkeypatch):
    monkeypatch.setattr(api_service, "AUDIT_LOG_PATH", str(tmp_path / "search_audit.log"))
    monkeypatch.setattr(api_service, "PRUNE_EVERY_SECONDS", 0.05)
    limiter = api_service.SlidingWindowRateLimiter()
    monkeypatch.setattr(api_service, "query_rate_limiter", limiter)
    with TestClient(api_service.app):
        limiter._events[("query-day", "192.0.2.1")].append(time.monotonic() - 90_000)
        assert _wait_until(lambda: not limiter._events)


def test_a_damaged_line_is_not_reported_as_the_deleted_question(tmp_path, monkeypatch):
    log = tmp_path / "search_audit.log"
    log.write_text("half a li\n" + _entry(1, "still here"))
    monkeypatch.setattr(api_service, "AUDIT_LOG_PATH", str(log))
    monkeypatch.setenv("ADMIN_API_KEY", "correct-key")
    client, key = TestClient(api_service.app), {"X-Admin-Key": "correct-key"}
    assert client.delete("/admin/search-audit/2020-01-01T00:00:00Z", headers=key).status_code == 404
    assert _queries(log) == ["still here"]


def test_a_damaged_line_does_not_stop_the_list(tmp_path, monkeypatch):
    log = tmp_path / "search_audit.log"
    log.write_text("half a li\n" + _entry(1, "still here"))
    monkeypatch.setattr(api_service, "AUDIT_LOG_PATH", str(log))
    monkeypatch.setenv("ADMIN_API_KEY", "correct-key")
    listed = TestClient(api_service.app).get("/admin/search-audit", headers={"X-Admin-Key": "correct-key"})
    assert [entry["query"] for entry in listed.json()["logs"]] == ["still here"]
