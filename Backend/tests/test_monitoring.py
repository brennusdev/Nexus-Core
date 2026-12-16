from collections import deque
import json

from fastapi.testclient import TestClient

import App.core.config as config
import App.services.monitoring as monitoring
from App.main import app


def test_metrics_endpoint_exports_request_counts_and_durations():
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        response = client.get("/metrics")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    assert "# TYPE nexus_http_requests_total counter" in response.text
    assert 'path="/health"' in response.text
    assert "# TYPE nexus_http_request_duration_seconds_count counter" in response.text


def test_api_adds_security_headers_and_request_id():
    with TestClient(app) as client:
        response = client.get("/health", headers={"X-Request-ID": "test-request-id"})

    assert response.headers["X-Request-ID"] == "test-request-id"
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"


def test_server_error_alert_threshold_is_rate_limited(monkeypatch):
    current_time = [1_000.0]
    monkeypatch.setattr(monitoring, "_recent_server_errors", deque())
    monkeypatch.setattr(monitoring, "_last_alert_at", 0.0)
    monkeypatch.setattr(monitoring.time, "monotonic", lambda: current_time[0])
    monkeypatch.setattr(config, "ALERT_5XX_THRESHOLD", 2)

    assert not monitoring.record_request("GET", "/health", 503, 0.1)
    assert monitoring.record_request("GET", "/health", 503, 0.1)
    assert not monitoring.record_request("GET", "/health", 503, 0.1)

    current_time[0] += 301
    assert not monitoring.record_request("GET", "/health", 503, 0.1)
    assert monitoring.record_request("GET", "/health", 503, 0.1)


def test_server_error_alert_posts_to_configured_webhook(monkeypatch):
    sent_requests = []

    class SuccessfulResponse:
        status = 204

        def __enter__(self):
            return self

        def __exit__(self, _type, _value, _traceback):
            return False

    def fake_urlopen(request, timeout):
        sent_requests.append((request, timeout))
        return SuccessfulResponse()

    monkeypatch.setattr(config, "SLACK_WEBHOOK_URL", "https://hooks.example/slack")
    monkeypatch.setattr(config, "DISCORD_WEBHOOK_URL", "")
    monkeypatch.setattr(monitoring, "urlopen", fake_urlopen)

    monitoring.send_server_error_alert()

    assert len(sent_requests) == 1
    request, timeout = sent_requests[0]
    assert request.full_url == "https://hooks.example/slack"
    assert timeout == 3
    assert "HTTP 5xx responses" in json.loads(request.data)["text"]
