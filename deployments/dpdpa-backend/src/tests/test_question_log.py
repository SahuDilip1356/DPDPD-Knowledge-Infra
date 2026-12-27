"""The privacy notice says a question is deleted within 30 days. Hold the log to that."""
import json
from datetime import datetime, timedelta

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
    from fastapi.testclient import TestClient
    log = tmp_path / "search_audit.log"
    log.write_text(_entry(45, "old"))
    monkeypatch.setattr(api_service, "AUDIT_LOG_PATH", str(log))
    with TestClient(api_service.app):
        pass
    assert _queries(log) == []
